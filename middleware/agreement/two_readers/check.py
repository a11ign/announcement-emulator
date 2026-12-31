"""Which captures count, and why each other one does not."""
import collections, json

import load_state
import measure
import served_by

from two_readers.design import GUIDEPUP, OWN

NVDA = '2026.3.2'
BUFFER = ['virtualBuffer']
MAX_MS = 480000
REPLACED = 'the page was read again with a higher maxMs, and only those captures are its own'
EDGE_NOTICE = 'send feedback button removed from toolbar'      # said by Edge in a capture's new browser profile (A11-1046's to fix)
EDGE_NOTICE_REASON = "Edge's notice about its toolbar is in what the comparison reads"


def heard_edge_notice(capture):
    """Whether the notice stands in the title, the transcript, the structure or the interaction. The reader's own log is not compared, so it does not refuse."""
    read = [(measure.last_mark(capture, 'documentReady') or {}).get('title'), *(capture.get(key) for key in ('transcript', 'structure', 'interaction'))]
    return EDGE_NOTICE in json.dumps(read, ensure_ascii=False).lower()


def edge_notice_count(refused):
    """{reader: captures refused for the notice}, both readers named."""
    found = collections.Counter(row['capture'].reader for row in refused if EDGE_NOTICE_REASON in row['reasons'])
    return {reader: found[reader] for reader in (GUIDEPUP, OWN)}


def frames_swept(capture):
    """Whether guidepup's frame key was really pressed: the sweep was asked, ended on no deadline, and where the plan's budget ended it a step had been taken."""
    entry = (capture.get('observed') or {}).get('frames') or {}
    stops = list((entry.get('stop') or {}).values())
    if not entry.get('asked') or not stops or 'deadline' in stops: return False
    if 'budget' not in stops: return True
    sweep = next((e for e in reversed(capture.get('diagnostics') or []) if e.get('event') == 'sweep' and e.get('type') == 'frame'), {})
    return (sweep.get('prevTrips') or 0) + (sweep.get('nextTrips') or 0) > 0


def title_of(record):
    return measure.norm(measure.page_title((measure.last_mark((record or {}).get('capture') or {}, 'documentReady') or {}).get('title')))


def served(capture, served_logs):
    """The hash of what the page server answered for the page when this was captured, or None where no log says."""
    for events in served_logs:
        found = served_by.served_at(events, capture.port, capture.path, capture.record.get('capturedAt') or capture.started)
        if found: return found['served']
    return None


def reasons(capture, code, records, served_logs):
    """Why this capture does not count, or [] where it does. `code` is the trial release's worker code, or the set of codes that count, `records` the current records by port, `served_logs` the page server's logs."""
    record, cap = capture.record, capture.capture
    if record is None and capture.status == 'done': return ["it did not succeed: its record is not in the fetched job"]
    if measure.fleet_channels(record) is None: return [f"it did not succeed: {cap.get('error') or (record or {}).get('error') or capture.error or 'no structure'}"]
    environment, out = cap.get('environment') or {}, []
    codes = [code] if isinstance(code, str) else sorted(code)      # `in` on a plain string would take a part of a code
    if environment.get('workerCode') not in codes: out.append(f"worker code {environment.get('workerCode')}, not {' or '.join(codes)}")
    for what, got, want in (('NVDA', environment.get('screenReaderVersion'), NVDA), ('Edge', environment.get('browserVersion'), capture.edge),
                            ('reader', environment.get('screenReaderBackend') or GUIDEPUP, capture.reader)):
        if got != want: out.append(f'{what} {got}, not {want}')
    if heard_edge_notice(cap): out.append(EDGE_NOTICE_REASON)
    started = cap.get('cleanStart') or {}
    if (started.get('screenReader'), started.get('browserProfile')) != ('new', 'new'): out.append('it did not start clean')
    if load_state.load_state(record) != load_state.ENDED: out.append("the page's load did not end, or is not said to have")
    titles = {title_of(r) for r in records.get(capture.port, [])} - {''}      # a record that failed can hold none, and then says nothing of the page
    if titles and title_of(record) not in titles: out.append('its title is not the one the current record of this page has')
    if served(capture, served_logs) in (None, served_by.UNKNOWN): out.append("what served the page is not in the page server's log")
    if capture.reader == GUIDEPUP and not frames_swept(cap): out.append('no frame sweep')
    if capture.reader == OWN and (measure.last_mark(cap, 'documentReadThrough') or {}).get('documentApis') != BUFFER: out.append('not shown to be read through the virtual buffer')
    return out


def check(captures, code, records, served_logs, retry_jobs=()):
    """(counted {port: {reader: [capture]}}, refused [{capture, reasons}], retries [{port, reader, box}], one for each try still owed). `captures` are in the order their jobs were submitted. A capture that does not count gets one more try on
    its box. `retry_jobs` names the jobs that are those tries: on one box every pass is a job of its own, so a later job is not by itself a try. A try that fails too ends it. Where a page was read again with `maxMs`, only those captures are its own."""
    longer = {c.port for c in captures if c.body.get('maxMs') == MAX_MS}
    passed, refused, owed, hashes = [], [], collections.Counter(), collections.defaultdict(set)
    for capture in captures:
        if capture.port in longer and capture.body.get('maxMs') != MAX_MS:
            refused.append({'capture': capture, 'reasons': [REPLACED]})      # not a failed capture, so no try is owed
            continue
        why = reasons(capture, code, records, served_logs)
        slot = (capture.port, capture.reader, capture.box)
        if capture.job in retry_jobs: owed[slot] = max(owed[slot] - 1, 0)      # a try is spent, whether it counts or not
        if why:
            refused.append({'capture': capture, 'reasons': why})
            if capture.job not in retry_jobs: owed[slot] += 1
            continue
        passed.append(capture); hashes[capture.port].add(served(capture, served_logs))
    changed = {port for port, found in hashes.items() if len(found) > 1}
    counted = {}
    for capture in passed:
        if capture.port not in changed: counted.setdefault(capture.port, {GUIDEPUP: [], OWN: []})[capture.reader].append(capture)
    refused += [{'capture': c, 'reasons': ['what served this page changed between its captures']} for c in passed if c.port in changed]
    return counted, refused, [{'port': port, 'reader': reader, 'box': box} for port, reader, box in owed.elements()]
