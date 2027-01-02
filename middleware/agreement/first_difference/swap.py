"""Putting Foresay's value back into what the box had, and what is then said (`box_tree`'s test). Import it after `predictor.nvda.boot_nvda`."""
import dataclasses

import driver, standin, sweep
from box_tree import inputs, markup, run
from box_tree import record as records

from first_difference import places

STATES = {'IAccessible::state_': 'msaaStates', 'IAccessible2::state_': 'ia2States'}
MOST = 20      # values put back of one miss, the innermost first
WALKED = 12      # presses of a walk followed to see whether an element is still found


def _focus_with(chain, finding):
    """The focus chain with our value in the object the finding is of: its states answer from here and not from the buffer."""
    def changed(obj):
        if not finding.target or 'uniqueID' not in obj or markup.own_id(obj['uniqueID']) != finding.target[1]: return obj
        for prefix, key in STATES.items():
            if finding.name.startswith(prefix) and key in obj:
                bit = int(finding.name[len(prefix):])
                return {**obj, key: obj[key] | bit if finding.ours else obj[key] & ~bit}
        return obj
    return chain and [changed(obj) for obj in chain]


def _put_back(finding):
    """`box_tree`'s edit of the buffer. An element with no child whose text is none of ours is taken out: NVDA's walks pass over a node of no length (nvdaHelper/vbufBase/storage.cpp:1021)."""
    element = inputs.Element(role='', tag='', own='', whole='', properties=(), id=finding.target)
    text = inputs.put_back([inputs.Difference(element, finding.name, finding.ours, finding.box)])
    gone = inputs.put_back([inputs.Difference(element, 'element', inputs.ABSENT, inputs.PRESENT)])

    def edit(buffer):
        control = buffer.by_id.get(finding.target)
        empty = finding.name == 'text' and not finding.ours and control is not None and not any(isinstance(kid, standin.Control) for kid in control.kids)
        (gone if empty else text)(buffer)

    return edit


def said_with(record, key, finding=None):
    if finding is None: return run.said_with(record, key)
    edit = _put_back(finding)
    return run.said_with(record, dataclasses.replace(key, focus=_focus_with(key.focus, finding)), edit)


def can_put_back(finding, key):
    """Whether the edit reaches what the words are read from. A size is in no buffer; of an object the focus answers for, its states alone are changed there too (`box_tree/nodes.py` `BoxPN`)."""
    if finding.name == 'size': return False
    of_focus = any('uniqueID' in obj and finding.target and markup.own_id(obj['uniqueID']) == finding.target[1] for obj in key.focus or [])
    return not of_focus or finding.name.startswith(tuple(STATES)) or finding.name in ('text', 'element')


def words_become_ours(plain, put, our_words):
    """Whether putting our value back made the words Foresay's; None where that cannot be told: the key was not run, or Foresay said nothing, which one key's words cannot show."""
    if put is None or our_words is None: return None
    if put == plain: return False
    return records.joined([put]) == records.joined([our_words])


def walked(record, key, presses, finding=None):
    """What Foresay's NVDA side says to `presses` presses of `key`'s key from where the box stood, on the box's buffer, our value put back where one is given."""
    from box_tree.doc import BoxDoc
    from predictor.speech_state import start_from
    state = key.before or {}
    doc = BoxDoc(record.address)
    start_from()
    doc.load(record.buffers[state['buffer']], None, state.get('offset'), _put_back(finding) if finding else None)
    doc.b.passThrough = False
    said = []
    for _ in range(presses):
        start = len(driver.SPY.sequences)
        doc.quick_press(key.key)
        driver._flush()
        said.append(run.said_since(start))
    return said


def gone_from_the_walk(plain, put):
    """Whether the walk with our value says what it said before without its first element: that element is no longer found. A walk passes on to the next one, which can be said in the same words, so one key's words can
    stay what they were and the difference shows only further on."""
    def alike(a, b): return len(a) == len(b) and all(x == y or sweep.same_element(x, y) for x, y in zip(a, b))
    return alike(put[:-1], plain[1:]) and not alike(put, plain)


def run_of(record, key):
    """How many presses of `key`'s key the box made in a row from `key` on."""
    later = [k for k in record.keys if k.index >= key.index]
    return next((n for n, k in enumerate(later) if k.key != key.key), len(later))


def prove(record, key, found, box_words, our_words, channel=None):
    """Marks each input finding with whether our value makes the words. Returns why no swap could be made, or None."""
    plain = said_with(record, key)
    if plain is None or not sweep.same_element(plain, box_words): return "the box's tree does not make the box's words here, so no value was put back"
    findings = [f for place in found if place.name in places.INPUTS for f in place.findings if f.target is not None and not (f.name == 'element' and f.box == inputs.ABSENT)]
    plain_walk = None
    presses = min(run_of(record, key), WALKED)
    for finding in [f for f in findings if can_put_back(f, key)][:MOST]:
        finding.says = said_with(record, key, finding)
        finding.changes = words_become_ours(plain, finding.says, our_words)
        if finding.changes or channel not in records.WALK_KEYS or our_words is not None or (key.before or {}).get('buffer') not in record.buffers: continue
        plain_walk = walked(record, key, presses) if plain_walk is None else plain_walk
        put = walked(record, key, presses, finding)
        finding.changes = gone_from_the_walk(plain_walk, put)
        if finding.changes:
            finding.says = f"the {key.key} walk no longer finds the element: over {presses} presses it says what it said before, from the second on"
    return None
