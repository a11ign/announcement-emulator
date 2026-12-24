# The gate runs the checks it used to skip

Three checks were quietly not run, or could not fail:

- `runtime-nvda` also runs the agreement tests that need NVDA's source, and fails if one is skipped (A11-909).
- `sample-suite` also runs the projects `contexts`, `misses`, `site-isolation` and `fields`. The projects that stay out are named in `ci-shape.test.ts` with the reason, and a new project that is in neither list fails that test (A11-921).
- `replay_pass.py diff-records` compares the records of two `replay.py --out` files. It compared the names of the two keys, so any two files were equal (A11-841).

The command needs Python and the middleware's own packages. Whether the four projects and the agreement tests pass on GitHub's Linux runner is shown by the `sample-suite` and `runtime-nvda` jobs of this pull request.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py' && cd middleware && pnpm install --frozen-lockfile && pnpm exec rstest run src/ci-shape.test.ts
```
