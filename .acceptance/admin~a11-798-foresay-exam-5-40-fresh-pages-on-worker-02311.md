# A11-798 step 1 of 4: exam 5's rule, candidates and tools

Registers `production-exam-5` (48 pages, interleaved, 1920x1009), adds `exam-pages`, the page check and the interval, and commits the rule and 600 candidates before any is opened.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py'
node --test middleware/agreement/exam_page_check.test.ts
python3 middleware/agreement/make_freeze.py check middleware/results/production-exam-5/freeze.json
python3 -c "import json;d=json.load(open('middleware/results/production-exam-5/selection.json'))['sample'];assert [p['role'] for p in d]==['exam']*40+['reserve']*8"
python3 -c "import json;d=json.load(open('middleware/results/production-exam-5/candidates.json'))['candidates'];assert len(d)==600"
```
