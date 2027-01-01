# Foresay's benchmark measures a real browser, takes the heavy cases, and proposes from a result

`middleware/benchmark/compare.py` now also runs each side in real Chromium, with and without its sweeps, and writes the times, the memory and the words. `--full` adds the large and long cases, `benchmark.yml` runs them by hand, and `propose.py` turns a result into a proposal. A pull request is still held to counts only.

The last command needs the bundle's Python and NVDA's source: `EMU_DOWNLOADS`, or a replay bundle of this host that holds NVDA 2026.3.2 with its `mathPres`. It takes about five minutes, and its tests are skipped where there is none: the CI job `benchmark-quick` runs them and fails on a skip.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/benchmark -t middleware/benchmark -p 'test_[bj]*.py'
env -C middleware npx rstest run src/ci-shape.test.ts
bash -c 'export EMU_DOWNLOADS="${EMU_DOWNLOADS:-$(for d in "$HOME"/.local/share/a11ign/replay-bundles/*/; do if grep -qs release-2026.3.2 "$d/bundle.json" && test -d "$d/nvda-src/source/mathPres"; then echo "$d"; break; fi; done)}"; python3 -B -m unittest discover -v -s middleware/benchmark -t middleware/benchmark -p test_compare.py'
```
