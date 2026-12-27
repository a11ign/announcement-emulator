# A11-1027, step 1: `clickable` of a listener the load added

A listener is taken for one a loading scroll brought only where no node below the scrolled window gained one in the same pair of trees (18538). The exception that left a listener on the box holding most of the page unheard (A11-909) is removed: 18710 and 18141 were captured again with NVDA's buffer rebuilt, and 18710 says `clickable` of that box.

The block runs the rules' tests. They use trees of their own and need no NVDA; the one test of the listed modules that boots NVDA skips without it.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1027_clickable.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_998_clickable.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_loading_and_frames.py' -v
```
