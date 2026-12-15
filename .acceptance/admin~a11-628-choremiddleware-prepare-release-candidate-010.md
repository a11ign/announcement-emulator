# A11-628: release candidate 0.1.0 (preview), prepared and not published

A changeset bumps `@a11ign/foresay` to 0.1.0 (preview) with notes for an outside reader. The dry run's install check now runs the sample suite from the packed package on every platform, not only `install` and `doctor`. Nothing is published, tagged
or released, and `private` stays `true`. No fleet and no published package is needed. The sample suite against the real bundle runs in the `release-dry-run` check of the pull request; the block below needs no bundle.

Acceptance:
```bash
pnpm -C middleware install --frozen-lockfile
pnpm -C middleware test -- src/release-workflow.test.ts
node -e 'if (require("./middleware/package.json").private !== true) process.exit(1)'
grep -qx '"@a11ign/foresay": minor' .changeset/0-1-0-release-candidate.md
grep -qF 'Placeholder until the final exam round reports' .changeset/0-1-0-release-candidate.md
bash -c 'tags="$(git ls-remote --tags origin v0.1.0)" && test -z "$tags"'
bash -c 'published="$(npm view @a11ign/foresay versions 2>&1)"; test $? -ne 0 && grep -q E404 <<< "$published"'
```
