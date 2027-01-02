"""One miss's seven places, from what each side holds of it. No NVDA, no files: `sides` reads the two readers, and a test makes them by hand."""
import dataclasses, difflib, re, urllib.parse

from box_tree import inputs, markup
from box_tree import record as records
from box_tree.nodes import unescaped_attributes

from first_difference import match, places
from first_difference.places import BROWSER, BUFFER, FOCUS, GIVEN, KEY, SCORER, WORDS

LINK_OR_BUTTON = ('30', '43')      # what a unit is said of with all that is in it: `ROLE_SYSTEM_LINK`, `ROLE_SYSTEM_PUSHBUTTON`
GENERIC = ('1060', '20', '10')      # containers that carry no role of their own, which the two sides need not nest alike: `IA2_ROLE_SECTION`, `ROLE_SYSTEM_GROUPING`, `ROLE_SYSTEM_CLIENT`
NOTHING = 'nothing said'
NOT_KEYS = ('load', 'click')      # units/build_units.py `KEYS`: how the title and the field came about
SIZE_TOLERANCE = 2      # pixels: Edge 156 and Chromium 159 round one box differently (18100, A11-1297)
MASKS = (('msaaStates', 'IAccessible::state_'), ('ia2States', 'IAccessible2::state_'))
ATTRIBUTE = 'IAccessible2::attribute_'


@dataclasses.dataclass
class Box:
    """What the box's capture holds of one unit."""
    source: str                     # the capture file
    address: str = None
    words: str = None               # None where the box listed nothing at the unit's place
    earlier: list = None            # what it listed before it, in the same channel
    key: object = None              # the `box_tree.record.Key` that said the words
    nodes: list = None              # `match.nodes` of the buffer at that key
    target: object = None           # the node the words are of
    focus: list = None              # the browser's answers of the focus object and its ancestors
    lacks: str = None               # why there is no key or no buffer


@dataclasses.dataclass
class Ours:
    """What Foresay had and said of it."""
    source: str                     # the table of units
    tree_source: str = None         # the recording its tree came from
    unit: dict = None               # the unit's row
    earlier: list = None            # Foresay's words of the units before it
    address: str = None
    nodes: list = None              # `match.nodes` of the buffer of its tree
    answers: dict = None            # {control ID: what the browser answered of it, in the shape of the box's focus object}
    lacks: str = None


def walk_of(key):
    """A key as both sides name it: a walk back is the same list, and `nvda+tab` is the report of a Tab."""
    key = (key or '').lower()
    if key == 'nvda+tab': return 'tab'
    return key[len('shift+'):] if key.startswith('shift+') and len(key) == len('shift+') + 1 else key


def _page(address):
    split = urllib.parse.urlsplit(address or '')
    return f'{split.port}{split.path}' if address else None


def _address(value):
    """A link's address without the host: the box and this host serve one saved page under different names."""
    split = urllib.parse.urlsplit(value or '')
    return urllib.parse.urlunsplit(('', '', split.path, split.query, split.fragment)) if split.scheme in ('http', 'https') else value or ''


def _flat(text): return re.sub(r'\s+', ' ', text)      # a run of white space is one space, and one space is not nothing


def said_elements(target):
    """The target, what else is in the link or button round it (else in the target itself), and its containers, the innermost first: where two differ, the first of these is named."""
    containers = target.ancestors
    return containers, next((node for node in (target, *containers) if node.element.role in LINK_OR_BUTTON), target)


def _within(node, outer): return node is outer or outer in node.ancestors


def places_of(box, ours):
    """The seven places of the unit, in order."""
    found = {name: places.Place(name) for name in places.ORDER}
    _key(found[KEY], box, ours)
    matches = _elements(found, box, ours)
    _browser(found[BROWSER], box, ours, matches)
    _focus(found[FOCUS], box, ours, matches)
    _said(found[WORDS], found[SCORER], box, ours)
    return [found[name] for name in places.ORDER]


def _sources(box, ours): return {'box_from': f'{box.source} step {box.key.index}' if box.key else box.source, 'ours_from': ours.tree_source}


def _key(place, box, ours):
    """The same key, on the same page, with the state at that key recorded on both sides. The page's state itself is compared where it is: in the elements."""
    if box.key is None: place.lacks(box.lacks or 'no step of the box said the words'); return
    if ours.unit['key'] in NOT_KEYS: place.lacks('the key: the table names this unit by how it came about, not by a key')
    else: place.compare('key', walk_of(box.key.key), walk_of(ours.unit['key']), f'{box.source} step {box.key.index}', f"{ours.source} unit {ours.unit['channel']} {ours.unit['i']}")
    if box.nodes is None: place.lacks(box.lacks or 'no buffer of the box at that key')
    if ours.nodes is None: place.lacks(ours.lacks or "no tree of the page in Foresay's recording")
    if box.nodes is not None and ours.nodes is not None: place.compare('page', _page(box.address), _page(ours.address), **_sources(box, ours))


def _elements(found, box, ours):
    """Places 3 and 4: fills them, and returns {box node: Foresay's node} of the elements the words are of."""
    given, buffer = found[GIVEN], found[BUFFER]
    for side, nodes, lacks in (("the box's buffer", box.nodes, box.lacks), ("Foresay's tree", ours.nodes, ours.lacks)):
        if nodes is None: given.lacks(lacks or side); buffer.lacks(lacks or side)
    if box.nodes is None or ours.nodes is None: return {}
    if box.target is None:
        for place in (given, buffer): place.lacks('where the key left the cursor, or the element of the focus')
        return {}
    containers, anchor = said_elements(box.target)
    inside = [node for node in box.nodes if node is not box.target and _within(node, anchor) and node not in containers]
    matches, sources = {}, _sources(box, ours)
    for node in (box.target, *inside, *containers):
        mine, why = match.match(node, box.nodes, ours.nodes, set(matches.values()))
        more = {'element': node.label, 'target': node.element.id}
        if why == match.AMBIGUOUS:
            for place in (given, buffer): place.lacks(f'{why}: {node.label}')
        elif why: buffer.compare('element', inputs.PRESENT, inputs.ABSENT, **more, **sources)
        else:
            matches[node] = mine
            for name in sorted(node.properties.keys() | mine.properties.keys()): given.compare(name, node.properties.get(name), mine.properties.get(name), **more, **sources)
            buffer.compare('text', _flat(node.element.own), _flat(mine.element.own), **more, **sources)
    if anchor in matches:
        taken = set(matches.values())
        for mine in ours.nodes:
            if mine not in taken and mine.element.whole and _within(mine, matches[anchor]):
                buffer.compare('element', inputs.ABSENT, inputs.PRESENT, element=mine.label, **sources)
    return matches


def _browser(place, box, ours, matches):
    """The box's raw answers of the focus object against what Foresay's tree answers of the same element."""
    if not box.focus: place.lacks("the box's answers of the browser: it keeps them only of a focus"); return
    if box.target not in matches: place.lacks('the element of the focus on both sides'); return
    theirs = box.focus[0]
    mine = (ours.answers or {}).get(matches[box.target].element.id)
    if mine is None: place.lacks("Foresay's tree's answers of the element"); return
    more = {'element': box.target.label, 'target': box.target.element.id, **_sources(box, ours)}

    def both(key, name, value=lambda v: v):
        if key in theirs and key in mine: place.compare(name, value(theirs[key]), value(mine[key]), **more)
        else: place.lacks(f'{name} on one side')

    both('ia2Role', 'IAccessible::role', str)
    for key, prefix in MASKS:
        if key not in theirs or key not in mine: place.lacks(f'{key} on one side'); continue
        a, b = theirs[key], mine[key]
        if a == b: place.compare(prefix, a, b, **more)
        for bit in (1 << n for n in range(32) if (a ^ b) & (1 << n)): place.compare(f'{prefix}{bit}', '1' if a & bit else None, '1' if b & bit else None, **more)
    if 'attributes' in theirs and 'attributes' in mine:
        a = unescaped_attributes(theirs['attributes'])      # the box keeps IAccessible2's one string, `key:value;`
        for name in sorted(a.keys() | mine['attributes'].keys()):
            if ATTRIBUTE + name not in match.UNREAD: place.compare(ATTRIBUTE + name, a.get(name), mine['attributes'].get(name), **more)
    else: place.lacks('attributes on one side')
    both('name', 'name', lambda v: v or '')
    both('value', 'IAccessible::value', _address)
    both('description', 'description', lambda v: v or '')
    both('text', 'text', lambda v: _flat((v or {}).get('text') or ''))
    if 'location' in theirs and 'location' in mine:
        a, b = tuple(theirs['location'][2:]), tuple(mine['location'][2:])
        place.compare('size', a, a if all(abs(x - y) <= SIZE_TOLERANCE for x, y in zip(a, b)) else b, **more)
    else: place.lacks('bounds on one side')


def _focus(place, box, ours, matches):
    """The containers of the focus, and what was said before the unit. What is lined up stays lined up: one lost entry is one difference."""
    if box.earlier is None: place.lacks('what the box said before')
    else:
        matcher = difflib.SequenceMatcher(None, box.earlier, ours.earlier, autojunk=False)
        for operation, i1, i2, j1, j2 in matcher.get_opcodes():
            if operation != 'equal': place.compare('said before', box.earlier[i1:i2], ours.earlier[j1:j2], box.source, ours.source)
        place.compare('said before: how many lines up', True, True, box.source, ours.source)
    if not box.focus: place.lacks("the box's focus: it keeps it only of a focus"); return
    if box.target not in matches: place.lacks('the element of the focus on both sides'); return
    roles = lambda nodes: [node.element.role for node in nodes if node.element.role not in GENERIC]
    place.compare('containers of the focus', roles(box.target.ancestors), roles(matches[box.target].ancestors), **_sources(box, ours))


def _said(words, scorer, box, ours):
    unit = ours.unit
    ours_words, pass_words = (records.joined([unit[field]]) if unit[field] else None for field in ('foresay_text', 'fleet_text_1'))
    said = f"{ours.source} unit {unit['channel']} {unit['i']}"
    if box.words is None:
        for place in (words, scorer): place.lacks('what the box said of the unit')
        return
    words.compare('words', box.words, ours_words or NOTHING, box.source, said)
    scorer.compare('the words the pass was scored against', box.words, pass_words, box.source, said)
    scorer.compare('verdict', 'agree', unit['verdict'], box.source, said)
