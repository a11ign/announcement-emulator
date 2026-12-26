# Foresay counts a feed's results as the box's page had them (A11-991)

Two causes. The corpus walk scrolls a page to its end before the Tab walk, so a feed had its second batch before result 1; the box loaded such a page again. And where the focus itself asks for the next batch, the tree that answers the focus is read after it arrived.

`capture_viewport.py` marks `loadAgain` where both passes of the box's records reloaded the page and its links grew while it was swept, and the Linux corpus walk loads such a page again. The page script counts the elements of the focused element's kind at the focus, and the predictor tells a set that grew afterwards as it was.

The replay of the recording needs NVDA's source and is run by CI's `runtime-nvda` job, not by this block; the unit tests of the same rule need none. The live readings of 18135 are in the pull request and in `middleware/results/dev-loop/a11-991/closing.md`; they need the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capture_viewport.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_991_set_at_focus.py' -k SetAsAtFocus
env SAMPLE_SUITE_PORT=19433 pnpm --dir middleware exec playwright test tests/fixtures/a11-991 -c sample-suite/playwright.plain.config.ts --project=fixtures
```
