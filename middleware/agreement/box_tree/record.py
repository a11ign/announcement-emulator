"""A fetched capture of a box whose add-on ran with `treeRecording`: its keys, what was said to each, the buffers NVDA had and what the browser answered of the focus (nvda-speech-stream docs/protocol.md, "The tree
NVDA had"). No NVDA."""
import base64, collections, dataclasses, zlib

import sweep

FOCUS_EVENTS = ('gainFocus', 'focusEntered')
WALK_KEYS = {'headings': ('h', 'shift+h'), 'landmarks': ('d', 'shift+d'), 'formFields': ('f', 'shift+f'), 'graphics': ('g', 'shift+g'), 'links': ('k', 'shift+k'), 'lists': ('l', 'shift+l'), 'frames': ('m', 'shift+m')}


class NotRecorded(ValueError):
    """The capture holds no tree: it was not made by our reader, or by an add-on with `treeRecording` off."""


def joined(phrases):
    """Words as both sides are compared: each sequence as q3/sweep.py `phrase_of` logs it, without a separator at its end, a sequence that says nothing left out. A part that says nothing INSIDE a sequence
    stays: the measure tells "ici, , link" from "ici, link"."""
    return ', '.join(said for said in (sweep.phrase_of([[phrase]]).rstrip(' ,') for phrase in phrases) if said)


@dataclasses.dataclass
class Key:
    """One step of the reader. A silent one is kept: it may have moved the cursor or left a mode."""
    index: int                  # its place among the record's steps
    key: str                    # as NVDA names it, lower case
    phrases: list               # what was said, one a speech event
    before: dict                # the buffer as the key's script found it: {buffer, offset, ...}, or None
    now: dict                   # the buffer as the last speech found it, or None
    focus: list = None          # the focus object and its ancestors, or None
    focus_moved: bool = False   # the words are of a focus event, not of the key's script

    @property
    def words(self): return joined(self.phrases)


@dataclasses.dataclass
class Record:
    keys: list
    buffers: dict               # number -> markup
    costs: dict                 # what the recording cost: see `costs_of`
    address: str                # the page's address
    captured_at: str


def mark(capture, event):
    return next((m for m in reversed(capture.get('diagnostics') or []) if m.get('event') == event), None)


def utterances_of(record):
    """Each step's utterances, a late one (said after its step had closed) with its step."""
    late = collections.defaultdict(list)
    for utterance in record.get('late') or []: late[utterance.get('afterStep', -1)].append(utterance)
    return [[*(step.get('utterances') or []), *late.get(i, [])] for i, step in enumerate(record.get('steps') or [])]


def _source(utterance): return utterance.get('from') or {}


def _of_focus(utterance):
    cause = utterance.get('cause') or {}
    return cause.get('kind') == 'event' and cause.get('name') in FOCUS_EVENTS


def key_of(index, step, utterances):
    trees = [t for t in (_source(u).get('tree') for u in utterances) if t]
    chains = [(_of_focus(u), _source(u)['focus']['objects']) for u in utterances if (_source(u).get('focus') or {}).get('objects')]
    moved = any(focused for focused, _ in chains)
    # What an event other than the focus says (a live region, a page load) is no answer to the key, and no key pressed here makes it.
    said = [u for u in utterances if u.get('inScript') or (moved and _of_focus(u))]
    return Key(index=index, key=step['key'].lower(), phrases=[u.get('phrase', '') for u in said],
               before=next((t['before'] for t in trees if t.get('before')), None),
               now=next((t['now'] for t in reversed(trees) if t.get('now')), None),
               focus=chains[-1][1] if chains else None, focus_moved=moved)


def unpack(packed): return zlib.decompress(base64.b64decode(packed)).decode('utf-8', 'surrogatepass')


def costs_of(utterances_by_step):
    """Milliseconds of NVDA's main thread and bytes, over every speech event of the capture."""
    buffers, states, focus, cut = [], [], [], collections.Counter()
    for utterance in (u for step in utterances_by_step for u in step):
        tree = _source(utterance).get('tree') or {}
        buffers += tree.get('buffers') or []
        states += [s['ms'] for s in (tree.get('before'), tree.get('now')) if s and 'ms' in s]
        cut.update(tree.get('cut') or {})
        chain = _source(utterance).get('focus')
        if chain: focus.append(chain.get('ms', 0))
    return {'buffers': len(buffers), 'bytes': sum(b['bytes'] for b in buffers), 'packed': sum(len(b['packed']) for b in buffers),
            'readMs': round(sum(b['readMs'] for b in buffers), 1), 'packMs': round(sum(b['packMs'] for b in buffers), 1),
            'stateMs': round(sum(states), 1), 'focusChains': len(focus), 'focusMs': round(sum(focus), 1), 'cut': dict(cut)}


def read(body):
    """The `Record` of one fetched capture file's content."""
    capture = (body or {}).get('capture') or {}
    own = mark(capture, 'ownNvdaRecord')
    if own is None: raise NotRecorded('the capture has no ownNvdaRecord: it was not read by our reader')
    by_step = utterances_of(own)
    buffers = {}
    # A buffer is sent once, so one sent before the first step, or with an utterance of no step, is read from there.
    for utterance in [*(u for step in by_step for u in step), *(own.get('late') or [])]:
        for buffer in (_source(utterance).get('tree') or {}).get('buffers') or []: buffers[buffer['number']] = unpack(buffer['packed'])
    if not buffers: raise NotRecorded('the capture holds no buffer: the add-on ran with `treeRecording` off')
    keys = [key for key in (key_of(i, step, said) for i, (step, said) in enumerate(zip(own['steps'], by_step)))]
    return Record(keys=keys, buffers=buffers, costs=costs_of(by_step), address=capture.get('url'), captured_at=capture.get('capturedAt'))


def _events_utterance(event):
    return {'phrase': ', '.join(string.strip() for string in event.get('strings') or []), 'cause': event.get('trigger'), 'from': event.get('source'), 'inScript': event.get('inScript')}


def from_events(events, address=None):
    """The `Record` of the add-on's own stream, as a client of it kept it (nvda-speech-stream test/tree-record.mjs): a step is a key's gesture and the speech until the next."""
    steps, gestures = [], [e for e in events if e.get('type') == 'gesture' and not e.get('isModifier')]
    for at, gesture in enumerate(gestures):
        until = gestures[at + 1]['seq'] if at + 1 < len(gestures) else float('inf')
        said = [_events_utterance(e) for e in events if e.get('type') == 'speech' and gesture['seq'] < e['seq'] < until]
        steps.append({'key': gesture['key'], 'utterances': said})
    return read({'capture': {'url': address, 'diagnostics': [{'event': 'ownNvdaRecord', 'steps': steps}]}})
