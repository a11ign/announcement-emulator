# A11-1188: `visited` on a link to the page itself

The corpus walk loads a page again wherever every capture of the box did before its Tab walk, a feed or not. What a page writes into its history as it is read is known only to the next document, so 18710's link to itself is `visited` there. The causes are in `middleware/results/dev-loop/a11-1188/causes.md`.

The second test drives a real Chromium and NVDA's source, and skips where one is missing. The readings of the saved pages need the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capture_viewport.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1188_own_address_visited.py'
```
