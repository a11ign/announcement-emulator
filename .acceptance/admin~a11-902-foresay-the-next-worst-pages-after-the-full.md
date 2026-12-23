# A11-902, step 4 of 4: a frame that takes its window over is listened on again

A frame's first document is empty, and a page that reads `contentDocument` at once has the page script run there. The `srcdoc` document takes the window over and the browser runs no script in it. The script's observers stayed on the old document, and sometimes the window's listeners were gone too (18116's games frame: walked, not heard). The frame now renews itself as it loads, and the page above renews it where its own listeners were lost. The readings and the cause are in `middleware/results/dev-loop/a11-902/step-4.md`, and every page of the ticket in `closing.md` beside it.

The command needs Node, Playwright's Chromium and `pnpm --dir middleware install`; it needs no NVDA source and no fleet. Its six tests all fail on the base. Each must run: a skipped test proves nothing.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_902_srcdoc_frame.py' -v
```
