# A11-883: say `clickable` as NVDA last read it

A node keeps its `click` action, or its lack of one, until something has NVDA's buffer render it again. The counts and causes are in `middleware/results/dev-loop/a11-883/closing.md`.

The last test of the file runs NVDA's source and is skipped without it (`EMU_DOWNLOADS`).

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_883_clickable.py'
```
