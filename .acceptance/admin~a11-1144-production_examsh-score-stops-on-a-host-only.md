# A11-1144: `production_exam.sh score` packs its host-only rounds without the publication guard

A page that prints its visitor's address no longer stops a score: the rounds `production_exam.py sides` makes stay on the host and are packed as they are. The guard now stands where files leave the host: `production_exam.py leave-out` moves every result that may not be committed into `left-out/` beside the results, and `score` takes an older file of the same name out of `<out dir>`. `round2_records.py pack` and `frozen_pages.py`, whose archives are committed, refuse as before.

no-release: only the measuring tools in `middleware/agreement/` change, which are not part of the published package.

The last step needs exam 8's records, which are on the agents host only; elsewhere it says that it was skipped.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round2_records.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'
bash -c 'H="$HOME/.local/share/a11ign/production-exam-8"; if [ -d "$H/records" ] && [ -f "$H/score/frozen/round/fleet-records.tar.gz" ]; then D="$(mktemp -d)" && EXAM=production-exam-8 python3 -B middleware/agreement/production_exam.py sides middleware/results/production-exam-8/frozen-pages.json "$H/records" "$D" frozen && cmp "$D/frozen/round/fleet-records.tar.gz" "$H/score/frozen/round/fleet-records.tar.gz" && echo "host check: same archive" && rm -rf "${D:?}"; else echo "host check skipped: the exam-8 records are not on this host"; fi'
```
