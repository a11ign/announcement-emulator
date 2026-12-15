# form-fields-links (A11-609)

`late-widget.html` is a made-up page (no third party's text): a search form, a heading, three links, and a feedback form (`Was this page useful?`, `Yes`, `No`) that its script draws 2.6 s after the page has loaded, more than the runtime's `STATE_QUIET` (1.5 s) after the page's last change. It stands for canada.ca's "Did you find what you were looking for?" form, which was four missed form-field units in round two.

`late-widget.jsonl.gz` is what the runtime was told while Chromium 160.0.8195.19 (Playwright 1.66.0's) read it through the DevTools port, as `AE_RECORD` writes it: three trees of 29 nodes within a few milliseconds, then, 2.6 s later, one of 39 with the form. `test_form_fields_links.py` replays it (`replay.py --quiet` takes the 2.6 s gap as a time in which the runtime was idle, so the first state is swept before the form is drawn, as it is in a run).

To make it again: start Chromium with `--remote-debugging-port=<p>`, run `AE_RECORD=<file> python -I middleware/runtime/main.py --port <q> --cdp <p> --report-focus` with the emulator's Python, open the page, wait about seven seconds, send `{"cmd":"drain"}` and `{"cmd":"quit"}` on its stdin, and replace the page's address with `http://example.test/forms` in the recording.
