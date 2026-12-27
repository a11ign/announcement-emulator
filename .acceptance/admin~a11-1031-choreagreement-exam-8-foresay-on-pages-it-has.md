# Production exam 8, step 2: one reading on each build, and the score (A11-1031)

The write-up and the counts of exam 8 are in `middleware/results/production-exam-8/`. Foresay reads 98.8% (160) and 98.6% (159) at 99.4% coverage on 44 pages it had never seen. No code changes. The block checks what can be checked
without the host's saved pages: the interval recomputed from the committed page counts, the set-aside units against the coverage, the pages compared, and that no records, misses or causes are committed.

Acceptance:

```bash
set -e
cd middleware
interval() { python3 -B agreement/exam_interval.py results/production-exam-8/held-out/$1/devtools-linux/page-counts.json --seed 20261227 | tail -1; }
test "$(interval 160.0.8195.19)" = "98.8% of 8587 units on 44 pages, 95% interval 97.7% to 99.6%"
test "$(interval 159.0.8154.6)" = "98.6% of 8587 units on 44 pages, 95% interval 97.4% to 99.4%"
python3 -B agreement/set_aside.py check results/production-exam-8
test "$(grep -c 'pages: 44 compared against 20: met' results/production-exam-8/bars.txt)" = 2
python3 -B -m unittest discover -s agreement -t agreement -p 'test_production_exam*.py'
```
