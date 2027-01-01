# A reading with fewer pages than workers is kept

A worker that read no page never had a browser. The production exam's script, the macOS reading step and the shard merge no longer take it for a run in another Chromium build (A11-1212).

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1212_idle_workers.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_merge_shards.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_6.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page_repeat.py'
```
