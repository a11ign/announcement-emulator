"""The platform nodes (emu/standin.py `PN`) of the box's buffer, which answer what the box recorded in place of what `PN` works out of a tree of Chromium's. A node is a control field of the buffer; the focus object and
its ancestors answer also what the browser said of them (`focus`). No NVDA."""
import re

import standin
from standin import CONST, EMBED

from box_tree import markup

ATTRIBUTE, STATE, IA2_STATE, ACTION = 'IAccessible2::attribute_', 'IAccessible::state_', 'IAccessible2::state_', 'IAccessibleAction_'
# The role strings Foresay's Python asks of a node (tables, the census of a walk, a caret's field), by the role number NVDA kept.
ROLE_NAMES = {CONST[name]: role for name, role in (
    ('ROLE_SYSTEM_LINK', 'link'), ('ROLE_SYSTEM_PUSHBUTTON', 'button'), ('ROLE_SYSTEM_GRAPHIC', 'image'), ('ROLE_SYSTEM_LIST', 'list'), ('ROLE_SYSTEM_LISTITEM', 'listItem'),
    ('ROLE_SYSTEM_TABLE', 'table'), ('ROLE_SYSTEM_CELL', 'cell'), ('ROLE_SYSTEM_COLUMNHEADER', 'columnHeader'), ('ROLE_SYSTEM_ROWHEADER', 'rowHeader'), ('ROLE_SYSTEM_TEXT', 'textField'),
    ('ROLE_SYSTEM_CHECKBUTTON', 'checkBox'), ('ROLE_SYSTEM_RADIOBUTTON', 'radioButton'), ('ROLE_SYSTEM_COMBOBOX', 'comboBoxSelect'), ('IA2_ROLE_HEADING', 'heading'), ('IA2_ROLE_INTERNAL_FRAME', 'iframe'))}
LANDMARKS = ('banner', 'complementary', 'contentinfo', 'main', 'navigation', 'search', 'form', 'region')
STATE_NAMES = (('focused', 'msaa', 'STATE_SYSTEM_FOCUSED'), ('focusable', 'msaa', 'STATE_SYSTEM_FOCUSABLE'), ('invisible', 'msaa', 'STATE_SYSTEM_INVISIBLE'), ('offscreen', 'msaa', 'STATE_SYSTEM_OFFSCREEN'),
               ('editable', 'ia2', 'IA2_STATE_EDITABLE'), ('multiline', 'ia2', 'IA2_STATE_MULTI_LINE'))
FORWARD_RELATIONS = {'labelledBy': 'labelledByIx', 'describedBy': 'describedByIx', 'details': 'detailsIx', 'errorMessage': 'errorMessageIx', 'controllerFor': 'controlsIx'}      # emu/objlayer.py `World.FORWARD`


def bits(attrs, prefix): return sum(int(key[len(prefix):]) for key in attrs if key.startswith(prefix))


def unescaped_attributes(text):
    """IAccessible2's attributes string, `key:value;` with `\\` before what would end either."""
    pairs = re.findall(r'((?:\\.|[^\\:;])+):((?:\\.|[^\\;])*);', text or '')
    return {re.sub(r'\\(.)', r'\1', key): re.sub(r'\\(.)', r'\1', value) for key, value in pairs}


def field_text(field):
    if isinstance(field, standin.TextField): return field.text
    return ''.join(field_text(kid) for kid in field.kids)


class BoxPN(standin.PN):
    def __init__(self, ix, field, parent, focus=None):
        """`field`: the node's control field, or None for one the buffer leaves out (a control with no text, storage.cpp:275). `focus`: what the browser answered of it, or None."""
        self.field, self.focus = field, focus or {}
        self.attrs = field.attrs if field is not None else {}
        raw = {'ix': ix, 'uid': ix}
        raw['role'] = self._role_name(parent)
        raw['state'] = {name: True for name, kind, const in STATE_NAMES if (self.msaa_state() if kind == 'msaa' else self.ia2_state()) & CONST[const]}
        raw['htmlTag'] = self.ia2_attrs().get('tag')
        verbs = [key[len(ACTION):] for key, index in self.attrs.items() if key.startswith(ACTION) and index == '0']
        if verbs: raw['defaultActionVerb'] = verbs[0]
        if field is not None:
            language = next((kid.attrs['language'] for kid in field.kids if isinstance(kid, standin.TextField) and 'language' in kid.attrs), None)
            if language: raw['language'] = language
        if 'location' in self.focus: raw['location'] = dict(zip(('left', 'top', 'width', 'height'), self.focus['location']))
        for relation in self.focus.get('relations') or []:
            key = FORWARD_RELATIONS.get(relation['type'])
            if key: raw[key] = [markup.own_id(t['uniqueID']) for t in relation['targets'] if 'uniqueID' in t]
        self._caret(raw)
        super().__init__(raw, parent)

    def _caret(self, raw):
        text = self.focus.get('text') or {}
        if 'caret' not in text: return
        whole = text.get('text', '')
        selections = text.get('selections') or [[text['caret'], text['caret']]]
        raw['textSelStart'], raw['textSelEnd'] = (markup.code_point_offset(whole, at) for at in selections[0])

    def _role_name(self, parent):
        if parent is None: return 'rootWebArea'
        number = self.ia2_role()
        if number == CONST['ROLE_SYSTEM_DOCUMENT'] and self.ia2_attrs().get('tag') == '#document': return 'rootWebArea'
        landmark = self.ia2_attrs().get('xml-roles')
        return ROLE_NAMES.get(number) or (landmark if landmark in LANDMARKS else 'genericContainer')

    # -- what the box recorded, in place of what `PN` works out
    def ia2_role(self):
        return self.focus['ia2Role'] if 'ia2Role' in self.focus else int(self.attrs.get('IAccessible::role', CONST['ROLE_SYSTEM_CLIENT']))

    def msaa_role(self):
        role = self.focus.get('msaaRole', self.ia2_role())
        return role if isinstance(role, int) and role < CONST['IA2_ROLE_UNKNOWN'] else CONST['ROLE_SYSTEM_CLIENT']

    def msaa_state(self): return self.focus['msaaStates'] if 'msaaStates' in self.focus else bits(self.attrs, STATE)

    def ia2_state(self): return self.focus['ia2States'] if 'ia2States' in self.focus else bits(self.attrs, IA2_STATE)

    def ia2_attrs(self):
        if 'attributes' in self.focus: return unescaped_attributes(self.focus['attributes'])
        return {key[len(ATTRIBUTE):]: value for key, value in self.attrs.items() if key.startswith(ATTRIBUTE)}

    def name(self):
        """The buffer keeps a name only where it is not the content; where it is the content, it is the text."""
        if 'name' in self.focus: return self.focus['name']
        if 'name' in self.attrs: return self.attrs['name']
        if self.field is not None and 'name-from' in self.ia2_attrs(): return field_text(self.field)
        return None

    def value(self): return self.focus.get('value') or self.attrs.get('IAccessible::value', '')

    def description(self): return self.focus.get('description') or self.attrs.get('description')

    def keyboard_shortcut(self): return self.focus.get('shortcut') or self.attrs.get('keyboardShortcut') or None

    def group_position(self):
        attrs = self.ia2_attrs()
        return tuple(int(attrs.get(key, 0)) for key in ('level', 'setsize', 'posinset'))

    def size_and_position_in_set(self): return self.group_position()[1:]

    @property
    def pkids(self): return self.kids

    @property
    def given(self): return self.kids

    @property
    def is_leaf(self): return not self.kids

    @property
    def is_text(self): return False

    def text_content(self): return field_text(self.field) if self.field is not None else ''

    def hypertext(self):
        text = self.focus.get('text')
        if text is not None: return text.get('text', '')
        if self.field is None: return ''
        return ''.join(kid.text if isinstance(kid, standin.TextField) else EMBED for kid in self.field.kids)

    def text_attrs(self): return {}


def build(buffer, chain=None, address=None):
    """The root node of `buffer`, its nodes answering also what `chain` (the focus object and its ancestors) says of them. `address` is the page's, where the chain holds no document's value."""
    said = {markup.own_id(obj['uniqueID']): obj for obj in chain or [] if 'uniqueID' in obj}
    nodes = {}

    def add(field, parent):
        ix = field.id[1]
        node = nodes[ix] = BoxPN(ix, field, parent, said.get(ix))
        if parent is not None: parent.kids.append(node)
        for kid in field.kids:
            if not isinstance(kid, standin.TextField): add(kid, node)
        return node

    root = add(buffer.root, None)
    # An object of the chain that the buffer leaves out, under the nearest of its ancestors that the tree holds; the chain is the focus first.
    for obj in reversed(chain or []):
        ix = markup.own_id(obj['uniqueID']) if 'uniqueID' in obj else None
        if ix is None or ix in nodes: continue
        later = chain[chain.index(obj) + 1:]
        parent = next((nodes[markup.own_id(o['uniqueID'])] for o in later if 'uniqueID' in o and markup.own_id(o['uniqueID']) in nodes), root)
        nodes[ix] = BoxPN(ix, None, parent, obj)
        parent.kids.append(nodes[ix])
    if not root.value() and address: root.focus = dict(root.focus, value=address)
    return root
