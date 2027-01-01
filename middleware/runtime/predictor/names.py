"""The predictor (predictor.py): names and descriptions at a focus."""
import re
from media_notice import NOTICE, in_browsers_name
from .trees import focus_node, index_children, subtree

DRAWN_FROM = 0x2100      # the first code point an icon CSS draws is taken to have (page_script.py `LISTENER` takes the same): symbols, arrows and private-use glyphs lie above it, Latin letters and punctuation below
NO_PART_OF_A_NAME = ('inlineTextBox', 'listMarker')
SKIPPED_IN_A_NAME = ('alert', 'application', 'article', 'banner', 'blockquote', 'complementary', 'dialog', 'document', 'feed', 'figure', 'form', 'grid', 'group', 'header', 'listBox', 'log', 'main', 'menu', 'navigation',
                     'radioGroup', 'sectionHeader', 'status', 'tabPanel', 'toolbar', 'tree')      # Blink leaves what these hold out of a name made from contents (not the name an author gave one)
VALUED = ('textField', 'textFieldWithComboBox', 'searchBox', 'comboBoxSelect', 'comboBoxMenuButton', 'comboBoxGrouping', 'spinButton', 'slider')      # a control inside a name is said by its value
AUTHOR_NAMED = ('attribute', 'relatedElement')      # `aria-label`, `aria-labelledby`: the part says it whatever its role, though what it holds is left out
OWN_NAME = (*AUTHOR_NAMED, 'value')
NAMED_WHILE_FOCUSED = ('abbr', 'canvas', 'caption', 'code', 'contentDeletion', 'contentInsertion', 'definition', 'descriptionList', 'details', 'emphasis', 'figcaption', 'footer', 'genericContainer', 'labelText', 'layoutTable', 'layoutTableRow', 'legend',
                       'list', 'listItem', 'mark', 'none', 'paragraph', 'region', 'ruby', 'section', 'sectionWithoutName', 'strong', 'subscript', 'superscript', 'svgRoot', 'time')      # the roles of Blink's repair of an unnamed focused element (`ax_object.cc` `SupportsNameFromContents`)


def normal(text): return re.sub(r'\s+', ' ', text or '').strip()


def squashed(text): return re.sub(r'\s+', '', text or '')


def named_while_focused(snap, uid, name, stale_before=None):
    """`snap` with the name the browser gave the node `uid` once it had the focus (`named_on_focus`), where this tree has the focus on it (`focusIx`): the focus object NVDA holds is named so. With `stale_before` None
    the trees of the move read the node with no name, and a tree that names it is taken for a focus that has moved. Else they named it otherwise, and `stale_before` is the time of the move: a tree whose read began
    before it takes `name`, so that NVDA is not told that the old name came back, and a later one is what the page made of it (A11-1008). A tree where the node has not the focus is as it was read."""
    n = focus_node(snap)
    if n is None or n['uid'] != uid: return snap
    takes_name = not normal(n.get('name')) if stale_before is None else snap['t'] < stale_before
    return dict(snap, nodes=[dict(m, name=name) if m is n else m for m in snap['nodes']]) if takes_name else snap


def redrawn(snap, node, drawn):
    """`snap` with the characters CSS draws in `node` and what it holds made those the element showed as it took the focus (`drawn`, page_script.py `LISTENER`), in the drawn texts and in the names made from contents. A
    character CSS draws is a text of its own in the tree, with no element behind it (no `backendId`). Where the tree has as many of them as the element showed, each is taken for the one shown in its place. The tree
    stands as it was read where it has not, where one character would become two, or where the page's own words have that character too, in a text or a name: which is which is not told. A name an author gave
    (`aria-label`) is never changed (A11-627: census.gov's cards change their arrow on `:focus`, and the walk was on before a tree showed it)."""
    inside = list(subtree(snap, node))
    texts = [n for n in inside if n['role'] == 'staticText' and n.get('name')]
    held = [n['name'] for n in texts if n.get('backendId') is None and len(n['name']) == 1 and ord(n['name']) >= DRAWN_FROM]
    if not drawn or len(held) != len(drawn) or held == list(drawn): return snap
    shown = dict(zip(held, drawn))
    if any(shown[old] != new for old, new in zip(held, drawn)): return snap      # one character would become two
    own = ''.join(n['name'] for n in texts if n.get('backendId') is not None)
    if any(old in own or any((n.get('name') or '').count(old) > held.count(old) for n in inside) for old in shown): return snap
    table, ixs = str.maketrans(shown), {n['ix'] for n in inside if n.get('nameFrom') == 'contents'}
    return index_children(dict(snap, nodes=[dict(n, name=n['name'].translate(table)) if n['ix'] in ixs and n.get('name') else n for n in snap['nodes']]))


def read_without_the_focus_on(snap, node, event):
    """Whether `snap` may show `node` as it was without the focus: its read began before the move `event` told of, or it has the focus elsewhere. A tree read after the move with the focus on `node` has what the page
    made of it once it had the focus, the page's own handlers of the focus included, which run after the listener asked."""
    held = focus_node(snap)
    moved = (event or {}).get('t')
    began_before = moved is not None and snap['t'] < moved      # a read that began before the move may have had the element before the focus changed it (A11-889)
    return held is None or held['uid'] != node['uid'] or began_before


def drawn_on_focus(snap, node, event):
    """What the element showed drawn as it took the focus, for a tree that may not show it (`read_without_the_focus_on`), else ''."""
    return (event or {}).get('drawn') or '' if read_without_the_focus_on(snap, node, event) else ''


def left_out_of_a_name(child, node):
    """Whether `child` of `node` is no part of a name made from contents: a line box or a marker, a container Blink leaves out, what the page hides, or an image it did not name (the name it has is the browser's prompt)."""
    hidden = child.get('state', {}).get('invisible') or child.get('ariaHidden') != node.get('ariaHidden')
    unnamed = child.get('nameFrom') not in AUTHOR_NAMED or not child.get('name')
    return hidden or child['role'] in NO_PART_OF_A_NAME or (child['role'] in SKIPPED_IN_A_NAME and unnamed) or bool(child.get('unnamedImage'))


def named_from_contents(snap, node):
    """The name Blink makes of what a focused list item holds: its text, with a control said by its value or by the name the page gave it, without what is `left_out_of_a_name`; a part laid out as a block is set apart by
    a space, a part of the line is not. Each rule was read from Chromium's own answer on a made-up page (A11-809)."""
    said = []
    for child in snap['_index'].get(node['ix'], []):
        if left_out_of_a_name(child, node): continue
        if child['role'] in VALUED: text = child.get('value') or ''
        elif child['role'] == 'lineBreak': text = ' '
        elif child['role'] == 'staticText' or child.get('nameFrom') in OWN_NAME: text = child.get('name') or ''
        else: text = named_from_contents(snap, child) or child.get('name') or ''      # a `title` names a part only where it holds no text
        said.append(text if child.get('display', 'inline') == 'inline' else f' {text} ')
    return ''.join(said)


def named_on_focus(snap, node, event, typed=False):
    """The name of the element once it had the focus, where it is not the one `snap` has, else None. The page's `focusin` is asked what the browser says of the element right after the move (resolution.py `what_is`),
    and its `axName` is that name. NVDA reads the name of the object it is told of, which has the focus (A11-622).

    A node the tree named is renamed only where `renamed_on_focus` holds. One it read without a name takes `axName`: Blink names a focusable list item or section from its content only while it has the focus
    (`AXObject::SupportsNameFromContents`: `consider_focus && IsFocused()`), so a tree read before the move has `''` for it. Where the browser was asked and answered with no name, the focus may already have moved on,
    and the name of a list item or section is made of the tree (`named_from_contents`, A11-809).
    Where the test `typed` into the element after the move (`typed_after`), a node the tree named keeps its name: the browser may have been asked after the key, and the move is told as it was before it (A11-791)."""
    name = (event or {}).get('axName')
    if not isinstance(name, str): return None
    if normal(node.get('name')): return in_browsers_name(name, snap, node) if not typed and renamed_on_focus(snap, node, event) else None
    if not normal(name) and named_by_contents_when_focused(node): name = normal(named_from_contents(snap, node))
    return in_browsers_name(name, snap, node) if normal(name) else None


def renamed_on_focus(snap, node, event):
    """Whether the name the browser gave at the focus (`axName`) stands for the one `snap` named `node` with: the tree may show the element without the focus (`read_without_the_focus_on`), the event names that very
    DOM node, and the two names differ by more than white space. A page that counts a number up as it scrolls into view has set it back by the time of a later tree (A11-1008). A name Foresay itself put there stays, since
    `axName` is the browser's own: one that holds the notice of a failed video, which Chromium 160 gives without it (media_notice.py), and the offer to describe an image (`unnamedImage`, axtree.py)."""
    name, backend = event['axName'], event.get('backendNodeId')
    if backend is None or backend != node.get('backendId') or NOTICE in node['name'] or node.get('unnamedImage'): return False
    return normal(name) not in ('', normal(node['name'])) and read_without_the_focus_on(snap, node, event)


def named_when_overridden(snap, node):
    """The name of a node NVDA's own Tab focused where the browser's did not (`tab_override`), else None: no `focusin` asked the browser for it, and a focusable paragraph is one more that Blink names from what it
    holds only while it has the focus."""
    if normal(node.get('name')) or not named_by_contents_when_focused(node): return None
    name = normal(named_from_contents(snap, node))
    return name or None


def named_by_contents_when_focused(node):
    """Whether Blink names `node` from what it holds while it has the focus, of Blink's roles (`AXObject::SupportsNameFromContents`, Chromium 159.0.8154.6 and 160.0.8195.19): a focusable list, list item or
    section, say, but not one that is typed into (`IsEditable`), and not the page's `body` or root. Blink also leaves out one with `aria-activedescendant`, which the tree does not carry."""
    state = node.get('state', {})
    if node['role'] not in NAMED_WHILE_FOCUSED or not state.get('focusable'): return False
    return not (state.get('editable') or node.get('htmlTag') in ('body', 'html'))


def described_on_focus(node, event):
    """The description the element was given as it took the focus, as the fields of its node, where the tree read it with none: a tooltip's script adds `aria-describedby` on focus, so no tree read before the move
    has it (A11-627). The browser is asked for it with the name (resolution.py `what_is`)."""
    said = (event or {}).get('axDescription')
    if node.get('description') or not said: return {}
    return {'description': said, 'descriptionFrom': event.get('axDescriptionFrom')}
