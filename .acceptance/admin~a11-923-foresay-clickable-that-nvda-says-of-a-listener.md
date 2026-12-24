# When NVDA builds its buffer: measured, and the `clickable` rule kept (A11-923)

A11-909 had already fixed the ticket's misses. This adds the fleet probe and the replay counts that show it, in `middleware/results/dev-loop/a11-923/`, and changes no code that predicts. The replays need the recordings on the agents host, so their counts are in `closing.md` and are not run here.

The command checks that no runtime file changed, that the tests of the kept rule pass, and that the probe's pages hold the lines the table names. It needs Python only.

Acceptance:

```bash
git diff --quiet origin/main...HEAD -- middleware/runtime \
  && python3 -m unittest middleware/runtime/test_a11_883_clickable.py middleware/runtime/test_a11_909_loading_and_frames.py \
  && python3 -B -c "import sys; sys.path.insert(0, 'middleware/results/dev-loop/a11-923'); import probe; a, b = probe.page(False), probe.page(True); assert a.count(b' line.</div>') == 13 and b'slow.gif' in b and b'slow.gif' not in a"
```
