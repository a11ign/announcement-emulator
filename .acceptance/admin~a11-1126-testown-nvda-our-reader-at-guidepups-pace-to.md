# A11-1126 step 2: the 34 units, read at guidepup's pace

`two_readers.pace` answers each of the 34 units A11-1050 left unexplained from the kept captures and new ones, and `docs/two-readers-pace-a11-1126.md` is the table. The captures hold page text and stay on the host, so the block proves the answer rules and that the committed report has 34 units, each with one of the three answers, and a row for each in the table.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pace.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_two_readers.py'
python3 -c "import json; u = json.load(open('middleware/results/pace-a11-1126/report.json'))['units']; a = {'the page\'s time', 'the reader, or something other than time', 'neither: the page varies'}; assert len(u) == 34 and all(r['answer'] in a for r in u)"
python3 -c "import re; assert len(re.findall(r'(?m)^[|] 18\d{3} [|] ', open('docs/two-readers-pace-a11-1126.md').read())) == 34"
```
