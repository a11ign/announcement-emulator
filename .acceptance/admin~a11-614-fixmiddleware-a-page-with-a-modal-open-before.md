# A11-614: a page that is a modal dialog alone is swept from the dialog, as NVDA reads it, and is no longer reported as a failure

The fleet's NVDA reads only a modal dialog that is open at the page's first read (round two's records: ryanair.com on a11y-worker-13 and 14, euronews.com on a11y-worker-10 and 16; `middleware/results/round-2-causes/a11-614-modal-at-load.md`). NVDA gives a web dialog a browse-mode buffer of its own, rooted at it (`WebDialog`). The runtime's sweep rooted its buffer at the document, where a dialog is an embedded application with no children, so the sweep of a dialog alone listed nothing though its census counted its heading and links.

A sweep of a tree that is a modal dialog alone is now made from the dialog (`predict.SweepSession`, `rooted_at_the_dialog`); a tree that is not a dialog alone, and the speech of every page, are as before. `nearlyEmpty` no longer has `dialogOnly`, and the report prints a neutral note in place of the failure line.

`test_modal_at_load.py` fails on the base for the behaviours (the notice's heading, links and buttons are listed from the recorded fixture with real NVDA, the dialog is the root of a sweep's buffer, a dialog alone is not `nearlyEmpty`) and passes on the branch; the kept-behaviour tests (a dialog beside page content, a page with no dialog, the speech of a page) pass on both. `format.test.ts` holds the note. The 5-of-5 macOS run on ryanair is `.github/workflows/load-sweep-macos.yml`, started by the stamp `middleware/results/round-2-causes/load-sweep-macos-run.txt`.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run lint
pnpm test
```
