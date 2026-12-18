# A11-683: the page behind a modal dialog open at the first read is not built; the fleet's NVDA reads only the dialog

Documentation only, no change to the runtime: the answer is recorded in `middleware/results/round-2-causes/` and A11-606's write-up points to it.

Acceptance:
```bash
gh api repos/a11ign/control/contents/deploy-pins.json -H 'Accept: application/vnd.github.raw' | python3 -c 'import json,sys; d=json.load(sys.stdin); assert (d["nvda"]["version"], d["edge"]["version"])==("2026.1.1","156.0.4314.42"); print("pins ok")'
(cd middleware/runtime && python3 -m unittest test_modal_at_load test_empty_load_sweep -v 2>&1 | tail -3)
test -f middleware/results/round-2-causes/a11-683-page-behind-a-modal.md
grep -q a11-683-page-behind-a-modal middleware/results/round-2-causes/a11-606-empty-load-sweep.md
```
