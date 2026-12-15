# A11-612: agreement round three, held-out agreement on fresh pages against the owner's 90% bar

`middleware/results/agreement-round-3/` holds the rule, the freeze, every fleet record scored against (an archive with a manifest), the readings and the figures, and its README says plainly whether the 90% bar and the 2% class bar are met. `supported-versions.json` lists the figures for Chromium 160 and 159 and keeps round two's under `earlier`.

The tooling this needed is tested: `select_round_pages.py --round/--quota/--most` (`test_select_round_pages.py`), `round2_records.py bars` (`test_round2_records.py`: a figure of 8996 of 10000 is under 90%, a class at 2% is not over it, a spread of exactly 2 points is within it, a missing second run is not met), `round.py fill_list` moving a replaced figure into `earlier` and dropping none (`test_round.py`, it fails on `main`), and the schema of `earlier` (`supported.test.ts`).

The block runs those tests, unpacks the committed fleet records and checks them against their manifest and against the freeze (every capture is after it), prints the miss groups and the bars from the committed files, and runs the package's checks. It needs no fleet, no NVDA and no browser. That the six `agreement.txt` come out byte for byte from the records and the passive runs' reports needs the reports, which are not committed (they hold third-party speech); it was checked before the push and is said in the pull request.

Acceptance:
```bash
set -eu
cd middleware
python3 -m unittest discover -s agreement -p 'test_*.py'
out="$(mktemp -d)"
python3 agreement/round2_records.py unpack results/agreement-round-3 "$out"
manifest="$PWD/results/agreement-round-3/fleet-records.sha256"
(cd "$out" && sha256sum -c --quiet "$manifest")
(cd .. && python3 middleware/agreement/make_freeze.py check middleware/results/agreement-round-3/freeze.json --fleet "$out" --head "$(git rev-parse HEAD)")
python3 agreement/round2_records.py causes results/agreement-round-3
python3 agreement/round2_records.py bars results/agreement-round-3
pnpm install --frozen-lockfile
pnpm run build
pnpm run typecheck
pnpm test
