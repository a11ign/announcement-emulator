"""The swap, run two ways (plan A11-1139-0001). Import it after `predictor.nvda.boot_nvda`.

`key_by_key`: each key that spoke, on the buffer and at the cursor the box had, and the words Foresay's NVDA side says: the rule alone, with no guess about time.
`whole_lists`: the fleet worker's structure sweep (q3/sweep.py) over the box's buffer as each list's walk began: our walk as well."""
import dataclasses, time

import driver, sweep
from predictor.speech_state import start_from

from box_tree import record as records
from box_tree.doc import BoxDoc

WALK_KEYS = {'headings': ('h', 'shift+h'), 'landmarks': ('d', 'shift+d'), 'formFields': ('f', 'shift+f'), 'graphics': ('g', 'shift+g'), 'links': ('k', 'shift+k'), 'lists': ('l', 'shift+l'), 'frames': ('m', 'shift+m')}
BROWSERS_KEYS = ('tab', 'shift+tab', 'enter', 'space')      # what they do is the browser's: without a focus event in the record there is nothing to deliver


@dataclasses.dataclass
class Pressed:
    key: object                 # the box's `record.Key`
    swap: str = None            # what Foresay said on the box's tree, or None where the key was not run
    skipped: str = None         # why it was not


def said_since(start):
    return records.joined(sweep.phrase_of([sequence]) for sequence in driver.SPY.sequences[start:])


def markup_of(record, state):
    number = (state or {}).get('buffer')
    return None if number is None else record.buffers.get(number)


def _where(key):
    """(the state whose buffer the key is run on, the cursor's offset in it or None)."""
    before, now = key.before or {}, key.now or {}
    if not key.focus_moved:
        state = before if before.get('buffer') is not None else now
        return state, state.get('offset')
    # A focus event's words are of the buffer that had the focus; the cursor is where it was before NVDA moved it, where that is in the same buffer.
    return now, before.get('offset') if before.get('buffer') == now.get('buffer') else None


def press(doc, record, key):
    state, offset = _where(key)
    text = markup_of(record, state)
    if text is None: return Pressed(key, skipped='no buffer recorded')
    if key.key in BROWSERS_KEYS and not key.focus_moved: return Pressed(key, skipped='the browser answers this key, and no focus event followed')
    doc.load(text, key.focus, offset)
    start = len(driver.SPY.sequences)
    try:
        if key.focus_moved: doc.focus_event()
        else: doc.quick_press(key.key)
        driver._flush()
    except Exception as error: return Pressed(key, skipped=f'{type(error).__name__}: {error}')
    return Pressed(key, swap=said_since(start))


def key_by_key(record, doc=None):
    doc = doc or BoxDoc(record.address)
    start_from()
    return [press(doc, record, key) for key in record.keys]


def walk_starts(record):
    """{list: the buffer state as its walk's first key found it}."""
    found = {}
    for channel, keys in WALK_KEYS.items():
        first = next((k for k in record.keys if k.key in keys and markup_of(record, k.before)), None)
        if first is not None: found[channel] = first.before
    return found


def whole_lists(record, plan=None, seconds=900):
    """({list: the phrases Foresay's walk lists}, [errors]). Lists whose walks began on one buffer share one sweep of it."""
    by_buffer = {}
    for channel, state in walk_starts(record).items(): by_buffer.setdefault(state['buffer'], []).append((channel, state))
    lists, errors = {}, []
    for number, walks in by_buffer.items():
        doc = BoxDoc(record.address)
        start_from()
        doc.load(record.buffers[number], None, walks[0][1].get('offset'))
        walker = sweep.Walker(doc, driver)
        found, _ = sweep.structure_sweep(walker, time.time() + seconds, leaf_walks=True, plan=plan)
        errors += [error for error in walker.errors if error not in errors]
        lists.update({channel: found[channel] for channel, _ in walks})
    return lists, errors
