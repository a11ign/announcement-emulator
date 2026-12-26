"""Whether NVDA's buffer of a fleet capture was built again from the finished page before the lists were read (A11-992).

    python3 buffer_state.py list <round dir> ...      for each round: how many of its records give each answer, and the names of those that are not `rebuilt`

A buffer NVDA built while the page loaded is updated in place, and can keep a state the finished page's buffer does not have (A11-992). The worker asks for a new one with NVDA+F5 and marks how that went. A record's
diagnostics give one of three answers, read from the marks before its first sweep:
  rebuilt       the last of them on the buffer is a rebuild that NVDA confirmed and that did not replace the document (`documentReplaced` is false; a worker before capture protocol 54 cannot say,
                and its confirmation is taken);
  not rebuilt   the last of them says anything else: a new window, a key not pressed or failed, no confirmation;
  not said      there is no such mark, or no sweep."""
import argparse, collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

REBUILT, NOT_REBUILT, NOT_SAID = 'rebuilt', 'not rebuilt', 'not said'
REFRESHED = 'browseBufferRefreshed'
BUFFER_MARKS = (REFRESHED, 'browseBufferFresh', 'browseBufferRefreshSkipped', 'browseBufferRefreshFailed')
SWEEP = 'sweep'
SAYS_WHETHER_REPLACED = 54      # the first capture protocol whose refresh mark carries `documentReplaced` (screenreader-worker A11-943)


def kept_the_document(mark, protocol):
    """Whether the key left the document in place. Null is a worker that could not tell, and no field from a worker that writes it (or of an unknown protocol) is no proof either."""
    if 'documentReplaced' in mark: return mark['documentReplaced'] is False
    return protocol is not None and protocol < SAYS_WHETHER_REPLACED


def confirmed(mark, protocol): return mark['event'] == REFRESHED and bool(mark.get('refreshed')) and kept_the_document(mark, protocol)


def buffer_state(record):
    """REBUILT, NOT_REBUILT or NOT_SAID for one record; NOT_SAID for one that is not there."""
    capture = (record or {}).get('capture') or {}
    marks = capture.get('diagnostics') or []
    first_sweep = next((i for i, mark in enumerate(marks) if mark.get('event') == SWEEP), None)
    before_sweeps = [] if first_sweep is None else marks[:first_sweep]
    on_buffer = [mark for mark in before_sweeps if mark.get('event') in BUFFER_MARKS]
    if not on_buffer: return NOT_SAID
    protocol = (capture.get('environment') or {}).get('captureProtocol')
    return REBUILT if confirmed(on_buffer[-1], protocol) else NOT_REBUILT


def lines_of(round_dir, records):
    """The lines `list` prints for one round: counts, then the names of the records that do not show a rebuild. `records` is {file name: record}."""
    states = {name: buffer_state(record) for name, record in records.items()}
    counts = collections.Counter(states.values())
    head = f"{round_dir}: {len(states)} records: " + ', '.join(f'{state} {counts[state]}' for state in (REBUILT, NOT_REBUILT, NOT_SAID))
    return [head] + [f'  {state}: {name}' for name, state in sorted(states.items()) if state != REBUILT]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); ap.add_argument('command', choices=['list']); ap.add_argument('rounds', nargs='+')
    a = ap.parse_args(argv)
    import round2_records      # here, as load_state.py has it
    for round_dir in a.rounds:
        records = {name: json.loads(data) for name, data in round2_records.records_in(round_dir).items()}
        print('\n'.join(lines_of(round_dir, records)))


if __name__ == '__main__': main(sys.argv[1:])
