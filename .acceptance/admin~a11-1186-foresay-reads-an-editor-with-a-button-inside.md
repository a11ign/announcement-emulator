# A field's text is in the nodes under it where Chromium marks it non-atomic (A11-1186)

The runtime marks each tree with Chromium's `kNonAtomicTextFieldRoot` (`middleware/runtime/axtree.py`), and the stand-in and the focus's note read that in place of `richlyEditable`. The browser tests need
Chromium, Playwright and NVDA's source, and skip without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1186_editing_hosts.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_typed.py'
```
