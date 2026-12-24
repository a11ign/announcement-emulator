# Foresay's `clickable` on 18653 and 18538: the records, not the rule (A11-930)

Today's NVDA says `clickable` of the listeners these two pages add as they load; the worker 0.26.0 records did not. Both pages' records are replaced and no predictor code changes. The replay needs the recordings on the agents host, so its counts are in `middleware/results/dev-loop/a11-930/closing.md` and are not run here.

The command checks that no predictor file changed and that the tests of the kept rule and of the replaced records pass. Its two record tests fail on the base's records. It needs Python only.

Acceptance:

```bash
test -z "$(git diff --name-only origin/main...HEAD -- middleware/runtime | grep -v '/test_')" \
  && EMU_DOWNLOADS=/nonexistent python3 -m unittest middleware/runtime/test_a11_930_clickable.py middleware/runtime/test_a11_909_loading_and_frames.py
```
