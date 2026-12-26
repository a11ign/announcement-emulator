# A11-984: a framed document that is never heard is heard, or is said not to be

18104's embedded video was sometimes silent: its document was made before the runtime's script was set to run in new documents, so nothing listened in it. The runtime now asks each frame of the page's own target
whether it can be heard, cures what it finds, and says on stderr where it cannot. Cause and readings are in `middleware/results/dev-loop/a11-984/closing.md`.

The block needs Node, `@playwright/test` and a Chromium: without them the browser tests skip.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -p 'test_a11_984_framed_listener.py' -v
python3 -m unittest discover -s middleware/runtime -p 'test_a11_902_srcdoc_frame.py'
python3 -m unittest discover -s middleware/runtime -p 'test_cdp.py'
python3 -m unittest discover -s middleware/runtime -p 'test_replaced_document_focus.py'
```
