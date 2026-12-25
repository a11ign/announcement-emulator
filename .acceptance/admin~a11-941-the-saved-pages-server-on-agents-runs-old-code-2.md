# A11-941, step 2: what the older page server had already cost

The list of records served by older code, in `middleware/results/served-by-a11-941/`, and a fix to the follower's real-units test, which left a failed unit in the host's systemd when its folder went first.

The last command reads every row of `records.tsv` back from the committed fleet records. The test of the real units needs a user systemd and skips without one.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_follow_service.py' -v
python3 -c 'import json,sys; sys.path.insert(0,"middleware/agreement"); import round2_records as r; rows=[l.split("\t") for l in open("middleware/results/served-by-a11-941/records.tsv").read().splitlines()[1:]]; got={n:r.records_in("middleware/results/"+n) for n in {x[0] for x in rows}}; assert all(json.loads(got[x[0]][x[1]])["capturedAt"]==x[4] for x in rows); print(len(rows),"rows match their records")'
```
