# A11-998: `clickable` before a heading, a link or a landmark

A node below the window of a loading page that gets its click listener as the page is scrolled down to it is not said to be `clickable` (18663). 18114, 18157 and 18663 are scored against new records. The write-up is `middleware/results/dev-loop/a11-998/closing.md`.

The captures and the reading need the fleet and the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_998_clickable.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_930_clickable.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_920_late_anchor.py'
```
