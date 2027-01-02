"""Typed text is masked where the engine's parts meet (`main.py --mask-typed`, A11-1210): what the browser's side says is masked before the predictor, the sweeper and the recording have it, and what
the engine sends is masked again. The reader processes and the tree conversion are as they are, the page script says one thing more (below), and without the option this module is not loaded.

What is masked:
  * a key whose name is one character becomes `*`, and its `code`, which tells the letter, is dropped. `*` is what NVDA says for a character typed into a protected field (`PROTECTED_CHAR`, source/speech/speech.py
    `speakTypedCharacters`, NVDA 2026.3.2). Kept: Space outside a field, and a key with Ctrl or Meta and no Alt (a shortcut). Ctrl with Alt is AltGr, and Alt alone writes characters on macOS;
  * the value of an element a person can type in becomes bullets of the same length, in UTF-16 units as the page counts them, with the text below it and the word starts that are made of it;
  * what the page repeats: a whole word that holds what was typed, or a field's value that is no longer the one first seen, `SHORTEST` characters or more of either, becomes bullets wherever it stands.

All of it is done with what is known as each thing is taken, so what the browser's side tells is held until what was typed before it has been heard, and where that cannot be known every text of it is bullets
(typed_order.py, A11-1301).

What was typed is kept in memory only. Keys do not say it all (a paste, a caret moved into a password), and a tree is read after the page has repeated what it was given: so with this option the page says what a field
holds as the person changes it (`typed`, page_script.py), which is kept here and goes no further.

Outside the promise: a field in a closed shadow root, whose value the page script cannot read (the engine then says so in an `error` record), and text a page showed before it was typed.
"""
import atexit, os, re, sys, threading
from urllib.parse import quote, quote_plus

from node_facts import TEXT_FIELDS
from node_words import sentence_starts, word_bounds

BULLET, STAR, SHORTEST = '\u2022', '*', 4
UNTYPED_INPUTS = ('button', 'checkbox', 'color', 'file', 'hidden', 'image', 'radio', 'range', 'reset', 'submit')
NOT_ENDING_A_RUN = ('Shift', 'Control', 'Alt', 'AltGraph', 'Meta', 'CapsLock', 'Dead', 'Process')
COMPOSING = ('Dead', 'Process')      # keys of an input method: their name is kept, and their `code`, which spells what is composed, is not
NAMED_KEY = re.compile(r'[A-Z][A-Za-z0-9]+')      # what a key that types nothing is called; one that types is called what it types, which can be more than one character
CUT_NAME = 190      # page_script.py cuts the text an element's name may be made of at 200: a name this long can be the start of a longer value
HEARD = 'heardAlready'      # on an event whose copy the mask has learned from (typed_order.py): it is not counted twice, and the mark goes no further
ALL_HIDDEN = 'allHidden'      # on a tree or an event that may repeat what the engine has not heard was typed (typed_order.py): all its texts are written as bullets
UNREAD = 'a field that was typed into could not be read (in a closed shadow root), so what it holds may not be masked'
# What the engine's own words are under these names, never the page's or the person's: a person who types "search" does not lose the role `searchBox`
STRUCTURE = frozenset('''e kind type what where role tag htmlTag inputType why ended display key politeness waitedFor doc target state frame nameFrom descriptionFrom defaultActionVerb language hasPopup standardActions
    checked invalidState restriction liveStatus containerLiveStatus liveRelevant containerLiveRelevant sortDirection autoComplete ariaCurrentState authorRole fontFamily axId style attrs reason cause browser
    axRole axIgnored resolution trigger event flag clock shape repeatFocusShape'''.split())
ADDRESS = re.compile(r'[a-z][a-z0-9+.-]*://\S*', re.IGNORECASE)
ADDRESS_ENDS = '/?&=#'
# Files that `AE_*` writes with what the engine was told before this module has seen it
UNMASKED_FILES = ('AE_DUMP', 'AE_RAW', 'AE_CONVERSATION', 'AE_PROFILE', 'AE_HISTORY', 'AE_CHECK_CONVERSION', 'AE_CHECK_KEPT')


def bullets(text):
    """`text` as bullets, one for each UTF-16 unit, its line breaks kept."""
    return ''.join(c if c == '\n' else BULLET * (2 if ord(c) > 0xffff else 1) for c in text)


def squashed(text):
    """`text` without its white space: `textContent`, `innerText` and a tree's value part the same words differently."""
    return ''.join(text.split())


class Secrets:
    """What must not be seen again: the texts, and the one pattern that finds them all. `version` counts its changes, by which a tree that was masked before is masked again.

    A text that is still being made (a run of keys, what a field holds) has a slot: as it grows or is taken back it stays one text, the longest it has been, so that `hunt` of `hunter2` does not hide the words
    of a page that the whole does not. When it becomes another text, the longest is kept too."""
    def __init__(self):
        self.kept = set(); self.slots = {}; self.version = 0      # `slots`: slot -> (the longest the text has been, what it is)
        self.addresses = {}      # an address without its query -> what is sent for it, which stays: a page is not at another address for a word typed on it
        self.compiled = (0, None)

    @property
    def texts(self): return self.kept.union(*self.slots.values())

    @staticmethod
    def worth(text): return len(text) >= SHORTEST and text.strip(BULLET) != ''      # bullets are what a password field gives

    def add(self, text):
        text = text.strip()
        if self.worth(text) and text not in self.kept: self.kept.add(text); self.version += 1

    def put(self, slot, text):
        text = text.strip()
        longest, before = self.slots.get(slot, ('', ''))
        if text == before: return
        if not longest.startswith(text):
            if not text.startswith(longest): self.add(longest)
            longest = text
        if self.worth(longest): self.slots[slot] = (longest, text if self.worth(text) else longest)
        else: self.slots.pop(slot, None)
        self.version += 1

    def end(self, slot):
        """The text of `slot` is made: it is kept."""
        for text in self.slots.pop(slot, ()): self.add(text)

    def pattern(self):
        version, pattern = self.compiled      # read once: a thread that sends a message can be here while a key adds a text
        if version != self.version:
            version, texts = self.version, self.texts
            forms = {r'\s+'.join(map(re.escape, text.split())) for text in texts}
            forms |= {re.escape(encode(text, errors='surrogatepass')) for text in texts for encode in (quote, quote_plus)}      # as an address writes it
            pattern = re.compile('|'.join(sorted(forms, key=len, reverse=True)), re.IGNORECASE) if forms else None
            self.compiled = (version, pattern)
        return pattern

    def hide(self, text):
        """`text` with each word that holds one of them as bullets. Of an address, each part between the marks that part one; what stands before its query is decided once."""
        pattern = self.pattern()
        if not ADDRESS.fullmatch(text): return self.hide_words(pattern, text, '')
        head = re.match(r'[^?#]*', text).group()
        if head not in self.addresses: self.addresses[head] = self.hide_words(pattern, head, ADDRESS_ENDS)
        return self.addresses[head] + self.hide_words(pattern, text[len(head):], ADDRESS_ENDS)

    @staticmethod
    def hide_words(pattern, text, ends):
        if pattern is None: return text
        def parts(c): return c.isspace() or c in ends
        out, done, at = [], 0, 0
        while (found := pattern.search(text, at)):
            start, end = found.span()
            while start > done and not parts(text[start - 1]): start -= 1
            while end < len(text) and not parts(text[end]): end += 1
            out += [text[done:start], ''.join(c if c.isspace() else bullets(c) for c in text[start:end])]
            done = at = end
        return ''.join([*out, text[done:]]) if out else text


def types(key):
    """Whether the name of a key is what it types."""
    return len(key) == 1 or not NAMED_KEY.fullmatch(key) and key != ''


def is_shortcut(event): return bool(event.get('ctrl') or event.get('meta')) and not event.get('alt')


def masked_key(event):
    """A `keydown` without the character it typed."""
    key = event.get('key')
    if not isinstance(key, str) or is_shortcut(event) or not (types(key) or key in COMPOSING): return event
    if key == ' ' and not (event.get('at') or {}).get('editable'): return event
    return {**{k: v for k, v in event.items() if k != 'code'}, 'key': STAR if types(key) else key}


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
        self.unread = set()      # the pages that were told to have a field that cannot be read
        self.runs = {}      # by page, the characters typed since the last key that types none and the last focus move
        self.documents = {}      # by page: (the document, {a field's node: the value first seen}, every value seen in it, `squashed`)
        self.trees = {}      # by page, {id of a node of the last tree: (the node, what it was masked with, it with its strings masked, and the node given for it)}: one that did not change is the same object to the predictor

    # ---- what came

    def incoming(self, kind, body, arrived):
        """The items to be done for this one, in order: itself, masked, or none where it is for the mask alone."""
        if kind == 'heard': return self.heard(body, arrived)
        if kind == 'page':
            if body.get('e') == 'typed': return self.typed_value(body, arrived)
            if body.get('e') == 'closed': self.trees.pop(body.get('page'), None)
            return [(kind, self.masked(body, self.event, self.blanked), arrived)]
        if kind == 'snap': return [(kind, self.masked(body, self.tree, self.blanked_tree), arrived)]
        if kind == 'verify': return [(kind, {k: v for k, v in body.items() if k not in ('diff', 'ax')}, arrived)]      # the differences are nodes of a tree, with no field about them to tell by
        if kind == 'failed': return []      # for AE_DUMP alone, which is not written; masked, what it decides of an address would stay
        if kind in ('facts', 'followed', 'scope', 'listening', 'error'): return [(kind, self.masked(body, self.hidden, self.blanked), arrived)]
        return [(kind, body, arrived)]

    # ---- events

    def typed_value(self, event, arrived):
        """What a field holds as the person changes it (page_script.py `typed`), which is kept. Where the field could not be read, the items that say so, once for a page: nothing then says that all was masked."""
        page, value = event.get('page'), event.get('value')
        if event.get('unread') is True and page not in self.unread:
            self.unread.add(page)
            return [('error', {'t': event.get('t'), 'page': page, 'where': 'mask', 'message': UNREAD}, arrived)]
        if isinstance(value, str):
            self.seen(page).add(squashed(value))
            self.secrets.put(('typed', page, event.get('doc'), event.get('inFrame'), event.get('field')), value)
        return []

    def heard(self, event, arrived):
        """A page's event as the browser's side hears it, ahead of the event itself (typed_order.py): what it says was typed is learned, and it goes no further."""
        if event.get('e') == 'typed': return self.typed_value(event, arrived)
        self.learn_key(event)
        return []

    def learn_key(self, event):
        """What a `keydown` adds to the run of characters typed, and the run's end at a focus move."""
        if event.get('e') == 'focusin': self.end_run(event.get('page'))
        if event.get('e') == 'keydown': self.typed_key(event.get('page'), event)

    def event(self, event):
        """A page's event: its key without its character, a field's value as bullets, and the rest without what was typed."""
        name, page = event.get('e'), event.get('page')
        if event.get(HEARD): event = {k: v for k, v in event.items() if k != HEARD}
        else: self.learn_key(event)
        if name == 'keydown': event = masked_key(event)
        if isinstance(event.get('focusTree'), dict): event = {**event, 'focusTree': {**event['focusTree'], 'nodes': self.part(page, event['focusTree']['nodes'])}}
        if isinstance(event.get('control'), dict): event = {**event, 'control': self.control(page, event['control'])}
        if isinstance(event.get('names'), list): event = {**event, 'names': [self.name(page, name) for name in event['names']]}
        if isinstance(event.get('pictured'), str): event = {**event, 'pictured': self.name(page, event['pictured'])}
        if isinstance(event.get('next'), dict): event = {**event, 'next': {**event['next'], 'names': [self.name(page, name) for name in event['next'].get('names') or []]}}
        return self.hidden(event)

    def typed_key(self, page, event):
        """Keeps what a `keydown` adds to the run of characters typed on its page."""
        key = event.get('key') or ''
        run = self.runs.get(page, '')
        if types(key) and not is_shortcut(event): run += key
        elif key == 'Backspace': run = run[:-1]
        elif key in NOT_ENDING_A_RUN or is_shortcut(event) and key != 'v': return
        else: return self.end_run(page)
        self.runs[page] = run
        self.secrets.put(('run', page), run)

    def end_run(self, page):
        self.runs.pop(page, None)
        self.secrets.end(('run', page))

    def control(self, page, control):
        """A control's note (page_script.py `controlNote`): where it is of a field (`noteField` gives it `readOnly`), its value and the text inside it are bullets."""
        if 'readOnly' not in control: return control
        names = control.get('names') or {}
        for value in (control.get('value'), names.get('text')):
            if isinstance(value, str) and value: self.seen(page).add(squashed(value))
        return {**control, **({'value': bullets(control['value'])} if isinstance(control.get('value'), str) else {}),
                'names': {source: bullets(text) if source == 'text' else text for source, text in names.items()}}

    def name(self, page, name):
        """One of the texts an element's name may be made of: a field's own text is among them, and is told by being a value seen on its page, or, cut short, the start of one."""
        if not isinstance(name, str) or not name: return name
        seen, text = self.seen(page), squashed(name)
        return bullets(name) if text in seen or len(name) >= CUT_NAME and any(value.startswith(text) for value in seen) else name

    def seen(self, page): return self.documents.setdefault(page, (None, {}, set()))[2]

    # ---- trees

    def part(self, page, nodes):
        """The part of a tree that a `focusin` carries (focus_tree.py), masked as a whole tree is."""
        inside = self.inside_a_field(nodes)
        self.learn_fields(page, nodes, inside, None)
        out = [self.node(node, ix in inside, is_field(node)) for ix, node in enumerate(nodes)]
        self.boxes_follow(nodes, out)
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
        masked = [was[2] if was and was[0] is node and was[1] == now else self.node(node, *now[1:]) for node, now, was in zip(nodes, how, held)]
        out = list(masked)
        self.boxes_follow(nodes, out)
        self.remade_marks(nodes, out)
        out = [was[3] if was and was[3] == node else node for node, was in zip(out, held)]      # the same as was given before: the same object
        self.trees[page] = {id(node): (node, now, plain, given) for node, now, plain, given in zip(nodes, how, masked, out)}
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
            if value: seen.add(squashed(value))
            if first.setdefault(key, value) != value: self.secrets.put(('field', page, document, key), value)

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
            typed = inside and name in ('name', 'value', 'description') or field and name == 'value'
            masked = bullets(value) if typed and isinstance(value, str) and value else self.hidden(value)
            if masked is not value: changes[name] = masked
        return {**node, **changes} if changes else node

    @staticmethod
    def boxes_follow(nodes, out):
        """A line of a wrapped text holds only its part of what is repeated, and is not found by itself: each `inlineTextBox` is given its part of its masked `staticText`."""
        for node, masked in zip(nodes, out):
            whole = node.get('name', '')
            if node.get('role') != 'staticText' or masked.get('name', '') == whole: continue
            boxes = [c for c in node.get('childrenIx', ()) if out[c].get('role') == 'inlineTextBox']
            lines_of_it = ''.join(nodes[c].get('name', '') for c in boxes) == whole
            at = 0
            for c in boxes:
                own = nodes[c].get('name', '')
                part = masked['name'][at:at + len(own)] if lines_of_it and len(masked['name']) == len(whole) else bullets(own)
                at += len(own)
                if part != out[c].get('name'): out[c] = {**out[c], 'name': part}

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

    # ---- in doubt

    def masked(self, body, mask_it, blank):
        """`body` masked by `mask_it`, which also learns from it; one marked `ALL_HIDDEN` is blanked after. What was decided for an address of that one is undone: it was not sent, and what is typed in it may be heard yet."""
        if not body.get(ALL_HIDDEN): return mask_it(body)
        decided = dict(self.secrets.addresses)
        masked = mask_it(body)
        self.secrets.addresses = decided
        return blank(masked, set(decided.values()))

    def blanked_tree(self, snap, sent):
        """A masked tree with every text as bullets: its nodes, roles and order stay."""
        nodes = snap['nodes']
        out = [self.blanked(node, sent) for node in nodes]
        self.remade_marks(nodes, out)
        return {**self.blanked({k: v for k, v in snap.items() if k != 'nodes'}, sent), 'nodes': out}

    def blanked(self, value, sent):
        """A value with every string in it as bullets, but for the engine's own words. Of an address, the part before its query stays where it was `sent` before, so that the page is not at another address."""
        if isinstance(value, dict): return {k: v if k in STRUCTURE else self.blanked(v, sent) for k, v in value.items()}
        if isinstance(value, list): return [self.blanked(v, sent) for v in value]
        if not isinstance(value, str): return value
        if not ADDRESS.fullmatch(value): return bullets(value)
        head = re.match(r'[^?#]*', value).group()
        return head + bullets(value[len(head):]) if head in sent else bullets(value)

    # ---- strings

    def hidden(self, value):
        """A value with what was typed hidden in every string of it, and the value itself where there is nothing to hide."""
        if isinstance(value, str):
            masked = self.secrets.hide(value)
            return value if masked == value else masked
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
