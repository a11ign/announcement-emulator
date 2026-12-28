# A11-1093, step 2 of 3: a nameless graphic in a named link, and `aria-busy`

Foresay says an `aria-busy` element is busy, as Chromium's `MSAAState` gives it to NVDA, but not a document with content. Seven generated pages hold Foresay to the fleet NVDA 2026.3.2's lists and Tab stops for a graphic with no name in a link; `told.html` fails without the change. No rule for graphics changed: `middleware/results/dev-loop/a11-1093/graphics.md` says why. `guards busy` lists the development pages that hold the change's construct.

The fleet captures and the readings need the agents host and are not part of the block.

Acceptance:

```bash
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1093_graphics.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1083_graphics.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_construct_pages.py'
```
