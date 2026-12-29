# A11-1123: the walk reaches its field as NVDA does

The measure's walk types into the field NVDA's buffer holds (rendered and visible, whatever its box measures), scrolls to it as NVDA's `scrollIntoView` does, focuses it, and in an agreement run waits for the field's reading before it types.

The reading of the seven pages needs the agents host and is not part of the block. The words' tests skip where NVDA 2026.3.2's source is not in `EMU_DOWNLOADS`.

Acceptance:

```bash
env --chdir=middleware/sample-suite npx playwright test --config playwright.plain.config.ts --project=field reach-as-nvda
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1123_reach_as_nvda.py' -v
python3 middleware/results/dev-loop/a11-1048/check_rules.py
```
