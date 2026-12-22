# A11-816: a sweep job ends on its step limits, not on the machine's speed

The reading of a page before its sweeps was ended after 60 s of wall time, so record 11 of `misses/devtools-focus-within-menu` pressed 606 to 638 keys from run to run. The clock is now one guard of 900 s for the whole job, and each sweep record says how its reading ended (`readThrough`).

The first three commands run anywhere. The last needs a Foresay bundle in `EMU_DOWNLOADS`: it replays the recording three times on one core at once, which on `main` cuts the reading short.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_time_stops.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_diff.py'
if [ -z "${EMU_DOWNLOADS:-}" ]; then echo 'SKIPPED: no Foresay bundle in EMU_DOWNLOADS'; else
  out="$(mktemp -d)"
  for i in 1 2 3; do taskset -c 0 "$EMU_DOWNLOADS/python/bin/python3" -I -B middleware/runtime/replay.py middleware/runtime/fixtures/misses/devtools-focus-within-menu.jsonl.gz --out "$out/$i.json" & done; wait
  python3 -c "import json,sys; r=[json.load(open(f'{sys.argv[1]}/{i}.json'))['records'][11] for i in (1,2,3)]; print([(x['keys'], x['readThrough']) for x in r]); assert all(x['keys'] == 638 and x['readThrough'] == {'stop': 'maxSteps', 'steps': 600} for x in r)" "$out"
fi
```
