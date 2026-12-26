# A11-1011: the framed-listener test waits for state, and a frame reached late is judged as one reached in time

The write-up, with the load and the runs under it, is `middleware/results/dev-loop/a11-1011/closing.md`.

The block runs the framed-listener test and the other tests of the listener script. The framed-listener test needs Node, Playwright and Chromium, and skips without them. The 20 runs under load and the reading of 18104 are on the agents host, so they are not part of the block.

Acceptance:

```bash
cd middleware/runtime && python3 -m unittest test_a11_984_framed_listener test_set_content test_a11_902_srcdoc_frame test_cdp test_silent_page test_a11_959_slow_browser
```
