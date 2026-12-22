# A11-851: CI runs the runtime suite with NVDA's source

The `python` job of `ci.yml` has no NVDA source, so the runtime suite's tests that need it skipped there, and what broke them reached main unseen. The new `runtime-nvda` job builds the bundle's full layout and runs the suite against it, and `gate` needs it. The check that every recording has its records now needs no NVDA.

The first command needs NVDA's source and the emulator's virtualenv in the default `$EMU_DOWNLOADS` (`setup.sh`). The second runs the job's own test script with an empty `$EMU_DOWNLOADS`, which must fail. The third adds a recording with no records to a scratch copy, which must fail without NVDA.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
(cd middleware && pnpm install --frozen-lockfile && pnpm exec tsc --noEmit && pnpm exec eslint . && pnpm exec rstest run src/ci-shape src/release-workflow)
( set -eu
  repo="$(pwd)"; empty="$(mktemp -d)"
  script="$(cd middleware && node -e 'const {parse}=require("yaml");const ci=parse(require("fs").readFileSync("../.github/workflows/ci.yml","utf8"));process.stdout.write(ci.jobs["runtime-nvda"].steps.find(s=>s["working-directory"]).run)')"
  if (cd "$repo/middleware/runtime" && EMU_DOWNLOADS="${empty:?}" bash -e -c "$script" >"${empty:?}/log" 2>&1); then echo "the job passed without NVDA"; exit 1; fi
  grep "a test skipped for want of NVDA" "${empty:?}/log"
  rm -rf "${empty:?}" )
( set -eu
  copy="$(mktemp -d)"; git ls-files -z emu middleware/runtime q2 q3 pins.env | xargs -0 cp --parents -t "${copy:?}"
  cp "${copy:?}/middleware/runtime/fixtures/misses/devtools-focus-state.jsonl.gz" "${copy:?}/middleware/runtime/fixtures/misses/devtools-unrecorded.jsonl.gz"
  if EMU_DOWNLOADS="${copy:?}/none" python3 "${copy:?}/middleware/runtime/test_main.py" >"${copy:?}/log" 2>&1; then echo "a recording with no records passed"; exit 1; fi
  grep "devtools-unrecorded" "${copy:?}/log"
  rm -rf "${copy:?}" )
```
