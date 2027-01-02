# Quick Tabs do not fall behind (A11-1233, step 3 of 4)

A read of the tree that differs only in focus and in what is off the screen patches NVDA's buffer in place of building it again. A focus move queued behind moves the browser is still answering is waited for.

The buffer test needs NVDA's source (the `runtime-nvda` CI job runs it); without it its tests skip.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1233_kept_buffer.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_959_slow_browser.py'
```
