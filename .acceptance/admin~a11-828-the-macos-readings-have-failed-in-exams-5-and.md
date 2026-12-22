# A11-828: the lost macOS shards are asked for again, and exam 6 is read on macOS

GitHub drops a queued macOS job it has no runner for. `middleware/agreement/macos_shards.py` lists, fetches and re-runs the shards of one `production-exam.yml` run, the workflow no longer reads on merge-queue branches, and a re-run shard replaces its own artifact.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_macos_shards.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py'
for b in 160.0.8195.19 159.0.8154.6; do for f in page-counts.json page-counts-run-c.json; do python3 middleware/agreement/exam_interval.py "middleware/results/production-exam-6/held-out/$b/devtools-macos/$f" --seed 20261222; done; done
```
