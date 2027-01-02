# Foresay's repository is named by its new name (A11-1270, step 4 of 4)

The package's `repository`, the service's clone address, the commands in the docs and the auto-arm trust policy name `a11ign/foresay`. What the search still finds is history.

Acceptance:

```bash
pnpm --dir middleware exec rstest run src/ci-shape.test.ts src/install.test.ts src/end-stale-runs.test.ts
pnpm --dir foresay-playwright exec rstest run src/core-boundary.test.ts
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_frozen_pages_service.py -k ServiceSource
sh -n middleware/agreement/frozen_pages.sh
bash -c "! git grep -I -l 'a11ign/announcement-emulator' -- ':!middleware/results' ':!.acceptance' ':!docs/rename-to-foresay' ':!.changeset/name-and-licence-foresay.md' ':!docs/playwright-middleware-spike.md' ':!docs/release-decisions.md' ':!middleware/docs/release-candidate-0.1.0.md' ':!middleware/src/rerun-no-runner.fixtures.json'"
```
