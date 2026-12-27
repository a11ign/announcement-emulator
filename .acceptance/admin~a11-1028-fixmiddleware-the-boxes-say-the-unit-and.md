# The pages of A11-1028 and A11-1029 captured again (step 1 of A11-1028)

The new capture pairs of 18521, 18602, 18606 and 18657 are stored on the agents host and named in their rounds' `host-records.json`. No runtime code changes. The captures, verdicts and reading are in `middleware/results/dev-loop/a11-1028/step-1.md`. The second command reads the host's files, so it runs on the agents host.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1018_records.py'
python3 -c "import sys; sys.path.insert(0, 'middleware/agreement'); import round2_records as rr; rounds = ['middleware/results/production-exam-%s-nvda-2026-3-2' % n for n in (4, 5)]; [rr.records_in(r) for r in rounds]; names = [n for r in rounds for n in rr.load(r + '/host-records.json')['records']]; assert all(sum(n.startswith('capture-host-%d-' % p) for n in names) == 2 for p in (18521, 18602, 18606, 18657))"
```
