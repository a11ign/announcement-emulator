# A11-626: round page selection lists final URLs and drops redirects that leave the page

`select_round_pages.py` resolves every candidate to its final address (from a fleet box with `--resolved`, or from the agents host without it), lists the final address under `url` and `address` (the nominated one under `candidate`), and drops a candidate whose final address is on another host or another page of its host, by the fleet's own same-page rule (`same_path` ports `samePath`). The output counts them in `redirects` and names `resolvedFrom`. `rule-template.md` says a URL-mismatch failure is not retried.

Round 4's six lost pages are in `fixtures/round-4-redirects.json` with the address the fleet's browser showed for each (the failed captures of fleet jobs `fj-20261215T190045Z-16f5b5` and `fj-20261215T194350Z-33c480`): `www.slate.com`, `www.time.com` and `www.duckduckgo.com` are kept at their apex addresses, and `www.aldi.us`, `www.llbean.com` and `www.eddiebauer.com` are dropped (`Redirects.test_round_fours_six_lost_pages_...`). It needs no fleet, no network and no browser.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_select_round_pages.py' -v 2>&1 | tail -40
python3 middleware/agreement/select_round_pages.py --help | grep -- --resolved
grep -q "is not retaken" middleware/agreement/rule-template.md
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
```
