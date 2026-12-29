# A11-1136: one command that shows why two readers differ

`python3 -m two_readers.explain <page> [<channel> <unit>]` puts side by side what the kept captures and the saved page's own scripts hold for each unit that separates the readers, and `two_readers compare` runs it. The captures hold page text and stay on the host, so the block proves the command on generated pages and captures; the runs on A11-1126's units are in the pull request.

no-release: the tool is in `middleware/agreement/`, which is not part of the published package.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_explain.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_two_readers.py'
grep -q 'two_readers.explain' CLAUDE.md
grep -q 'Not traced" is not an answer' middleware/agreement/two_readers/report-template.md
```
