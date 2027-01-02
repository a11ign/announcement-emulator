# A11-1284: the walk lands on its field as the box does

The corpus walk presses NVDA's Control+Home before it scrolls to its typed field and, in an agreement run, waits as the box's worker does before NVDA+Space. Only the tests' walk changes, nothing that ships.

The readings of the real pages need the compute server and are not part of the block. The words' tests skip where NVDA 2026.3.2's source is not in `EMU_DOWNLOADS`.

Acceptance:

```bash
env --chdir=middleware/sample-suite npx playwright test --config playwright.plain.config.ts --project=field a11-1284 reach-as-nvda
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1284_land_as_nvda.py' -v
```
