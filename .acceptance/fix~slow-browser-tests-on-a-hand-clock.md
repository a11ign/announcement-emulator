# The tests of a slow browser move their own clock

`test_a11_959_slow_browser.py` starts no timer and does not sleep. What it asks of a focus move that waits is the same, with the class's own 1.5 and 20 seconds.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_959_slow_browser.py' && ! grep -nE 'time\.sleep|SLACK' middleware/runtime/test_a11_959_slow_browser.py
```
