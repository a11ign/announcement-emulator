# A11-824: Foresay exam 6, the figure and its coverage

On 40 fresh pages Foresay reads 97.1% / 97.2% of the units compared, and those are 42.5% of the fleet's units (`middleware/results/production-exam-6/README.md`). These commands run anywhere; the readings themselves need the host's saved pages.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_set_aside.py'
python3 middleware/agreement/set_aside.py check middleware/results/production-exam-6
for b in 160.0.8195.19 159.0.8154.6; do python3 middleware/agreement/exam_interval.py "middleware/results/production-exam-6/held-out/$b/devtools-linux/page-counts.json" --seed 20261222; done
```
