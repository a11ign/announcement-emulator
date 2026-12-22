# A11-832: Foresay runs NVDA 2026.3.2, the version the fleet moves to

The runtime's NVDA is the commit `nvda/pin.json` names in a11ign/nvda-speech-stream, and every stand-in is ported to it. What NVDA changed, and what each changed unit of the development set comes from, is in `middleware/results/nvda-2026-3-2/`. **It must not merge before the fleet is on 2026.3.2** (A11-813, step 4).

Acceptance:

```bash
. ./pins.env && [ "$(gh api repos/a11ign/nvda-speech-stream/contents/nvda/pin.json -H 'Accept: application/vnd.github.raw' | python3 -c 'import json, sys; print(json.load(sys.stdin)["source"]["commit"])')" = "$NVDA_REV" ]
python3 -m unittest discover -s emu/gatefixes -t emu/gatefixes -p 'test_label_text.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_832_nvda_port.py'
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_*.py'
```
