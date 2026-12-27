# Production exam 8, step 2: one reading on each build, and the score (A11-1031)

The write-up and the counts of exam 8 are in `middleware/results/production-exam-8/`. Foresay reads 98.8% (160) and 98.6% (159) at 99.4% coverage on 44 pages it had never seen. No code changes. The block checks what can be checked
without the host's saved pages: the interval recomputed from the committed page counts, the set-aside units against the coverage, the pages compared, and that no records, misses or causes are committed.

Acceptance:

```bash
python3 -B -c "import sys,json; sys.path.insert(0,'middleware/agreement'); import exam_interval as e; got=[e.interval(json.load(open('middleware/results/production-exam-8/held-out/%s/devtools-linux/page-counts.json'%b)),seed=20261227) for b in ('160.0.8195.19','159.0.8154.6')]; assert [(round(100*g['figure'],1),round(100*g['low'],1),round(100*g['high'],1),g['pages'],g['units']) for g in got]==[(98.8,97.7,99.6,44,8587),(98.6,97.4,99.4,44,8587)], got"
python3 -B middleware/agreement/set_aside.py check middleware/results/production-exam-8
python3 -B -c "assert open('middleware/results/production-exam-8/bars.txt').read().count('pages: 44 compared against 20: met')==2"
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py'
```
