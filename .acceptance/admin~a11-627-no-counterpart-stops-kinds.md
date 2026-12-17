# A11-627, pass 22: a frame that takes the focus is a stop of the walk

A frame with nothing in it that can take the focus (an embedded video, an advertisement) takes the focus itself on a Tab. No element of it gets a `focusin`, so the runtime never told the move, and the fleet's NVDA+Tab says the frame's document at that stop. The frame's own window now tells it; in agreement mode the move is recorded as a stop with nothing said and NVDA+Tab's words; outside agreement mode nothing is recorded and no event is reported lost.

`test_cdp.py` runs the page script on a stand-in window (told in a frame with no element focused, not told where an element has the focus, not told in the page's own window). `test_frame_document_focus.py` replays a recording of `sample-suite/pages/misses/frame-document-focus.html` through NVDA (needs the emulator's virtualenv and NVDA's source; skipped without them) and, on stand-ins, checks that outside agreement mode a frame's move is not heard (and is, in agreement mode, as any other). On `main`, three of the replay's tests, the one that says a frame is not heard outside agreement mode, and two of the page script's fail.

`middleware/results/dev-loop/README.md`, "Pass 22", says what the 203 units of `no counterpart, stops` are made of, and the pass's figure.

The change has a changeset: `middleware/runtime/` ships in the package.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_cdp.py' -k AFrameThatTakesTheFocus
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_frame_document_focus.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_main.py'
```
