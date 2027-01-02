# Foresay's repository is named by its new name (A11-1270, step 1 of 4)

The documents, scripts and tests of step 1 name `a11ign/foresay`. What the search still finds is history and the files of step 4.

Acceptance:

```bash
pnpm --dir middleware exec rstest run src/user-docs.test.ts src/install.test.ts src/nightly-report.test.ts src/dependabot-workspace.test.ts
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_macos_shards.py
python3 -B -m unittest discover -s middleware/bundle -t middleware/bundle -p test_bundle.py
git grep -I -l 'a11ign/announcement-emulator' -- ':!middleware/results' ':!.acceptance' ':!docs/rename-to-foresay'
```
