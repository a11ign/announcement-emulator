"""Run the predictor over a session that was recorded (AE_RECORD=<file> when the runtime ran), without a browser:

    python -I replay.py <recording.jsonl[.gz]> [--report-focus] [--no-sweeps] [--quiet]

Prints the records as one JSON list. What the tests of the predictor are made from, and a way to see again what a run was told. `--quiet`: a gap in the recording longer than STATE_QUIET is a time in which
the runtime had nothing to do, and the states that are quiet are swept in it, as they are in a run (without it a state is swept when the recording ends, from the last tree it had).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import import_trace; import_trace.install()      # first, so that an import that fails is in the trace; only when ANNOUNCEMENT_EMULATOR_IMPORT_TRACE is set: what the run read from the bundle (A11-231)
import gzip, json, time


def replay(path, quiet=False, **options):
    path = os.path.abspath(path)      # NVDA's boot changes the working directory
    import predict
    from main import Ordered
    records = []
    predictor = predict.Predictor(records.append, **options)
    ordered = Ordered()
    opener = gzip.open if path.endswith('.gz') else open
    last = None      # when the recording last told the runtime of the page
    with opener(path, 'rt') as f:
        for line in f:
            row = json.loads(line)
            if quiet and row['k'] in ('snap', 'page'):
                if last is not None and row['arrived'] - last > predict.STATE_QUIET:      # the runtime was idle: what it had is read, and a state that has been quiet this long is swept (`main.py idle`)
                    for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
                    predictor.settle_states(time.time() + predict.STATE_QUIET + 1)
                last = row['arrived']
            if row['k'] == 'page': predictor.on_page_event(row['body'])
            elif row['k'] == 'ready':      # the browser was reached again (main.py)
                for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
                ordered.reset(); predictor.restart()
            else:
                ordered.add(row['body'], row['arrived'])
                for snap in ordered.ready(row['arrived']): predictor.on_snapshot(snap)
    for snap in ordered.ready(float('inf'), final=True): predictor.on_snapshot(snap)
    stats = predictor.finish()
    return records, stats


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    records, stats = replay(args[0], quiet='--quiet' in sys.argv, sweeps='--no-sweeps' not in sys.argv, report_focus='--report-focus' in sys.argv)
    print(json.dumps({'records': records, 'stats': stats}))
