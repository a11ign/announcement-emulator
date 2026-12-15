# A11-628: release candidate 0.1.0 (preview), prepared and not published

A changeset bumps `@a11ign/foresay` to 0.1.0 (preview) with notes for an outside reader. The dry run's install check now runs the sample suite from the packed package on every platform, not only `install` and `doctor`. Nothing is published, tagged
or released, and `private` stays `true`. No fleet and no published package is needed. The sample suite against the real bundle runs in the `release-dry-run` check of the pull request; the block below needs no bundle.

Acceptance:
```bash
set -eu
cd middleware
pnpm install --frozen-lockfile
node --test src/release-workflow.test.ts
test "$(node -p 'require("./package.json").private')" = true
grep -qx '"@a11ign/foresay": minor' ../.changeset/0-1-0-release-candidate.md
grep -qF 'Placeholder until the final exam round reports' ../.changeset/0-1-0-release-candidate.md
tags="$(git ls-remote --tags origin v0.1.0)"; test -z "$tags"
if published="$(npm view @a11ign/foresay versions 2>&1)"; then echo "@a11ign/foresay is on npm: $published"; exit 1; fi
echo "$published" | grep -q E404
```
