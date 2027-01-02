"""Typed text is masked where the engine's parts meet (`main.py --mask-typed`, A11-1210): what the browser's side says is masked before the predictor, the sweeper and the recording have it, and what
the engine sends is masked again. The reader processes, the page script and the tree conversion are as they are, and without the option this module is not loaded.

What is masked:
  * a key whose name is one character becomes `*`, and its `code`, which tells the letter, is dropped. `*` is what NVDA says for a character typed into a protected field (`PROTECTED_CHAR`, source/speech/speech.py
    `speakTypedCharacters`, NVDA 2026.3.2). Kept: Space outside a field, and a key with Ctrl or Meta and no Alt (a shortcut). Ctrl with Alt is AltGr, and Alt alone writes characters on macOS;
  * the value of an element a person can type in becomes bullets of the same length, in UTF-16 units as the page counts them, with the text below it and the word starts that are made of it;
  * what the page repeats: a whole word that holds what was typed, or a field's value that is no longer the one first seen, `SHORTEST` characters or more of either, becomes bullets wherever it stands.

What was typed is kept in memory only.

A paste presses no character, and the page can repeat what was pasted before its tree has been read. So the events that carry the page's own words (`WORDS`) are held until a tree of their page that was read after
them has shown what its fields hold, and are given no later than the next command.
"""
import atexit, os, re, sys, threading
from urllib.parse import quote, quote_plus

from node_facts import TEXT_FIELDS
from node_words import sentence_starts, word_bounds

BULLET, STAR, SHORTEST = '\u2022', '*', 4
WORDS = ('live', 'alert', 'observe')      # the page's events whose words it says of itself, and that no key or focus move waits for
UNTYPED_INPUTS = ('button', 'checkbox', 'color', 'file', 'hidden', 'image', 'radio', 'range', 'reset', 'submit')
NOT_ENDING_A_RUN = ('Shift', 'Control', 'Alt', 'AltGraph', 'Meta', 'CapsLock', 'Dead', 'Process')
# What the engine's own words are under these names, never the page's or the person's: a person who types "search" does not lose the role `searchBox`
STRUCTURE = frozenset('''e kind type what where role tag htmlTag inputType why ended display key politeness waitedFor doc target state frame nameFrom descriptionFrom defaultActionVerb language hasPopup standardActions
    checked invalidState restriction liveStatus containerLiveStatus liveRelevant containerLiveRelevant sortDirection autoComplete ariaCurrentState authorRole fontFamily axId style attrs reason cause browser'''.split())
ADDRESS = re.compile(r'[a-z][a-z0-9+.-]*://\S*', re.IGNORECASE)
ADDRESS_ENDS = '/?&=#'
# Files that `AE_*` writes with what the engine was told before this module has seen it
UNMASKED_FILES = ('AE_DUMP', 'AE_RAW', 'AE_CONVERSATION', 'AE_PROFILE', 'AE_HISTORY', 'AE_CHECK_CONVERSION', 'AE_CHECK_KEPT')


def bullets(text):
    """`text` as bullets, one for each UTF-16 unit, its line breaks kept."""
    return ''.join(c if c == '\n' else BULLET * (2 if ord(c) > 0xffff else 1) for c in text)


def as_one_line(text): return ' '.join(text.split())


class Secrets:
    """What must not be seen again: the texts, and the one pattern that finds them all. `version` counts its changes, by which a tree that was masked before is masked again."""
    def __init__(self):
        self.texts = set(); self.pattern = None; self.version = 0

    def add(self, text):
        text = text.strip()
        if len(text) < SHORTEST or not text.strip(BULLET) or text in self.texts: return      # bullets are what a password field gives
        self.texts.add(text)
        forms = {r'\s+'.join(map(re.escape, each.split())) for each in self.texts}
        forms |= {re.escape(encode(each)) for each in self.texts for encode in (quote, quote_plus)}      # as an address writes it
        self.pattern = re.compile('|'.join(sorted(forms, key=len, reverse=True)), re.IGNORECASE)
        self.version += 1

    def hide(self, text):
        """`text` with each word that holds one of them as bullets; in an address, each part of it between the marks that part one."""
        pattern = self.pattern      # read once: a thread that sends a message can be here while a key adds to it
        if pattern is None: return text
        parting = ADDRESS_ENDS if ADDRESS.fullmatch(text) else ''
        def parts(c): return c.isspace() or c in parting
        out, done, at = [], 0, 0
        while (found := pattern.search(text, at)):
            start, end = found.span()
            while start > done and not parts(text[start - 1]): start -= 1
            while end < len(text) and not parts(text[end]): end += 1
            out += [text[done:start], ''.join(c if c.isspace() else bullets(c) for c in text[start:end])]
            done = at = end
        return ''.join([*out, text[done:]]) if out else text


def is_shortcut(event): return bool(event.get('ctrl') or event.get('meta')) and not event.get('alt')


def masked_key(event):
    """A `keydown` without the character it typed."""
    key = event.get('key')
    if not isinstance(key, str) or len(key) != 1 or is_shortcut(event): return event
    if key == ' ' and not (event.get('at') or {}).get('editable'): return event
    return {**{k: v for k, v in event.items() if k != 'code'}, 'key': STAR}


def is_field(node):
    """Whether a node of a tree is an element a person can type in, or is in one that is editable."""
    if node.get('htmlTag') == 'textarea': return True
    if node.get('htmlTag') == 'input': return node.get('inputType') not in UNTYPED_INPUTS
    if node.get('role') in TEXT_FIELDS and node.get('role') != 'spinButton': return True      # a spin button of the page's own is set by its script
    return bool(node.get('state', {}).get('editable'))


class TypedMask:
    """One engine's mask. `incoming` takes what the inbox gave and gives what is to be done now, `hidden` a message before it is sent (from more than one thread)."""
    def __init__(self):
        self.secrets = Secrets()
        self.runs = {}      # by page, the characters typed since the last key that types none and the last focus move
        self.documents = {}      # by page: (the document, {a field's node: the value first seen}, every value seen in it, as one line)
        self.trees = {}      # by page, {id of a node of the last tree: (that node, what it was masked with, the node given for it)}, so that a node that did not change is the same object to the predictor
        self.held = []      # the items that wait for their page's tree

    # ---- what came

    def incoming(self, kind, body, arrived):
        """The items to be done, in order: the ones that waited and may go now, then this one, masked, unless it has to wait."""
        item = (kind, body, arrived)
        if kind == 'cmd' or kind == 'ready': return [*self.release(), item]
        if kind == 'page':
            event = self.event(body)
            if event.get('e') in WORDS: self.held.append((kind, event, arrived)); return []
            if event.get('e') != 'closed': return [(kind, event, arrived)]
            self.trees.pop(event.get('page'), None)
            return [*self.release(event.get('page')), (kind, event, arrived)]
        if kind == 'snap':
            tree = self.tree(body)      # first: it shows what was typed to those that waited for it
            return [*self.release(body.get('page'), body.get('t')), (kind, tree, arrived)]
        if kind == 'failed': return [*self.release(body.get('page')), (kind, self.hidden(body), arrived)]
        if kind == 'verify': return [(kind, {k: v for k, v in body.items() if k not in ('diff', 'ax')}, arrived)]      # the differences are nodes of a tree, with no field about them to tell by
        if kind in ('facts', 'followed', 'scope', 'listening', 'error'): return [(kind, self.hidden(body), arrived)]
        return [item]

    def release(self, page=None, until=None):
        """Takes the items that waited, masked with what is known now: all of them, or those of `page`, and with `until` those that came by then."""
        def goes(event): return page is None or (event.get('page') == page and (until is None or not event.get('t', 0) > until))
        out = [(kind, self.hidden(event), arrived) for kind, event, arrived in self.held if goes(event)]
        self.held = [item for item in self.held if not goes(item[1])]
        return out

    # ---- events

    def event(self, event):
        """A page's event: its key without its character, a field's value as bullets, and the rest without what was typed."""
        name, page = event.get('e'), event.get('page')
        if name == 'focusin': self.runs.pop(page, None)
        if name == 'keydown':
            self.typed(page, event)
            event = masked_key(event)
        if isinstance(event.get('focusTree'), dict): event = {**event, 'focusTree': {**event['focusTree'], 'nodes': self.part(page, event['focusTree']['nodes'])}}
        if isinstance(event.get('control'), dict): event = {**event, 'control': self.control(page, event['control'])}
        if isinstance(event.get('names'), list): event = {**event, 'names': self.names(page, event['names'])}
        if isinstance(event.get('next'), dict): event = {**event, 'next': {**event['next'], 'names': self.names(page, event['next'].get('names') or [])}}
        return self.hidden(event)

    def typed(self, page, event):
        """Keeps what a `keydown` adds to the run of characters typed on its page."""
        key = event.get('key') or ''
        run = self.runs.get(page, '')
        if len(key) == 1 and not is_shortcut(event):
            self.runs[page] = self.learn_run(run, run + key)
        elif key == 'Backspace': self.runs[page] = run[:-1]
        elif key not in NOT_ENDING_A_RUN: self.runs.pop(page, None)

    def learn_run(self, before, run):
        """`run` taken as a secret, in place of `before` where it only goes on from it: `hunt` of `hunter2` would hide the words of a page that the whole does not."""
        if run.startswith(before) and before.strip() in self.secrets.texts: self.secrets.texts.discard(before.strip())
        self.secrets.add(run)
        return run

    def control(self, page, control):
        """A control's note (page_script.py `controlNote`): where it is of a field (`noteField` gives it `readOnly`), its value and the text inside it are bullets."""
        if 'readOnly' not in control: return control
        names = control.get('names') or {}
        for value in (control.get('value'), names.get('text')):
            if isinstance(value, str) and value: self.seen(page).add(as_one_line(value))
        return {**control, **({'value': bullets(control['value'])} if isinstance(control.get('value'), str) else {}),
                'names': {source: bullets(text) if source == 'text' else text for source, text in names.items()}}

    def names(self, page, names):
        """What an element's name may be made of: a field's own text is among them, and is told by being one of the values seen on its page."""
        seen = self.seen(page)
        return [bullets(name) if as_one_line(name) in seen else name for name in names]

    def seen(self, page): return self.documents.setdefault(page, (None, {}, set()))[2]

    # ---- trees

    def part(self, page, nodes):
        """The part of a tree that a `focusin` carries (focus_tree.py), masked as a whole tree is."""
        inside = self.inside_a_field(nodes)
        self.learn_fields(page, nodes, inside, None)
        out = [self.node(node, ix in inside, is_field(node)) for ix, node in enumerate(nodes)]
        self.remade_marks(nodes, out)
        return out

    def tree(self, snap):
        """A tree with its fields' values, what is below them and what repeats them as bullets. No node is changed: one that has to be differs is a copy."""
        nodes, page = snap['nodes'], snap.get('page')
        inside = self.inside_a_field(nodes)
        self.learn_fields(page, nodes, inside, nodes[0].get('uid') if nodes else None)
        before = self.trees.get(page, {})
        how = [(self.secrets.version, ix in inside, is_field(node)) for ix, node in enumerate(nodes)]
        held = [before.get(id(node)) for node in nodes]      # (the node, what it was masked with, its strings masked, and with its word starts)
        masked = [was[2] if was and was[0] is node and was[1] == with_ else self.node(node, *with_[1:]) for node, with_, was in zip(nodes, how, held)]
        out = list(masked)
        self.remade_marks(nodes, out)
        out = [was[3] if was and was[3] == node else node for node, was in zip(out, held)]      # the same as was given before: the same object
        self.trees[page] = {id(node): (node, with_, plain, given) for node, with_, plain, given in zip(nodes, how, masked, out)}
        return {**self.hidden({k: v for k, v in snap.items() if k != 'nodes'}), 'nodes': out}

    @staticmethod
    def inside_a_field(nodes):
        """The indexes of the nodes below a field whose text is what was typed: below an `input` or a `textarea` that holds nothing is its placeholder, the page's own."""
        inside = set()
        for ix, node in enumerate(nodes):      # a parent comes before its children
            holds = node.get('value') or node.get('htmlTag') not in ('input', 'textarea')
            if ix in inside or (is_field(node) and holds): inside.update(node.get('childrenIx', ()))
        return inside

    def learn_fields(self, page, nodes, inside, document):
        """Takes as a secret each field's value that is not the one first seen in `document` (None: the one that page is in)."""
        known = self.documents.get(page)
        if known is None or None not in (document, known[0]) and known[0] != document: known = (document, {}, set())
        _, first, seen = self.documents[page] = (known[0] if document is None else document, known[1], known[2])
        for ix, node in enumerate(nodes):
            if ix in inside or not is_field(node): continue
            value = node.get('value') or self.text_below(nodes, ix)
            key = node.get('backendId', node.get('uid'))
            if value: seen.add(as_one_line(value))
            if first.setdefault(key, value) != value: self.secrets.add(value)

    @staticmethod
    def text_below(nodes, ix):
        """The text of the static texts below a node, as an editing host holds it."""
        found, left = [], list(reversed(nodes[ix].get('childrenIx', ())))
        while left:
            node = nodes[left.pop()]
            if node.get('role') == 'staticText': found.append(node.get('name', ''))
            left += reversed(node.get('childrenIx', ()))
        return ''.join(found)

    def node(self, node, inside, field):
        """One node masked, or the node itself where nothing of it has to be. Its word starts are made again by `remade_marks`."""
        changes = {}
        for name, value in node.items():
            if name in STRUCTURE: continue
            if isinstance(value, str) and value and (inside and name in ('name', 'value', 'description') or field and name == 'value'): masked = bullets(value)
            else: masked = self.hidden(value)
            if masked is not value: changes[name] = masked
        return {**node, **changes} if changes else node

    @staticmethod
    def remade_marks(nodes, out):
        """Gives each node whose text was masked, and each above it, the word, sentence and line starts of the text it holds now (axtree.py `text_marks`)."""
        stale = [masked is not node for node, masked in zip(nodes, out)]
        for ix in range(len(out) - 1, -1, -1):
            stale[ix] = stale[ix] or any(stale[c] for c in out[ix].get('childrenIx', ()))
        texts = {}
        def text_of(ix):
            if ix not in texts:
                node = out[ix]; role = node.get('role')
                if role in ('inlineTextBox', 'staticText', 'lineBreak'): texts[ix] = node.get('name', '')
                elif role in TEXT_FIELDS: texts[ix] = node.get('value', '')
                else: texts[ix] = ''.join(text_of(c) for c in node.get('childrenIx', ()) if out[c].get('role') != 'inlineTextBox')
            return texts[ix]
        for ix in [ix for ix, is_stale in enumerate(stale) if is_stale and 'wordStarts' in out[ix]]:
            text, node = text_of(ix), out[ix]
            starts, ends = word_bounds(text)
            lines = [0] if text else []
            if node.get('role') == 'staticText':
                for child in [c for c in node.get('childrenIx', ()) if out[c].get('role') == 'inlineTextBox'][:-1]: lines.append(lines[-1] + len(out[child].get('name', '')))
            out[ix] = {**node, 'wordStarts': starts, 'wordEnds': ends, 'sentenceStarts': sentence_starts(text), 'sentenceEnds': [], 'lineStartOffsets': lines}

    # ---- strings

    def hidden(self, value):
        """A value with what was typed hidden in every string of it, and the value itself where there is nothing to hide."""
        if isinstance(value, str):
            hidden = self.secrets.hide(value)
            return value if hidden == value else hidden
        if isinstance(value, dict):
            out = {k: v if k in STRUCTURE else self.hidden(v) for k, v in value.items()}
            return value if all(out[k] is value[k] for k in value) else out
        if isinstance(value, list):
            out = [self.hidden(v) for v in value]
            return value if all(a is b for a, b in zip(out, value)) else out
        return value


def quiet_stderr():
    """Has all that this process and those it starts write to stderr go through a filter that keeps where an exception was raised and its type, and nothing else: a message can quote the page's text. What is
    still on its way is written as this process ends, after an exception that ends it too."""
    read_end, write_end = os.pipe()
    real = os.dup(2)
    os.dup2(write_end, 2); os.close(write_end)

    def relay():
        with os.fdopen(read_end, 'rb') as lines:
            for line in lines:
                kept = kept_of_a_traceback(line.decode('utf-8', 'replace'))
                if kept: os.write(real, kept.encode())
    thread = threading.Thread(target=relay, daemon=True, name='quiet-stderr'); thread.start()

    def end():
        sys.stderr.flush()
        os.dup2(real, 2)
        thread.join(2)      # a process that outlived this one would keep the pipe open
    atexit.register(end)


FRAME = re.compile(r'  File "[^"]*", line \d+, in [\w<>]+\s*')
RAISED = re.compile(r'([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt|Warning))(?::.*)?\s*', re.DOTALL)


def kept_of_a_traceback(line):
    """What of a line of stderr may be printed: the head of a traceback, its frames and the type that was raised."""
    if line.startswith('Traceback (most recent call last)') or FRAME.fullmatch(line): return line
    raised = RAISED.fullmatch(line)
    return f'{raised.group(1)}\n' if raised else ''
