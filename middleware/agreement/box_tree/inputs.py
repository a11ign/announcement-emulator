"""Where two buffers of one page differ: ours, built from the tree Foresay reads in Chromium, and the box's. No NVDA.

An input is what the browser gave: role, state bits, IAccessible2 attributes, action, link address, description, text and an element that is there or not. A derived value is what `fillVBuf` makes of them
(`DERIVED`): a difference in those alone, with equal inputs, is a fault of our port."""
import collections, dataclasses, difflib, urllib.parse

import standin

DERIVED = ('isBlock', 'isHidden', 'alwaysReportName', 'labelledByContent', 'descriptionIsContent', 'name', 'detailsRoles', 'hasDetails', 'table-layout')
IDENTIFIERS = ('ia2TextUniqueID', 'ia2TextWindowHandle', 'ia2TextStartOffset', 'table-id', 'table-columnheadercells', 'table-rowheadercells')
ADDRESSES = ('IAccessible::value', 'IAccessible2::attribute_src')
TEXT_ATTRS = ('language', 'invalid')      # of a text's attributes, those NVDA's speech reads; the fonts and colours are the platform's
NAME_FROM = 'IAccessible2::attribute_name-from'
ABSENT, PRESENT = 'absent', 'present'


@dataclasses.dataclass(frozen=True)
class Element:
    role: str
    tag: str
    own: str            # the text that is the control's own, not a child control's
    whole: str          # the text under it
    properties: tuple   # ((name, value), ...)
    span: tuple = dataclasses.field(default=(0, 0), compare=False)    # (start, end) in the buffer's text, in code points; () of the document
    id: tuple = dataclasses.field(default=None, compare=False)        # the control's, in its buffer

    @property
    def signature(self): return (self.role, self.tag, ' '.join(self.own.split()))


@dataclasses.dataclass(frozen=True)
class Difference:
    element: Element
    name: str
    ours: str
    box: str

    @property
    def derived(self): return self.name in DERIVED


def _whole(field):
    if isinstance(field, standin.TextField): return field.text
    return ''.join(_whole(kid) for kid in field.kids)


def _address(url):
    """An address without its host: the same page is served to the box and to Foresay under different names."""
    parts = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(('', '', parts.path, parts.query, parts.fragment)) if parts.scheme in ('http', 'https') else url


def _properties(control):
    found = {key: _address(value) if key in ADDRESSES else value for key, value in control.attrs.items() if key not in IDENTIFIERS and value != ''}
    texts = [kid for kid in control.kids if isinstance(kid, standin.TextField)]
    for key in TEXT_ATTRS:
        values = sorted({text.attrs[key] for text in texts if key in text.attrs})
        if values: found[f'text {key}'] = ' '.join(values)
    found['isBlock'], found['isHidden'] = str(int(control.is_block)), str(int(control.is_hidden))
    return found


def elements(buffer):
    """The buffer's controls, in document order."""
    found = []

    def walk(control, start):
        if not _whole(control): return      # NVDA's markup leaves out a control with no text (storage.cpp:275), so neither side is asked for one
        properties = _properties(control)
        own = ''.join(kid.text for kid in control.kids if isinstance(kid, standin.TextField))
        found.append(Element(role=properties.get('IAccessible::role', ''), tag=properties.get('IAccessible2::attribute_tag', ''), own=own, whole=_whole(control),
                             properties=tuple(sorted(properties.items())), span=(start, start + control.length) if control.parent else (), id=control.id))
        for kid in control.kids:
            if isinstance(kid, standin.Control): walk(kid, start)
            start += kid.length

    if buffer.root is not None: walk(buffer.root, 0)
    return found


def _pair(ours, box):
    a, b = dict(ours.properties), dict(box.properties)
    found = [Difference(box, name, a.get(name), b.get(name)) for name in sorted(a.keys() | b.keys()) if a.get(name) != b.get(name)]
    if ' '.join(ours.own.split()) != ' '.join(box.own.split()): found.append(Difference(box, 'text', ours.own, box.own))
    return found


def compare(ours, box):
    """The differences of two buffers. Elements are matched in order by role, tag and own text; of those left over, the ones of one tag in the same stretch are matched in turn, and the rest are absent on one side."""
    a, b = elements(ours), elements(box)
    matcher = difflib.SequenceMatcher(None, [e.signature for e in a], [e.signature for e in b], autojunk=False)
    found = []
    for operation, i1, i2, j1, j2 in matcher.get_opcodes():
        if operation == 'equal':
            for x, y in zip(a[i1:i2], b[j1:j2]): found += _pair(x, y)
            continue
        left = collections.defaultdict(list)
        for x in a[i1:i2]: left[x.tag].append(x)
        for y in b[j1:j2]:
            if left[y.tag]: found += _pair(left[y.tag].pop(0), y)
            else: found.append(Difference(y, 'element', ABSENT, PRESENT))
        found += [Difference(x, 'element', PRESENT, ABSENT) for rest in left.values() for x in rest]
    return found


def about(differences, *words, at=None):
    """The differences of one element. With `at`, the cursor's place in the box's buffer: those of the elements round it, and of what only our buffer has and the words name. Without: those of the elements the
    words name, one whose text or name is a part of them."""
    parts = {' '.join(part.split()) for said in words if said for part in said.split(', ')} - {''}

    def named(element):
        texts = (element.whole, element.own, dict(element.properties).get('name', ''))
        return any(' '.join(text.split()) in parts for text in texts if text.strip())

    def of_it(d):
        if at is None or (d.name == 'element' and d.box == ABSENT): return named(d.element)
        return bool(d.element.span) and d.element.span[0] <= at < d.element.span[1]

    return [d for d in differences if of_it(d)]


def put_back(differences):
    """An edit of the box's buffer that gives its elements our values in `differences`: what Foresay then says shows whether they decide the words. An element only ours has cannot be put in."""
    def edit(buffer):
        for d in differences:
            control = buffer.by_id.get(d.element.id)
            if control is None: continue
            if d.name == 'element':
                if d.box == PRESENT and control.parent: control.parent.kids.remove(control)
            elif d.name == 'text':
                texts = [kid for kid in control.kids if isinstance(kid, standin.TextField)]
                if texts:
                    texts[0].text = d.ours
                    for extra in texts[1:]: extra.text = ''
            elif d.name.startswith('text '):
                for kid in control.kids:
                    if isinstance(kid, standin.TextField): _set_or_drop(kid.attrs, d.name[len('text '):], d.ours)
            elif d.name not in ('isBlock', 'isHidden'): _set_or_drop(control.attrs, d.name, d.ours)

    return edit


def _set_or_drop(attrs, name, value):
    if value is None: attrs.pop(name, None)
    else: attrs[name] = value


def near(differences, at, reach=200):
    """The differences that can change what is said at a place: of the elements whose text is round it or starts within `reach` characters after it."""
    return [d for d in differences if d.element.span and d.element.span[0] < at + reach and d.element.span[1] > at]


def counts(differences):
    """{property: how many elements differ in it}."""
    return dict(sorted(collections.Counter(d.name for d in differences).items()))
