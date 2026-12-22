# A11-847: the Measured agreement section is in a reader's words

The `### Measured agreement` section of the release notes said "the fleet's real NVDA announcements" and headed two columns "Fleet against itself" and "Fleet's Edge". It now says "real NVDA announcements, recorded with Microsoft Edge on Windows", heads the columns "Two NVDA readings agree on" and "Edge version", and has a sentence that explains the two. Two pending changesets that print in the same notes no longer say "fleet".

The block builds, lints, typechecks and tests the package, then runs the real command on a temporary copy of the tracked files.

Acceptance:
```bash
set -euo pipefail
pnpm install --frozen-lockfile
(cd middleware && pnpm run build && pnpm run lint && pnpm run typecheck && pnpm test)
copy="$(mktemp -d)"
git archive HEAD pins.env middleware/supported-versions.json middleware/results | tar -x -C "${copy:?}"
printf '# @a11ign/foresay\n\n## 0.1.0\n\n### Patch Changes\n\n- first\n' > "${copy:?}/middleware/CHANGELOG.md"
node middleware/src/release-notes.ts 0.1.0 --root "${copy:?}"
grep -qx '### Measured agreement' "${copy:?}/middleware/CHANGELOG.md"
grep -qF '| Chromium | Playwright | Tree source | Agreement | Units | Measured | Pages | Two NVDA readings agree on | Edge version |' "${copy:?}/middleware/CHANGELOG.md"
if grep -i fleet "${copy:?}/middleware/CHANGELOG.md"; then exit 1; fi
if grep -i fleet .changeset/*.md; then exit 1; fi
rm -rf "${copy:?}"
```
