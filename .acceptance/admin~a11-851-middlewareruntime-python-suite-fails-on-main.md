# A11-851: CI runs the runtime suite with NVDA's source

The `python` job of `ci.yml` has no NVDA source, so the runtime suite's tests that need it skipped there, and what broke them reached main unseen. The new `runtime-nvda` job builds the bundle's full layout and runs the suite against it, and `gate` needs it. The check that every recording has its records now needs no NVDA.

The first command needs NVDA's source and the emulator's virtualenv in the default `$EMU_DOWNLOADS` (`setup.sh`). The last but one runs the job's own test script with an empty `$EMU_DOWNLOADS`, which must fail. The last adds a recording with no records to a scratch copy, which must fail without NVDA.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
pnpm --dir middleware install --frozen-lockfile
pnpm --dir middleware exec tsc --noEmit
pnpm --dir middleware exec eslint .
pnpm --dir middleware exec rstest run src/ci-shape src/release-workflow
bash -c 'set -eu; repo="$(pwd)"; d="$(mktemp -d)"; cd middleware; node -e "const y=require(\"yaml\");const f=require(\"fs\");const j=y.parse(f.readFileSync(\"../.github/workflows/ci.yml\",\"utf8\")).jobs[\"runtime-nvda\"];process.stdout.write(j.steps.find(s=>s[\"working-directory\"]).run)" >"${d:?}/job.sh"; cd "$repo/middleware/runtime"; if EMU_DOWNLOADS="${d:?}" bash -e "${d:?}/job.sh" >"${d:?}/log" 2>&1; then echo "the job passed without NVDA"; exit 1; fi; grep "a test skipped for want of NVDA" "${d:?}/log"; rm -rf "${d:?}"'
bash -c 'set -eu; d="$(mktemp -d)"; git ls-files -z emu middleware/runtime q2 q3 pins.env | xargs -0 cp --parents -t "${d:?}"; m="${d:?}/middleware/runtime/fixtures/misses"; cp "$m/devtools-focus-state.jsonl.gz" "$m/devtools-unrecorded.jsonl.gz"; if EMU_DOWNLOADS="${d:?}/none" python3 "${d:?}/middleware/runtime/test_main.py" >"${d:?}/log" 2>&1; then echo "a recording with no records passed"; exit 1; fi; grep devtools-unrecorded "${d:?}/log"; rm -rf "${d:?}"'
```
