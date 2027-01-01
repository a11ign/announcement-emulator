"""The page's own code for one element (A11-1136): from the words a reader said to the element, and from its names to the listeners, timers, observers and media calls in the scripts the saved page is served with.
A static reading: code that is built at run time can be missed, and no script is run."""
import bisect, collections, hashlib, html.parser, json, os, re

import check_pages
import frozen_pages
import snapshot_homes

# the words NVDA says for what a thing is or how it is, which name nothing
ROLES = frozenset(('link', 'button', 'heading', 'dialog', 'focused', 'linked', 'same page', 'clickable', 'collapsed', 'expanded', 'checked', 'not checked', 'visited', 'menu item', 'tab', 'selected', 'not selected',
                   'edit', 'list item', 'list', 'graphic', 'slider', 'section', 'region', 'document', 'read only', 'required', 'editable', 'opens dialog', 'current page', 'toggle button', 'not pressed', 'pressed',
                   'combo box', 'check box', 'radio button', 'spin button', 'menu button', 'split button', 'switch', 'list box', 'search', 'frame', 'clickable image'))
ROLE_PATTERN = re.compile(r'(?:level \d+|with \d+ items|\d+ of \d+|.* landmark)\Z')
PROBE_FIELD = re.compile(r'\A(\w+): (".*")\Z', re.S)      # a probe's answer, `field: "phrase"` (channels.probe_units)
MOST_ELEMENTS_A_NAME = 5
MOST_ELEMENTS = 5
ANCESTORS = 4
MOST_DESCENDANTS = 20
LONGEST_FUNCTION = 8000      # an enclosing function longer than this is a whole module, and names everything
EXCERPT = 160
VOID_TAGS = frozenset(('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'))
LABEL_ATTRIBUTES = ('aria-label', 'alt', 'title', 'value', 'placeholder')
EVENT_NAMES = frozenset('click dblclick keydown keyup keypress focus focusin focusout blur change input submit scroll resize load mouseenter mouseleave mouseover mouseout mousedown mouseup pointerdown pointerup touchstart touchend '
                        'touchmove transitionend animationend play pause ended timeupdate MSPointerUp visibilitychange'.split())


def parts(phrase):
    """What a phrase says beyond roles and states: its comma-separated parts that name something."""
    found = PROBE_FIELD.match(phrase or '')
    if found:
        try: phrase = json.loads(found[2])
        except ValueError: pass
    phrase = re.sub('[\ue000-\uf8ff]', '', phrase or '')      # the glyphs of an icon font, which no code writes
    return [part for part in (p.strip() for p in phrase.split(', ')) if part and part.lower() not in ROLES and not ROLE_PATTERN.match(part.lower())]


def key(text):
    """The content of a phrase or a label: numbers masked, and case, spaces and punctuation ignored."""
    return ''.join(c for c in re.sub(r'\d+(?:[:.]\d+)*', '#', text or '').lower() if c.isalnum() or c == '#')


def names_something(content): return sum(c.isalpha() for c in content) >= 3


# ---- the page's elements

class Element:
    def __init__(self, tag, attrs, parent, where):
        self.tag, self.attrs, self.parent, self.where = tag, attrs, parent, where
        self.children, self.pieces = [], []

    def text(self): return ' '.join(piece if isinstance(piece, str) else piece.text() for piece in self.pieces)

    def own_text(self): return ' '.join(piece for piece in self.pieces if isinstance(piece, str)).strip()

    def walk(self):
        yield self
        for child in self.children: yield from child.walk()


class Tree(html.parser.HTMLParser):
    def __init__(self, where):
        super().__init__(convert_charrefs=True)
        self.where = where
        self.root = self.open = Element('', {}, None, where)

    def handle_starttag(self, tag, attrs):
        element = Element(tag, {name: value or '' for name, value in attrs}, self.open, self.where)
        self.open.children.append(element)
        if tag not in ('script', 'style'): self.open.pieces.append(element)      # what a script or style holds is no text of the element around it
        if tag not in VOID_TAGS: self.open = element

    def handle_endtag(self, tag):
        found = self.open
        while found.parent and found.tag != tag: found = found.parent
        if found.parent: self.open = found.parent

    def handle_data(self, data):
        if data.strip(): self.open.pieces.append(data.strip())


def parse(text, where):
    tree = Tree(where)
    tree.feed(text); tree.close()
    return tree.root


def labels(element):
    yield element.text()
    for name in LABEL_ATTRIBUTES:
        if element.attrs.get(name): yield element.attrs[name]


def deepest(found):
    """Those of the elements that hold no other of them."""
    holders = set()
    for element in found:
        parent = element.parent
        while parent: holders.add(id(parent)); parent = parent.parent
    return [element for element in found if id(element) not in holders]


def elements_for(roots, phrases, focus_names):
    """The elements the phrases name: by all their content together, else by one part of it, else by an id the focus events named."""
    all_elements = [e for root in roots for e in root.walk() if e.tag and e.tag not in ('script', 'style', 'html', 'body', 'head', 'title')]
    named = [parts(phrase) for phrase in phrases]
    keyed_elements = [(element, {key(label) for label in labels(element)}) for element in all_elements]
    for wanted in ({key(''.join(p)) for p in named}, {key(part) for p in named for part in p}):
        wanted = {w for w in wanted if names_something(w)}
        found = deepest([element for element, keys in keyed_elements if keys & wanted])
        if found: return found
    ids = {name for name in focus_names if name in {part for p in named for part in p}}
    return [element for element in all_elements if element.attrs.get('id') in ids]


def camel(name): return re.sub(r'-(\w)', lambda m: m[1].upper(), name)


def own_names(element):
    """[(name, spelling)] of one element: id, classes and `data-*`, the last in both spellings."""
    out = []
    if element.attrs.get('id'): out.append((element.attrs['id'], element.attrs['id']))
    out += [(cls, cls) for cls in element.attrs.get('class', '').split()]
    for name in element.attrs:
        if name.startswith('data-'): out += [(name, name), (name, f'dataset.{camel(name[5:])}')]
    return out


def holds_value(element): return bool(re.fullmatch(r'\D{0,2}\d+(?:[:.,]\d+)*\D{0,3}', element.own_text()))


def names_of(roots, elements, numeric):
    """({spelling: name}, [names dropped as too common]) of the elements, their descendants that hold the changing value and up to four ancestors."""
    carriers = collections.Counter(name for root in roots for e in root.walk() for name in {n for n, _ in own_names(e)})
    found, dropped = {}, set()
    for element in elements:
        below = [e for e in element.walk() if e is not element]
        chosen = [element, *([e for e in below if holds_value(e)] if numeric else below)[:MOST_DESCENDANTS]]
        above = element.parent
        while above and above.tag and len(chosen) <= MOST_DESCENDANTS + ANCESTORS:
            if above.tag not in ('html', 'body'): chosen.append(above)
            above = above.parent
        for e in chosen:
            for name, spelling in own_names(e):
                if len(name) < 3: continue
                if carriers[name] > MOST_ELEMENTS_A_NAME: dropped.add(name)
                else: found[spelling] = name
    return found, sorted(dropped)


# ---- reading a script

TOKEN = re.compile(r'(?P<line>//[^\n]*)|(?P<block>/\*.*?(?:\*/|\Z))|(?P<string>"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\')|(?P<tick>`)|(?P<slash>/)|(?P<bracket>[()\[\]{}])', re.S)
TEMPLATE_END = re.compile(r'(?:\\.|[^`\\$]|\$(?!\{))*(`|\$\{|\Z)', re.S)
REGEX = re.compile(r'/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\[\n])+/[a-z]*')
REGEX_AFTER_WORD = re.compile(r'(?:return|typeof|case|delete|void|in|of|new|do|else|throw)\Z')
NOT_FUNCTIONS = frozenset(('if', 'for', 'while', 'switch', 'catch', 'with'))
CLOSING = {')': '(', ']': '[', '}': '{'}


class Script:
    """One script with its comments blanked, its brackets paired, and where its strings and regular expressions are."""
    def __init__(self, text):
        self.text = text
        code, self.pairs, self.spans = list(text), {}, []
        stack, position = [], 0
        while True:
            match = TOKEN.search(text, position)
            if not match: break
            kind, start, position = match.lastgroup, match.start(), match.end()
            if kind in ('line', 'block'):
                code[start:position] = [c if c == '\n' else ' ' for c in text[start:position]]
            elif kind == 'string': self.spans.append((start, position))
            elif kind == 'slash': position = self.regex_end(code, start)
            elif kind == 'tick': position = self.template(start, position, stack)
            elif match[0] in '([{': stack.append((match[0], start))
            else:
                while stack:
                    opened, at = stack.pop()
                    if opened == '`':
                        if match[0] == '}': position = self.template(start, position, stack); break
                        continue
                    if opened == CLOSING[match[0]]: self.pairs[at], self.pairs[start] = start, at; break
        self.code = ''.join(code)
        self.spans.sort()
        self.starts = [start for start, _ in self.spans]
        self.lines = [0, *(m.end() for m in re.finditer('\n', text))]

    def regex_end(self, code, start):
        """Past the regular expression that starts here, or past the slash where it divides."""
        at = start - 1
        while at >= 0 and code[at] in ' \t\r\n': at -= 1
        before = ''.join(code[max(0, at - 9):at + 1])
        if at >= 0 and code[at] not in '(,=:[!&|?{};+-*%<>~^}' and not (REGEX_AFTER_WORD.search(before) and not re.search(r'[\w$.]' + REGEX_AFTER_WORD.pattern, before)): return start + 1
        match = REGEX.match(self.text, start)
        if not match: return start + 1
        self.spans.append((start, match.end()))
        return match.end()

    def template(self, start, position, stack):
        """Past the piece of a template that starts at `position`; a `${` is pushed, so that its `}` comes back here."""
        match = TEMPLATE_END.match(self.text, position)
        self.spans.append((start, match.end()))
        if match[1] == '${': stack.append(('`', match.end()))
        return match.end()

    def in_string(self, at):
        i = bisect.bisect_right(self.starts, at) - 1
        return i >= 0 and self.spans[i][0] < at < self.spans[i][1]

    def place(self, at):
        line = bisect.bisect_right(self.lines, at)
        return line, at - self.lines[line - 1] + 1

    def before(self, at):
        while at > 0 and self.code[at - 1] in ' \t\r\n': at -= 1
        return at

    def word_before(self, at):
        end = at = self.before(at)
        while at > 0 and (self.code[at - 1].isalnum() or self.code[at - 1] in '_$'): at -= 1
        return self.code[at:end], at

    def function_start(self, brace):
        """Where the function whose body opens at `brace` starts, or None where the brace opens no function body."""
        at = self.before(brace)
        if self.code[at - 2:at] == '=>':
            at = self.before(at - 2)
            return self.pairs.get(at - 1, at) if self.code[at - 1] == ')' else self.word_before(at)[1]
        if at == 0 or self.code[at - 1] != ')': return None
        opened = self.pairs.get(at - 1)
        if opened is None: return None
        word, start = self.word_before(opened)
        return None if word in NOT_FUNCTIONS else start

    def expression_end(self, at):
        while at < len(self.code):
            c = self.code[at]
            if c in '([{' and at in self.pairs: at = self.pairs[at]
            elif c in ',;)]}' and not self.in_string(at): break
            at += 1
        return at

    def functions(self):
        """[(start, end)] of every function: those with a body, and arrows that are one expression."""
        found = []
        for opened, closed in self.pairs.items():
            if self.code[opened] == '{' and opened < closed and (start := self.function_start(opened)) is not None: found.append((start, closed + 1))
        for match in re.finditer(r'=>\s*(?![\s{])', self.code):
            if not self.in_string(match.start()): found.append((self.word_before(match.start())[1], self.expression_end(match.end())))
        return sorted(found)

    def arguments(self, opened):
        """The texts of a call's arguments, from its `(`."""
        closed = self.pairs.get(opened)
        if closed is None: return []
        out, start, at = [], opened + 1, opened + 1
        while at < closed:
            end = self.expression_end(at)
            if end >= closed: break
            if self.code[end] == ',': out.append(self.code[start:end].strip()); start = end + 1
            at = end + 1
        return [*out, self.code[start:closed].strip()]


LISTENERS = re.compile(r'\.(?P<method>addEventListener|on|one|bind|click|dblclick|keyup|keydown|keypress|focus|focusin|focusout|blur|change|submit|scroll|resize|load|mouseenter|mouseleave|hover)\s*(?P<open>\()')
ASSIGNED = re.compile(r'\.on[a-z]+\s*=(?!=)')
TIMERS = re.compile(r'(?<![\w$.])(?:window\.)?(?:setTimeout|setInterval|requestAnimationFrame)\s*(?P<open>\()')
OBSERVERS = re.compile(r'(?<![\w$])new\s+(?:window\.)?(?:Intersection|Mutation|Resize|Performance)Observer\s*(?P<open>\()')
MEDIA = re.compile(r'\.(?:play|pause)\s*(?P<open>\()')
ALWAYS_LISTEN = ('addEventListener', 'on', 'one', 'bind')
ON_THE_PAGE = re.compile(r'(?:(?<![\w$.])(?:document|window)(?:\.body|\.documentElement)?|\$\(\s*(?:document|window|["\'](?:body|html)["\'])\s*\)(?:\s*\.off\([^()]*\))?)\Z')
ACTS = re.compile(r'\.(?:play|pause|focus)\s*\(')
CONSTANT = re.compile(r'(?<![\w$])(?:[A-Z][A-Z0-9_]*_(?:MS|DELAY|DURATION|TIMEOUT|INTERVAL)|\w*(?:Ms|Delay|Duration|Timeout|Interval))\s*=\s*\d+')
ONCE = re.compile(r'once\s*:\s*(?:!0|true)')


def token(spelling): return re.compile(r'(?<![\w$-])' + re.escape(spelling) + r'(?![\w$-])')


def calls(script):
    """(kind, start, open bracket or None, end) of every place in the code that could be of interest."""
    for kind, pattern in (('listener', LISTENERS), ('timer', TIMERS), ('observer', OBSERVERS), ('media', MEDIA)):
        for match in pattern.finditer(script.code):
            opened = match.start('open')
            if opened not in script.pairs: continue      # a bracket inside a string is no bracket, so this leaves those calls out too
            if kind == 'listener' and match['method'] not in ALWAYS_LISTEN and not re.match(r'\s*(?:async\s+)?(?:function\b|\(?[\w$,\s]*\)?\s*=>)', script.code[opened + 1:opened + 80]): continue
            yield kind, match.start(), opened, script.pairs[opened] + 1
    for match in ASSIGNED.finditer(script.code):
        if not script.in_string(match.start()): yield 'listener', match.start(), None, script.expression_end(match.end())
    for start, end in script.spans:
        words = script.code[start + 1:end - 1].split()
        handed = len(words) > 1 or re.match(r'\s*,\s*(?:async\s+)?(?:function\b|\(?[\w$,\s]*\)?\s*=>)', script.code[end:end + 80])      # one name alone is a listener only where a function follows it
        if words and handed and all(w.split('.')[0] in EVENT_NAMES for w in words) and not re.search(r'(?:addEventListener|\.on|\.one|\.bind)\s*\(\s*\Z', script.code[max(0, start - 30):start]):
            yield 'event names', start, None, end


def statement_start(script, at):
    start = max(script.code.rfind(c, max(0, at - 200), at) for c in ';{}') + 1
    return start or max(0, at - 200)


class Names:
    """The wanted names of one script, and which of them a place's own or enclosing function holds."""
    def __init__(self, script, wanted):
        self.script, self.wanted = script, wanted
        self.patterns = [(spelling, token(spelling)) for spelling in wanted if spelling in script.code]
        self.functions = None      # read only where a place's own code holds no name

    def held_in(self, code): return sorted({self.wanted[spelling] for spelling, pattern in self.patterns if pattern.search(code)})

    def held_by(self, at, own):
        """([names], the code that holds them): the place's own, else the smallest function around it that holds one."""
        held = self.held_in(own)
        if held or not self.patterns: return held, own
        if self.functions is None: self.functions = self.script.functions()
        for begin, end in sorted((f for f in self.functions if f[0] <= at < f[1] and f[1] - f[0] <= LONGEST_FUNCTION), key=lambda f: f[1] - f[0]):
            if held := self.held_in(self.script.code[begin:end]): return held, self.script.code[begin:end]
        return [], own


def places(script, wanted):
    """[{kind, line, column, excerpt, ...}] of the places whose own or enclosing function holds a wanted name, then those on the whole page that play, pause or move the focus and name none. `wanted` is {spelling: name}."""
    names = Names(script, wanted)
    named, on_page = [], []
    for kind, at, opened, end in calls(script):
        start = statement_start(script, at)
        own = script.code[start:end]
        held, holder = names.held_by(at, own)
        whole_page = kind == 'listener' and ON_THE_PAGE.search(script.code[max(0, at - 80):at]) and ACTS.search(own)
        if not (held or whole_page): continue
        line, column = script.place(at)
        arguments = script.arguments(opened) if opened is not None else []
        found = {'kind': kind, 'line': line, 'column': column, 'excerpt': ' '.join(script.text[max(start, at - 60):at + EXCERPT].split()), 'names': held, 'own': bool(held) and holder is own}
        if kind == 'listener' and len(arguments) > 2: found['options'] = ' '.join(arguments[-1].split())[:80]
        if ONCE.search(found.get('options', '')) or script.code[at:at + 5] == '.one(': found['once'] = True
        constants = sorted(set(' '.join(c.split()) for c in CONSTANT.findall(holder)))
        if constants: found['constants'] = constants[:8]
        (named if held else on_page).append(found)
    return sorted(named, key=lambda f: (not f['own'], f['line'], f['column'])), on_page


# ---- the saved page

def scripts_of(document):
    """[(offset of its first character, text, type)] of the document's inline scripts."""
    out = []
    for match in re.finditer(r'<script\b([^>]*)>(.*?)</script\b[^>]*>', document, re.I | re.S):
        if not re.search(r'\ssrc\s*=', match[1], re.I) and match[2].strip():
            kind = re.search(r'\stype\s*=\s*["\']?([^"\'\s>]+)', match[1], re.I)
            out.append((match.start(2), match[2], (kind[1] if kind else '').lower()))
    return out


class SavedPage:
    """One saved page as its server answers it: the document and every recorded script, so that a blocked or repaired file is not shown as if it had run."""
    def __init__(self, directory):
        index, repairs = frozen_pages.loaded_snapshot(directory)
        self.clock, self.timers = index.get('clock'), frozen_pages.timers_of(index) or 'live'
        self.document, self.files = '', {}
        for entry_key, entry in index['entries'].items():
            method, url = entry_key.split(' ', 1)
            mime = frozen_pages.mime_of(entry['contentType'])
            is_document = url == f"{index['origins'][0]}{index['path']}"
            if method != 'GET' or not (is_document or 'javascript' in mime): continue
            status, _, body = frozen_pages.answer_for(directory, index, repairs, lambda b: b, method, frozen_pages.request_path(index, url))
            if status != 200 or body is None: continue
            data = frozen_pages.body_bytes(directory, body)
            if is_document: self.document, self.document_hash = data.decode('utf-8', 'replace'), hashlib.sha256(data).hexdigest()[:12]
            else: self.files[hashlib.sha256(data).hexdigest()[:12]] = data.decode('utf-8', 'replace')
        self.tree = parse(self.document, 'the page')
        self.sources = [(name, text, 0) for name, text in self.files.items()]      # (file hash, text, offset in the file)
        self.settings = []
        for offset, text, kind in scripts_of(self.document):
            if 'json' in kind: self.settings.append(text)
            else: self.sources.append((self.document_hash, text, offset))
        self.parsed = {}

    def script(self, i):
        if i not in self.parsed: self.parsed[i] = Script(self.sources[i][1])
        return self.parsed[i]

    def string_trees(self, phrases):
        """The elements of the HTML strings in scripts that hold a part of the phrases."""
        wanted = [part for phrase in phrases for part in parts(phrase) if names_something(key(part))]
        out = []
        for i, (_, text, _) in enumerate(self.sources):
            if not any(part in text for part in wanted): continue
            script = self.script(i)
            for start, end in script.spans:
                piece = script.code[start + 1:end - 1]
                if '<' in piece and any(part in piece for part in wanted):
                    out.append(parse(re.sub(r'\\(.)', lambda m: {'n': '\n', 't': '\t', 'r': '\r'}.get(m[1], m[1]), piece), 'a string in a script'))
        return out

    def setting_names(self, phrases):
        """{key: key} of the settings whose value is a part of the phrases, for a label that no element holds: a library builds the element and takes its words from there."""
        wanted = {part for phrase in phrases for part in parts(phrase) if names_something(key(part))}
        texts = [*self.settings, *(text for _, text, _ in self.sources)]
        found = {m for part in wanted for text in texts if part in text for m in re.findall(r'["\']?([A-Za-z_]\w{3,})["\']?\s*:\s*["\']' + re.escape(part) + r'["\']', text)}
        return {name: name for name in found if name.lower() not in ('name', 'label', 'title', 'text', 'value', 'type')}

    def places_for(self, wanted):
        named, on_page = [], []
        for i, (name, text, offset) in enumerate(self.sources):
            if not (any(s in text for s in wanted) or ACTS.search(text)): continue
            script = self.script(i)
            line0 = self.document.count('\n', 0, offset) if offset else 0
            column0 = offset - self.document.rfind('\n', 0, offset) - 1 if offset else 0
            for found, out in zip(places(script, wanted), (named, on_page)):
                out += [{'file': name, **f, 'line': f['line'] + line0, 'column': f['column'] + (column0 if f['line'] == 1 else 0)} for f in found]
        named += [f for f in self.handler_attributes() if wanted and any(token(s).search(f['excerpt']) for s in wanted)]
        return sorted(named, key=lambda f: not f['own']), on_page

    def handler_attributes(self):
        """The `on...=` handlers written in the document's elements."""
        for match in re.finditer(r'<[a-zA-Z][^<>]*?\son[a-z]+\s*=\s*(["\'])(?:(?!\1).)*\1[^<>]*>', self.document, re.S):
            line = self.document.count('\n', 0, match.start()) + 1
            yield {'file': self.document_hash, 'kind': 'listener', 'line': line, 'column': match.start() - self.document.rfind('\n', 0, match.start()), 'excerpt': ' '.join(match[0].split())[:EXCERPT], 'names': [], 'own': True}

    def for_unit(self, phrases, focus_names, numeric):
        """What the code holds for the thing the phrases name."""
        roots = [self.tree, *self.string_trees(phrases)]
        elements = elements_for(roots, phrases, focus_names)
        out = {'clock': self.clock, 'timers': self.timers, 'scripts read': len(self.sources), 'missing': []}
        if len(elements) > MOST_ELEMENTS: out['missing'].append(f'{len(elements)} elements have these words, only the first {MOST_ELEMENTS} are followed')
        elements = elements[:MOST_ELEMENTS]
        wanted, dropped = names_of(roots, elements, numeric)
        if not elements:
            out['missing'].append('no element of the page or of a string in its scripts has these words')
            wanted = self.setting_names(phrases)
        out['elements'] = [{'tag': e.tag, 'in': e.where, **({'id': e.attrs['id']} if e.attrs.get('id') else {})} for e in elements]
        out['names'], out['names dropped'] = sorted(wanted), dropped
        out['places'], out['on the whole page'] = self.places_for(wanted)
        return out


def find_snapshot(port, path, homes):
    """The snapshot folder of the page a capture read on `port` at `path`: the first home whose serve.json has the port, then its snapshot with that address and path."""
    for home in homes:
        page = next((p for p in snapshot_homes.serve_json(home).get('pages', []) if p['port'] == port and p['path'] == path), None)
        root = os.path.join(home, 'snapshots')
        if page is None or not os.path.isdir(root): continue
        for directory in frozen_pages.snapshot_dirs(root):
            index = frozen_pages.load(os.path.join(directory, 'index.json'))
            if index['address'] == page.get('address') and index['path'] == path: return directory
    return None


def known_homes():
    """Every home of saved pages that rounds.txt names, after the first one."""
    named = dict.fromkeys(found.snapshots for found in snapshot_homes.rounds(check_pages.ROUNDS) if found.snapshots and not found.kept)
    return [os.path.join(snapshot_homes.shared_folder(), folder) for folder in ('frozen-pages', *named)]
