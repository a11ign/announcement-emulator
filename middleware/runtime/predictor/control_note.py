"""The predictor (predictor.py): a control as it was when NVDA read it.

NVDA reads a control's properties live, for the focus announcement within one pump of the focus event and for NVDA+Tab when that is pressed, and empties its cache after each pump (`source/core.py`
`CorePump.Notify`, `invalidateCaches`). A tree takes 130 to 400 ms to read, so it can show the control after the test typed into it. The page notes the element's own properties at both moments (page_script.py
`controlNote`): `control` on the `focusin` and on the `reading`. Which of the note and the tree tells a property is one rule (`as_noted`), for every property the note holds (A11-1110)."""
from node_words import sentence_starts, word_bounds
from .names import squashed
from .trees import index_children, node_of, subtree, with_parts, without_elements


def as_noted(snap, node, report, backend, typed_at):
    """(the tree and the node) with what the page noted of the element `backend` in `report` (the `focusin` or the `reading`), or `snap` and `node` as they are. A tree whose read began after the note is newer and
    stands, unless its read ended after the test typed into the element (`typed_at`). A property the note does not hold is left to the tree, and so is a node that is not of that very DOM element."""
    note = (report or {}).get('control')
    if not note or backend is None or node.get('backendId') != backend: return snap, node
    typed_over = typed_at is not None and snap['t'] + snap.get('ms', 0) > typed_at
    if snap['t'] > report['t'] and not typed_over: return snap, node
    told = with_properties(node, note)
    value = note.get('value')
    if value is not None and not holds(snap, node, value): return with_value(snap, node, told, value, note.get('sel') or (0, 0))
    if told == node: return snap, node
    return indexed_with(snap, node, told), told


def with_properties(node, note):
    """A copy of `node` with the placeholder, read-only, required, invalid and expanded marks of `note`, each only where the note holds it."""
    told = dict(node, state=dict(node.get('state', {})))
    if 'placeholder' in note and node.get('nameFrom') != 'placeholder':      # a field named by its placeholder keeps it
        if note['placeholder']: told['placeholder'] = note['placeholder']
        else: told.pop('placeholder', None)
    if 'readOnly' in note and node.get('restriction') != 'disabled':      # NVDA is told a disabled control is unavailable, and not that it is read only
        if note['readOnly']: told['restriction'] = 'readOnly'
        else: told.pop('restriction', None)
    if 'required' in note:
        if note['required']: told['state']['required'] = True
        else: told['state'].pop('required', None)
    if 'expanded' in note and {'expanded', 'collapsed'} & told['state'].keys():      # only of a node the browser says can be either
        told['state'].pop('expanded', None); told['state'].pop('collapsed', None)
        told['state']['expanded' if note['expanded'] else 'collapsed'] = True
    if 'invalid' in note and note['invalid'] != (node.get('invalidState') not in (None, 'false')): told['invalidState'] = 'true' if note['invalid'] else 'false'
    if 'state' not in node and not told['state']: del told['state']
    return told


def descendants(snap, node):
    """Every node `node` holds, in tree order (`node` may be a copy of the tree's)."""
    if '_index' not in snap: snap = index_children(dict(snap))
    return list(subtree(snap, node))[1:]


def is_rich(node): return bool(node.get('state', {}).get('richlyEditable'))


def typed_texts(snap, node):
    """The texts under the field that are what its value holds. A richly editable one is laid out by the page, and also holds what CSS draws (no DOM node behind it) and what the page hides: neither is typed."""
    texts = [n for n in descendants(snap, node) if n['role'] == 'staticText']
    return [n for n in texts if n.get('backendId') is not None and not n.get('ariaHidden')] if is_rich(node) else texts


def holds(snap, node, value):
    """Whether the tree already has `value` in the field. The text of a richly editable one is compared without white space, which is the page's layout."""
    if not is_rich(node): return (node.get('value') or '') == value
    return squashed(''.join(n.get('name') or '' for n in typed_texts(snap, node))) == squashed(value)


def marks(text):
    starts, ends = word_bounds(text)
    return {'wordStarts': starts, 'wordEnds': ends, 'sentenceStarts': sentence_starts(text), 'sentenceEnds': [], 'lineStartOffsets': [0] if text else []}


def texts_told(snap, node, value):
    """(the texts under the field by their `uid`, each as it says it now, and the `uid`s of those that are gone). Where `value` has a line for each text, each takes its own and the field keeps its shape; else the first
    takes it all."""
    texts = typed_texts(snap, node)
    lines = [line for line in value.split('\n') if line.strip()]
    if texts and len(lines) == len(texts): return dict(zip((n['uid'] for n in texts), lines)), set()
    first = texts[:1] if value else []
    others = texts[len(first):] + [n for n in descendants(snap, node) if n['role'] == 'lineBreak']
    return {n['uid']: value for n in first}, {n['uid'] for n in others}


def with_value(snap, node, told, value, selection):
    """(the tree and the node) with the field's text made `value` in all that holds it: the value, its word and sentence starts, the selection, and the text nodes under the field."""
    told = dict(told, value=value, textSelStart=selection[0], textSelEnd=selection[1], **marks(value))
    said, gone = texts_told(snap, node, value)
    for text in [n for n in descendants(snap, node) if n['uid'] in said]:
        boxes = [n for n in descendants(snap, text) if n['role'] == 'inlineTextBox']      # one for each line it was laid out on: the first takes it all
        said.update((box['uid'], said[text['uid']]) for box in boxes[:1])
        gone.update(box['uid'] for box in boxes[1:])
    nodes = [told if n is node else dict(n, name=said[n['uid']], **marks(said[n['uid']])) if n['uid'] in said else n for n in snap['nodes']]
    snap = dict(snap, nodes=nodes, sel={'anchorIx': -1, 'anchorOffset': 0, 'focusIx': -1, 'focusOffset': 0})
    if gone: snap = without_elements(snap, gone)
    if value and not said and is_rich(told): snap = with_text(snap, node_of(snap, told['uid']), value)      # any other field is a leaf to NVDA: its value is its text
    index_children(snap)
    return snap, node_of(snap, told['uid'])


def with_text(snap, field, value):
    """`snap` with `value` as a text of its own at the end of `field`, which the tree had with none."""
    text = {'ix': 0, 'uid': -1 - field['uid'], 'role': 'staticText', 'name': value, 'nameFrom': 'contents', 'value': '', 'depth': 0, 'indexInParent': 0, 'standardActions': [], 'hasPopup': '',
            'language': field.get('language', ''), 'state': {'editable': True, 'richlyEditable': True}, 'children': [], **marks(value)}
    return with_parts(snap, {field['ix']: [(None, {0: text}, 0)]})


def indexed_with(snap, node, told):
    """A copy of `snap` with `told` in the place of `node`: the tree the predictor keeps is left as it was read."""
    return index_children(dict(snap, nodes=[told if other is node else other for other in snap['nodes']]))
