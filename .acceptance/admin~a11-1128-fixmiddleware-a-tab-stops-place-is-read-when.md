# A11-1128: a stop is read once the work its focus began has ended

An agreement run's reading of a stop also waits for a one-shot timer set since the last key, and for a finite animation or transition of the element or of what is around it, to the reading's 1 s. The causes of the six `off screen` units are in `middleware/results/dev-loop/a11-1128/causes.md`.

The reading of the named pages needs the agents host and is not part of the block. `AtRest` skips where NVDA 2026.3.2's source is not there.

Acceptance:

```bash
env --chdir=middleware/sample-suite npx playwright test --config playwright.plain.config.ts --project=field a11-1128-at-rest
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1128_at_rest.py' -v
python3 middleware/results/dev-loop/a11-1048/check_rules.py
```
