# A11-584: agreement round two, the held-out figures on 25 new pages

`middleware/results/agreement-round-2/` holds the rule, the freeze, every fleet record scored against (an archive with a manifest), the readings and the figures; `supported-versions.json` lists them for Chromium 160 and 159.

The block runs the agreement tools' tests and the package's tests (`supported.test.ts` holds each listed figure to its `agreement.txt` and its held-out path), unpacks the committed fleet records and checks them against their manifest, and prints the miss causes from the committed files. It needs no fleet, no NVDA and no browser. That the six `agreement.txt` come out byte for byte from the records needs the passive runs' reports, which are not committed; it was checked before the push and is said in the pull request.

Acceptance:
```bash
set -eu
cd middleware
python3 -m unittest discover -s agreement -p 'test_*.py'
out="$(mktemp -d)"
python3 agreement/round2_records.py unpack results/agreement-round-2 "$out"
manifest="$PWD/results/agreement-round-2/fleet-records.sha256"
(cd "$out" && sha256sum -c --quiet "$manifest")
python3 agreement/round2_records.py causes results/agreement-round-2
pnpm install --frozen-lockfile
pnpm run build
pnpm run typecheck
pnpm test
```
