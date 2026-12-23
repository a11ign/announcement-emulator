# A11-908: production exam 7, 40 fresh pages on worker 0.30.0, read at 3542d93

40 pages nobody had seen, captured by the fleet and pushed before the owner's commit was written down, then read once in each build. Linux frozen: 96.6% (160) and 96.7% (159) at 99.9% coverage. The write-up is `middleware/results/production-exam-7/README.md`.

The command needs Python 3 with PyYAML and a full clone of this branch; no fleet, no browser and none of the host's saved pages. It checks: the exam's registration and the two new tools; that no candidate is on a seen site; the freeze at its own commit; that the 40 pages' records have the committed hashes and two passes showing one address and title; the comparable share; the units set aside; the interval of each build.

Acceptance:

```bash
set -eu
R=middleware/results/production-exam-7
for p in 'test_production_exam*.py' test_seen_sites.py test_fleet_share.py; do python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p "$p"; done
python3 middleware/agreement/seen_sites.py check $R/candidates.json $R/excluded-hosts.json
python3 middleware/agreement/make_freeze.py check $R/freeze.json --head "$(git log -1 --format=%H -- $R/freeze.json)"
T="$(mktemp -d)"
python3 middleware/agreement/round2_records.py unpack $R "$T"
(cd "$T" && sha256sum --quiet -c -) < $R/fleet-records.sha256
python3 middleware/agreement/production_exam.py differing "$T" $R/held-out-pages.json "$T/kept.json" | grep -x 'no page differs between its two captures'
python3 middleware/agreement/fleet_share.py count $R/held-out-pages.json "$T" "$T/share.json"
cmp "$T/share.json" $R/fleet-share.json
python3 middleware/agreement/set_aside.py check $R
for b in 160.0.8195.19 159.0.8154.6; do python3 middleware/agreement/exam_interval.py $R/held-out/$b/devtools-linux/page-counts.json --seed 20261223 | tail -1; done
```
