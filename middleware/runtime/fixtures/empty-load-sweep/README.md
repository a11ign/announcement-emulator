# empty-load-sweep (A11-606)

`modal-after-load.html` is a made-up page (no third party's text): a savings page of 10 links and 5 headings, and a native `<dialog>` that its script opens with `showModal()` 700 ms after load and moves the focus into.

`modal-after-load.jsonl.gz` is what the runtime was told while Chromium 160.0.8195.19 (Playwright 1.66.0's) read it through the DevTools port, as `AE_RECORD` writes it (`test_empty_load_sweep.py` replays it): the page's first tree (80 nodes), then, once the dialog is open, the dialog alone (17 nodes, twice). Chromium leaves every node outside an open modal dialog out of its accessibility tree (`activeModalDialog`, the reason DevTools gives for an ignored node), which is what made round two's `load` sweeps of nationwide.co.uk, amtrak.com and ryanair.com count one link.

Its notice opens 700 ms after load, inside `NOTICE_BEFORE_THE_READ_MS` (A11-686), so the fixture's `load` sweep is of the notice (`noticeAfterMs` 703), as the fleet's NVDA would read it. A notice that opens later than that window is held by the stand-in tests in `test_empty_load_sweep.py` and `test_form_fields_links.py`.

To make it again: start Chromium with `--remote-debugging-port=<p>`, run `AE_RECORD=<file> python -I middleware/runtime/main.py --port <q> --cdp <p>` with the emulator's Python, navigate to the page, wait about five seconds, send `{"cmd":"drain"}` and `{"cmd":"quit"}` on its stdin, and replace the page's address with `http://example.test/savings` in the recording.
