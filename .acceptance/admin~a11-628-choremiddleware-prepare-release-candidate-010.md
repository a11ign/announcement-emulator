# A11-628: release candidate 0.1.0 (preview), step 2: the candidate, prepared and not published

The candidate's notes and the install check merged in step 1. This step corrects the comments of `release-dry-run.yml`, which still described an install without the sample suite, and adds the candidate doc from a green dry run.
Nothing is published, tagged or released, and `private` stays `true`. No fleet and no published package is needed.

Acceptance:
```bash
pnpm -C middleware install --frozen-lockfile
pnpm -C middleware test -- src/release-workflow.test.ts
node -e 'if (require("./middleware/package.json").private !== true) process.exit(1)'
bash -c 'tags="$(git ls-remote --tags origin v0.1.0)" && test -z "$tags"'
bash -c 'published="$(npm view @a11ign/foresay versions 2>&1)"; test $? -ne 0 && grep -q E404 <<< "$published"'
```
