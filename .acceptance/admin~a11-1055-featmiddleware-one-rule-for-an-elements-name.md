# A list keeps the words NVDA's buffer last read (A11-1055)

Where Chromium sends NVDA no event for a change (`description`, `placeholder`, `invalidState`, `hierarchicalLevel`, `roleDescription`, `autoComplete`), an element list says the element as the buffer last read it, and a focus says it as it is. The split of the `name` units by cause, and the pages before and after, are in `middleware/results/dev-loop/a11-1055/split.md`.

The command runs the rule's tests, the `clickable` tests that share what renders a node again, and the check of the rules table. The one test that boots NVDA is skipped where its source is not set up.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -p 'test_a11_1055*.py' && python3 -B -m unittest discover -s middleware/runtime -p 'test_a11_883*.py' && python3 -B middleware/results/dev-loop/a11-1048/check_rules.py
```
