# A11-582: the `load` sweep of a page with a dialog open

The "missing nodes" of the Sheffield page were not missing from the tree. A cookie banner's `dialog` sweep was scheduled first, over the same tree as the page's load, and the `load` sweep was dropped as a duplicate (`middleware/runtime/predict.py`). `measure.py` reads the `load` sweep, so every swept unit of the page read as `conversion: node`. The load now gets its own record: from the same walk when the tree is the one the dialog walked, from a walk of its own when anything in it differs. A page listed in `middleware/agreement/not-held-out.json` is never sampled as held out again. The write-up is `middleware/results/devtools-node-loss/README.md`.

The block below runs the runtime's and the agreement tooling's tests. `test_node_loss.py` replays a recorded session of a small page with a dialog open, without NVDA; `TheRecordedSessionThroughNvda` also runs it through NVDA where the emulator is installed (`EMU_DOWNLOADS` naming an unpacked bundle) and is reported as skipped where it is not. The live reads of third-party pages are not repeatable in this block.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
```
