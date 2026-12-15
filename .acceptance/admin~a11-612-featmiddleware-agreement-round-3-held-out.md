# A11-612: agreement round three, held-out agreement on fresh pages against the owner's 90% bar

`middleware/results/agreement-round-3/` holds the rule, the freeze, every fleet record scored against (an archive with a manifest), the readings and the figures, and its README says plainly whether the 90% bar and the 2% class bar are met. `supported-versions.json` lists the figures for Chromium 160 and 159 and keeps round two's under `earlier`. The round could not be measured with the gate as it was (every reading had a second passive run that recorded no unit); the owner's decision, in the ticket, opened `banner_state.require` for that and nothing else, and the README gives the figures with and without the pages it lists (`banner_state.second_without_unit`, `rates.json`'s `secondRunUnread`; `test_banner_state.py`, `test_round.py`).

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
# the freeze holds up to the last commit before the gate change (215b9b1) and, as the write-up says, no longer from it: round.py and banner_state.py moved (A11-612's decision)
(cd .. && python3 middleware/agreement/make_freeze.py check middleware/results/agreement-round-3/freeze.json --fleet "$out" --head 215b9b1)
if (cd .. && python3 middleware/agreement/make_freeze.py check middleware/results/agreement-round-3/freeze.json --head HEAD > /dev/null 2>&1); then echo "the freeze should name the gate change"; exit 1; fi
python3 agreement/round2_records.py causes results/agreement-round-3
python3 agreement/round2_records.py bars results/agreement-round-3
pnpm install --frozen-lockfile
pnpm run build
pnpm run typecheck
pnpm test
