# One command compares two revisions of Foresay, and a pull request is held to the counts

`middleware/benchmark/compare.py` runs two revisions over the same made inputs with no browser and writes `result.json` and `result.md`. The CI job `benchmark-quick` holds a change to its base's calls, nodes and bytes, by ratios and never by a time.

The second half of the block needs the bundle's Python and NVDA's source: `EMU_DOWNLOADS`, or a replay bundle of this host that holds NVDA 2026.3.2 with its `mathPres`. It takes about five minutes.

Acceptance:

```bash
set -e
python3 -B -m unittest discover -s middleware/benchmark -t middleware/benchmark -p 'test_judge.py'
(cd middleware && npx rstest run src/ci-shape.test.ts)
export EMU_DOWNLOADS="${EMU_DOWNLOADS:-$(for d in "$HOME"/.local/share/a11ign/replay-bundles/*/; do if grep -q release-2026.3.2 "$d/bundle.json" && test -d "$d/nvda-src/source/mathPres"; then echo "$d"; break; fi; done)}"
python3 -B -m unittest discover -v -s middleware/benchmark -t middleware/benchmark -p 'test_compare.py'
```
