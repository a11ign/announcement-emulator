"""The swap, run two ways (plan A11-1139-0001). Import it after `predictor.nvda.boot_nvda`.

`key_by_key`: each key that spoke, on the buffer and at the cursor the box had, and the words Foresay's NVDA side says: the rule alone, with no guess about time.
`whole_lists`: the fleet worker's structure sweep (q3/sweep.py) over the box's buffer as each list's walk began: our walk as well."""
import dataclasses, time

import driver, sweep
from predictor.speech_state import start_from

from box_tree import record as records
from box_tree.doc import BoxDoc
from box_tree.record import WALK_KEYS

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


def press(doc, record, key, edit=None):
    if not key.phrases: return _silent(doc, key)
    state, offset = _where(key)
    text = markup_of(record, state)
    if text is None: return Pressed(key, skipped='no buffer recorded')
    if key.key in BROWSERS_KEYS and not key.focus_moved: return Pressed(key, skipped='the browser answers this key, and no focus event followed')
    doc.load(text, key.focus, offset, edit)
    # A quick-navigation key that the box answered with an element was read in browse mode, whatever a key before it left here.
    if any(key.key in keys for keys in WALK_KEYS.values()) and key.words.casefold() != key.key[-1]: doc.b.passThrough = False
    start = len(driver.SPY.sequences)
    try:
        if key.focus_moved: doc.focus_event()
        else: doc.quick_press(key.key)
        driver._flush()
    except Exception as error: return Pressed(key, skipped=f'{type(error).__name__}: {error}')
    return Pressed(key, swap=said_since(start))


def _silent(doc, key):
    """A key the box answered with no words (Escape leaving focus mode): pressed for the state it changes, on the document as it stands."""
    if doc.b is None or key.key in BROWSERS_KEYS: return Pressed(key, skipped='silent')
    try:
        doc.quick_press(key.key)
        driver._flush()
    except Exception as error: return Pressed(key, skipped=f'{type(error).__name__}: {error}')
    return Pressed(key, skipped='silent')


def key_by_key(record, doc=None):
    doc = doc or BoxDoc(record.address)
    start_from()
    return [press(doc, record, key) for key in record.keys]


def said_with(record, step, edit=None):
    """What a key says after the key that spoke before it, both on their buffers with `edit` made: the containers NVDA announces are those the cursor newly entered."""
    doc = BoxDoc(record.address)
    start_from()
    spoken = [k for k in record.keys if k.phrases and k.index < step.index]
    for before in spoken[-1:]: press(doc, record, before, edit)
    return press(doc, record, step, edit).swap


def walk_starts(record):
    """{list: the buffer state as its walk's first key found it}."""
    found = {}
    for channel, keys in WALK_KEYS.items():
        first = next((k for k in record.keys if k.key in keys and markup_of(record, k.before)), None)
        if first is not None: found[channel] = first.before
    return found


def lists_of_buffer(buffer, address=None, plan=None):
    """({list: the phrases Foresay's walk lists}, [errors]) of one buffer read from its top: of our own tree's buffer, whether a unit is lost to what it holds or to what was done with it."""
    keys = [records.Key(index=0, key=names[0], phrases=['x'], before={'buffer': 1, 'offset': 0}, now=None) for names in WALK_KEYS.values()]
    return whole_lists(records.Record(keys=keys, buffers={1: buffer.text(0, buffer.root.length, True)}, costs={}, address=address, captured_at=''), plan=plan)


def whole_lists(record, plan=None, seconds=900):
    """({list: the phrases Foresay's walk lists}, [errors]). Lists whose walks began on one buffer share one sweep of it."""
    by_start = {}
    for channel, state in walk_starts(record).items(): by_start.setdefault((state['buffer'], state.get('offset')), []).append(channel)
    lists, errors = {}, []
    for (number, offset), walks in by_start.items():
        doc = BoxDoc(record.address)
        start_from()
        doc.load(record.buffers[number], None, offset)
        walker = sweep.Walker(doc, driver)
        found, _ = sweep.structure_sweep(walker, time.time() + seconds, leaf_walks=True, plan=plan)
        errors += [error for error in walker.errors if error not in errors]
        lists.update({channel: found[channel] for channel in walks})
    return lists, errors
