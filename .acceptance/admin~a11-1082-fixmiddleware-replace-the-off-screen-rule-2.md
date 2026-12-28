# An inline element's box holds what is in it (A11-1082, part 2)

The generated pages ask Chromium's own answer. They skip where node, playwright or the browser is missing. The second command needs no browser.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1082_off_screen.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1082_off_screen.py' -k test_an_inline_links_box
```
