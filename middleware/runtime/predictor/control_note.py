"""The predictor (predictor.py): a control as it was when NVDA read it.

NVDA reads a control's properties live, for the focus announcement within one pump of the focus event and for NVDA+Tab when that is pressed, and empties its cache after each pump (`source/core.py`
`CorePump.Notify`, `invalidateCaches`). A tree takes 130 to 400 ms to read, so it can show the control after the test typed into it. The page notes the element's own properties at both moments (page_script.py
`controlNote`): `control` on the `focusin`, on `at-focus` (the note at NVDA's moment for the focus announcement, which the announcement takes where it has come: A11-1157) and on the `reading`. A field's text, the states, a range's and a select's value, and the name and description are told this way. Which of the note and the tree tells a property is one rule (`as_noted`), for every property the note holds (A11-1110): a tree stands against the note only where it was begun after it and shows the control while it still
had its turn (`shows_the_turn`, A11-1142)."""
import math
from node_facts import CHECKABLE, RANGE_ROLES
from node_words import sentence_starts, word_bounds
from .names import squashed
from .trees import focus_node, index_children, node_of, subtree, with_parts, without_elements


AT_NVDAS_MOMENT = ('at-focus', 'reading')      # the page's notes taken once its handlers of the focus have run (page_script.py `noteAtFocus`)


def shows_the_turn(snap, node, typed_at, turn_end):
    """Whether `snap` shows `node` while it still had its turn. It does not where its read began once the turn had ended (`turn_end`, keys.py `turn_ended`), where it has the focus on an element that is neither `node`
    nor one `node` holds (a read that ran over the move), or where its read ended after the test typed into the element (`typed_at`). One with no focused node is judged by the times alone."""
    if turn_end is not None and snap['t'] >= turn_end: return False
    if typed_at is not None and snap['t'] + snap.get('ms', 0) > typed_at: return False
    focused = focus_node(snap)
    return focused is None or any(held['uid'] == focused['uid'] for held in (node, *descendants(snap, node)))


def shows_unheard_typing(snap, node, report, typed_at):
    """Whether `snap` may show letters a test typed whose `keydown` is not here yet: no key is known, and the field reads other than `report`, a note of NVDA's moment, says it did."""
    value = report['control'].get('value')
    if typed_at is not None or value is None or report.get('e') not in AT_NVDAS_MOMENT or is_non_atomic(node): return False
    if node['role'] == 'spinButton' and same_value(node.get('value'), value): return False      # the tree writes a number its own way (`007` as `7`)
    return not holds(snap, node, value)


def as_noted(snap, node, report, backend, typed_at, other=None, turn_end=None, earlier=None):
    """(the tree and the node) with what the page noted of the element `backend` in `report` (the `focusin`, `at-focus` or the `reading`), or `snap` and `node` as they are. A tree stands only where its read began after the note
    and it shows the element while it still had its turn (`shows_the_turn`): NVDA reads the element live when it is asked, and the fleet asks before the test goes on. A property the note does not hold is left to
    the tree, and so is a node that is not of that very DOM element.
    No tree stands against a note taken at NVDA's moment (`at-focus`, `reading`) where no key is known (`typed_at`) and it reads other text in the field than was noted: a tree comes on a connection of its own, so one that
    shows typed letters can be here before their `keydown` (A11-1233). The `focusin`'s own note is no such note, as the page's handlers have not all run. Not of a non-atomic field, whose noted `innerText` differs from its
    texts for other reasons.
    `other` is the report of the other moment, and `earlier` that of one before both (the `focusin`'s own, where `at-focus` stands for the focus): the node's name and description are changed only where they are what the
    page held at one of those (`as_worded`), as a tree may have been read at any of them."""
    note = (report or {}).get('control')
    if not note or backend is None or node.get('backendId') != backend: return snap, node
    value = note.get('value')
    if snap['t'] > report['t'] and shows_the_turn(snap, node, typed_at, turn_end) and not shows_unheard_typing(snap, node, report, typed_at): return snap, node
    told = as_worded(with_properties(node, note), note, *((each or {}).get('control') or {} for each in (other, earlier)))
    if value is not None and not holds(snap, node, value): return with_value(snap, node, told, value, note.get('sel') or (0, 0))
    # a tree from before the focus can hold the same value without the selection the focus put back (A11-1113)
    if 'sel' in note and 'textSelStart' in told: told = dict(told, textSelStart=note['sel'][0], textSelEnd=note['sel'][1])
    if told == node: return snap, node
    return indexed_with(snap, node, told), told


def with_properties(node, note):
    """A copy of `node` with the states and values of `note`, each only where the note holds it, and the marks a node has only for some (checked, selected, expanded) only where the browser gave it one."""
    told = dict(node, state=dict(node.get('state', {})))
    if 'placeholder' in note and node.get('nameFrom') != 'placeholder':      # a field named by its placeholder keeps it
        if note['placeholder']: told['placeholder'] = note['placeholder']
        else: told.pop('placeholder', None)
    if note.get('disabled'): told['restriction'] = 'disabled'
    elif 'disabled' in note and told.get('restriction') == 'disabled': del told['restriction']
    if 'readOnly' in note and told.get('restriction') != 'disabled':      # NVDA is told a disabled control is unavailable, and not that it is read only
        if note['readOnly']: told['restriction'] = 'readOnly'
        else: told.pop('restriction', None)
    if 'required' in note:
        if note['required']: told['state']['required'] = True
        else: told['state'].pop('required', None)
    if 'expanded' in note and {'expanded', 'collapsed'} & told['state'].keys():      # only of a node the browser says can be either
        told['state'].pop('expanded', None); told['state'].pop('collapsed', None)
        told['state']['expanded' if note['expanded'] else 'collapsed'] = True
    with_checked(told, note)
    if 'selected' in note and 'selected' in told: told['selected'] = note['selected'] is True
    if 'range' in note and told['role'] in RANGE_ROLES and not same_value(told.get('value'), note['range']): told['value'] = note['range']
    if 'chosen' in note and told['role'] == 'comboBoxSelect' and squashed(told.get('value')) != squashed(note['chosen']): told['value'] = note['chosen']
    if 'invalid' in note and note['invalid'] != (node.get('invalidState') not in (None, 'false')): told['invalidState'] = 'true' if note['invalid'] else 'false'
    if 'state' not in node and not told['state']: del told['state']
    return told


TWO_WAY = ('switch', 'radioButton', 'menuItemRadio')      # roles that are checked or not, and never partly


def with_checked(told, note):
    """`told`'s checked mark as `note` has it: the protocol's `checked`, or for a button its `pressed`, is one mark in the tree (axtree.py `node`), and the action a click would do goes with it."""
    said = note.get('pressed' if told['role'] == 'toggleButton' else 'checked')
    if said is None or 'checked' not in told: return
    told['checked'] = str(said).lower()
    if told['checked'] == 'mixed' and told['role'] in TWO_WAY: told['checked'] = 'false'      # as Blink has it (`AXObject::DetermineCheckedState`)
    if told['role'] in CHECKABLE and 'defaultActionVerb' in told: told['defaultActionVerb'] = 'uncheck' if told['checked'] == 'true' else 'check'


def same_value(held, noted):
    """Whether a range's value in the tree is the noted one: the two write a number each in their own way (`50.0`, `50`)."""
    try: return math.isclose(float(held), float(noted), rel_tol=1e-6)      # the protocol gives a number in single precision (`33.3` as `33.29999923706055`)
    except (TypeError, ValueError): return squashed(held) == squashed(noted)


def other_words(held, noted, other):
    """The words of `noted` that stand for `held`, or None. A page cannot compute an accessible name or description, so the tree's is changed only where it is, white space aside, what the page held at the other
    moment in the same place, and that place holds other words at this one. Where several places held it, they must all say the same now: one that did not change may be the one the browser names it by."""
    now = [noted[source] for source, words in other.items() if source in noted and squashed(held) == squashed(words)]
    if not now or squashed(now[0]) == squashed(held) or any(squashed(each) != squashed(now[0]) for each in now): return None
    return now[0]


def first_words(held, noted, others):
    """The words of `noted` that stand for `held` by the first of `others` that has it (`other_words`), or None."""
    return next((words for words in (other_words(held, noted, other) for other in others) if words is not None), None)


def as_worded(told, note, *others):
    """`told` with the name and the description it had at the note's moment, where it has those of another one (`first_words`)."""
    name = first_words(told.get('name'), note.get('names') or {}, [other.get('names') or {} for other in others]) if told.get('name') else None
    if name is not None: told = dict(told, name=name)
    if told.get('descriptionFrom') != 'relatedElement' or 'description' not in note: return told
    description = first_words(told.get('description'), {'': note['description']}, [{'': other['description']} for other in others if 'description' in other])
    if description is None: return told
    return dict(told, description=description) if description else {k: v for k, v in told.items() if k not in ('description', 'descriptionFrom')}


def descendants(snap, node):
    """Every node `node` holds, in tree order (`node` may be a copy of the tree's)."""
    if '_index' not in snap: snap = index_children(dict(snap))
    return list(subtree(snap, node))[1:]


def is_non_atomic(node):
    """Whether the field's text is in the nodes under it, which NVDA reads, and not in its value alone: a non-atomic field (axtree.py `is_non_atomic_text_field_root`)."""
    return bool(node.get('nonAtomicTextFieldRoot'))


def typed_texts(snap, node):
    """The texts under the field that are what its value holds. A non-atomic one is laid out by the page, and also holds what CSS draws (no DOM node behind it) and what the page hides: neither is typed."""
    texts = [n for n in descendants(snap, node) if n['role'] == 'staticText']
    return [n for n in texts if n.get('backendId') is not None and not n.get('ariaHidden')] if is_non_atomic(node) else texts


def holds(snap, node, value):
    """Whether the tree already has `value` in the field. The text of a non-atomic one is compared without white space, which is the page's layout."""
    if not is_non_atomic(node): return (node.get('value') or '') == value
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
    if value and not said and is_non_atomic(told): snap = with_text(snap, node_of(snap, told['uid']), value)      # any other field is a leaf to NVDA: its value is its text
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
