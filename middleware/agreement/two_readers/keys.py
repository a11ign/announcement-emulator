"""Each side's keys on the saved page in plain Chromium, with no screen reader (A11-1178): where the focus is after every key, and the first key after which the sides part.

A side's keys are its reader's: guidepup sends a bare Control before every action (NVDAClient.js, `#stopReading`), its NVDA commands included; our reader sends one before an Enter that activates (screenreader-worker's
own-nvda/session.ts, `act`). NVDA's commands are otherwise not sent: they do not reach the page. press_keys.mjs does the pressing. This gives evidence and never a verdict; reasons.py alone turns it into a reason."""
import functools, json, os, shutil, subprocess, tempfile, threading

import frozen_pages
import measure

from two_readers import moments, pace, page_code
from two_readers.design import GUIDEPUP

HERE = os.path.dirname(os.path.abspath(__file__))
FOLLOWS_KEYS = ('stops', *moments.ANSWERS_OF_A_KEY)
MOST_MS = 60_000      # the wait for the page's age and the keys' spacing, together
TYPED_TEXT = '123456'      # screenreader-worker's TYPED_PROBE_TEXT: the record names no character
TO_THE_PAGE = {'tab': 'Tab', 'shift+tab': 'Shift+Tab', 'enter': 'Enter', 'escape': 'Escape', 'space': 'Space'}
IN_FOCUS_MODE = {'uparrow': 'ArrowUp', 'downarrow': 'ArrowDown', 'leftarrow': 'ArrowLeft', 'rightarrow': 'ArrowRight', 'home': 'Home', 'end': 'End', 'control+home': 'Control+Home',
                 'control+end': 'Control+End', 'control+a': 'Control+a', 'delete': 'Delete', 'backspace': 'Backspace'}      # in browse mode NVDA keeps these
NO_SAVED_PAGE = 'no saved page: no home has a snapshot for this port and path'
NO_KEYS = 'no capture holds the times of the keys of this part'
NOT_RUN = 'the keys could not be pressed in Chromium'
TIMEOUT_S = 600


def page_key(step, typed):
    """What of one key of our record reaches the page, or None for a key NVDA keeps. `typed` counts the characters before it."""
    key = step['key'].lower()
    if key == 'typed': return TYPED_TEXT[typed % len(TYPED_TEXT)]
    return TO_THE_PAGE.get(key) or (IN_FOCUS_MODE.get(key) if step.get('mode') == 'focus' else None)


def recorded(capture, channel):
    """[{at, key, activation}] of our record's keys in the channel's part, `at` on the capture's clock; [] where it has none."""
    start, end = moments.part_of_answer(capture, channel)
    record, offset = measure.last_mark(capture, 'ownNvdaRecord'), moments.epoch_offset(capture)
    if record is None or offset is None or start is None or end is None: return []
    out, typed = [], 0
    for step in record.get('steps') or []:
        if 'sentAtEpochMs' not in step or not start <= step['sentAtEpochMs'] - offset <= end: continue
        out.append({'at': step['sentAtEpochMs'] - offset, 'key': page_key(step, typed), 'activation': step.get('kind') == 'activation'})
        typed += step['key'] == 'typed'
    return out


def keys_of(capture, channel, reader, by_side):
    """([{at, key, activation}] of one capture's part, the capture they were read from, the capture-clock time its part started); no keys where nothing kept says when they went."""
    if channel == 'stops':      # the Tab walk, whose presses every reader's capture times
        presses = moments.tab_presses(capture.capture)
        return [{'at': t, 'key': 'Tab', 'activation': False} for t in presses], capture, presses[0] if presses else None
    # guidepup keeps no record of its keys: they are the actions of ours, started where its own part started
    others = [capture] if reader != GUIDEPUP else [c for captures in by_side.values() for c in sorted(captures, key=lambda c: c.name)]
    source = next((c for c in others if recorded(c.capture, channel)), None)
    return recorded(source.capture, channel) if source else [], source, moments.part_of_answer(capture.capture, channel)[0]


def side_keys(channel, side, by_side, sides):
    """{capture, key capture, start age s, actions: [{atMs, control, key, age s}]} of one side, from its first capture by name that has them, or None. The presses start where the part did and keep
    the keys' spacing; `age s` is the page's age at the key in that capture, None where the keys were read from another."""
    reader = sides.reader_of(side)
    for capture in sorted(by_side[side], key=lambda c: c.name):
        keys, source, start = keys_of(capture, channel, reader, by_side)
        age = None if start is None else moments.age_of(capture.capture, start)
        if not keys or age is None: continue
        actions = [{'atMs': round(k['at'] - keys[0]['at']), 'control': reader == GUIDEPUP or k['activation'], 'key': k['key'],
                    'age s': moments.age_of(capture.capture, k['at']) if source is capture else None} for k in keys]
        return {'capture': capture.name, 'key capture': source.name, 'start age s': age, 'actions': actions}
    return None


def run_of(name, side):
    """What press_keys.mjs is asked for one side. The wait for the page's age is cut where the keys' own spacing needs the time; keys that take longer than the bound by themselves are all pressed, closer together."""
    span = side['actions'][-1]['atMs']
    shrink = min(1, MOST_MS / span) if span else 1
    actions = [{'atMs': round(a['atMs'] * shrink), 'control': a['control'], 'key': a['key']} for a in side['actions']]
    return {'name': name, 'startMs': max(0, min(round(side['start age s'] * 1000), MOST_MS - actions[-1]['atMs'])), 'actions': actions}


def pressed_alike(a, b): return [(x['control'], x['key']) for x in a['actions']] == [(x['control'], x['key']) for x in b['actions']]


def runs_of(found):
    """The runs to ask for. Where the two sides' keys differ, a third presses the first side's Controls at the second's times: what parts for the time alone is not the keys' doing."""
    (first, a), (second, b) = found.items()
    runs = [run_of(first, a), run_of(second, b)]
    if not pressed_alike(a, b):
        runs.append({**runs[1], 'name': None, 'actions': [{**action, 'control': a['actions'][i]['control'] if i < len(a['actions']) else action['control']} for i, action in enumerate(runs[1]['actions'])]})
    return runs


class SilentHandler(frozen_pages.SnapshotHandler):
    def log_message(self, format, *args): pass      # every request with its address, which is the page's


def press(directory, runs):
    """What press_keys.mjs answers for the saved page under `directory`, served on a loopback port of its own, the browser held by copy_limit.sh. Raises RuntimeError where it could not be run."""
    index, repairs = frozen_pages.loaded_snapshot(directory)
    server = frozen_pages.SnapshotServer(('127.0.0.1', 0), functools.partial(SilentHandler, snapshot=directory, index=index, repairs=repairs))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with tempfile.TemporaryDirectory(prefix='keys-') as work:
            asked, answered = os.path.join(work, 'asked.json'), os.path.join(work, 'answered.json')
            with open(asked, 'w', encoding='utf-8') as f: json.dump({'url': f"http://127.0.0.1:{server.server_address[1]}{index['path']}", 'runs': runs}, f)
            command = ['sh', os.path.join(HERE, '..', 'copy_limit.sh'), '1', shutil.which('node') or 'node', os.path.join(HERE, 'press_keys.mjs'), asked, answered]
            done = subprocess.run(command, cwd=work, capture_output=True, text=True, errors='replace', check=False, timeout=TIMEOUT_S)
            if done.returncode or not os.path.exists(answered): raise RuntimeError(f'exit {done.returncode}: {(done.stderr or done.stdout).strip()[-2000:]}')
            with open(answered, encoding='utf-8') as f: return json.load(f)
    finally:
        server.shutdown(); server.server_close()


def element(focus):
    """What tells one focused element from another: its id, else what it says and where it leads. Two that look alike count as one, so no parting is claimed for them."""
    if focus is None: return None
    return (focus['tag'], focus['id']) if focus['id'] else (focus['tag'], focus['role'], focus['name'], focus['href'])


def after_each(steps, actions):
    """The focused element after each action: an action that sent no key leaves it where it was."""
    last = {step['action']: element(step['focus']) for step in steps}
    out, now = [], None
    for i in range(len(actions)):
        now = last.get(i, now)
        out.append(now)
    return out


def parting(found, answered):
    """(the first action, from 0, after which the sides' focus differs, or None; whether the keys made it differ and not the time they went)."""
    (first, a), (second, b) = found.items()
    runs = {run['name']: run['steps'] for run in answered}
    one, other = after_each(runs[first], a['actions']), after_each(runs[second], b['actions'])
    at = next((i for i, (x, y) in enumerate(zip(one, other)) if x != y), None)
    if at is None or None not in runs: return at, False
    control = after_each(runs[None], b['actions'])
    return at, control[at] == one[at]


class Keys:
    """The keys tried on the saved pages of `homes`. Every unit of one part of one page asks for the same run, which is made once."""
    def __init__(self, homes): self.homes, self.made = homes, {}

    def tried(self, channel, by_side, sides):
        """{browser, sides: {side: {capture, key capture, start age s, actions, steps}}, parts at, of the keys} for the part that reads `channel`, or {missing, why}: `why` can name the host's paths."""
        found = {side: side_keys(channel, side, by_side, sides) for side in sides.names}
        if not all(found.values()): return {'missing': NO_KEYS}
        first = next(c for captures in by_side.values() for c in captures)      # every capture of a page has its port and path
        try: directory = page_code.find_snapshot(first.port, first.path, self.homes)
        except Exception as e: return {'missing': NO_SAVED_PAGE, 'why': f'{type(e).__name__}: {e}'}      # a home that cannot be read loses no report
        if not directory: return {'missing': NO_SAVED_PAGE}
        runs = runs_of(found)
        asked = json.dumps([directory, runs])
        if asked not in self.made:
            try: self.made[asked] = press(directory, runs)
            except Exception as e: self.made[asked] = e      # a browser that cannot start is told of every unit, and not tried again
        answered = self.made[asked]
        if isinstance(answered, Exception): return {'missing': NOT_RUN, 'why': f'{type(answered).__name__}: {answered}'}
        at, of_the_keys = parting(found, answered['runs'])
        steps = {run['name']: run['steps'] for run in answered['runs']}
        started = {run['name']: run['startMs'] for run in runs}
        compared = min(len(side['actions']) for side in found.values())
        return {'browser': answered['browser'], 'keys compared': compared, 'sides': {side: {**found[side], 'startMs': started[side], 'steps': steps[side]} for side in found}, 'parts at': at, 'of the keys': of_the_keys}


def key_of_unit(unit, tried, place, walked):
    """The action, from 0, the unit follows: its own press of the Tab walk, or the last key of a part, whose words are not one key's. None where it cannot be told."""
    if unit['channel'] != 'stops': return min(len(side['actions']) for side in tried['sides'].values()) - 1
    from two_readers import explain      # explain reads this module
    return explain.reference_stop(unit, place, walked)


def of_unit(tried, unit, by_side, read, place=None):
    """`tried` with `unit key`, the action the unit follows. `read` is {capture name: its channels}."""
    if 'missing' in tried: return tried
    words = [read[c.name][unit['channel']] for captures in by_side.values() for c in captures]
    if place is None and unit['phrase'] is not None: place = pace.reference_of(unit, words)
    walked = [(c, read[c.name]['stops']) for captures in by_side.values() for c in captures]
    return {**tried, 'unit key': key_of_unit(unit, tried, place, walked)}
