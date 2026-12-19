# A11-716: the 0.1.0 release notes for an outside reader

The pending changesets of `@a11ign/foresay` no longer carry ticket numbers, the team's internal words, superseded agreement figures or "nothing is published" into the 0.1.0 notes. Eleven measurement and diagnostics entries are merged into two, twelve are reworded in place, and the lead's last sentence no longer points at figures in other entries.

Acceptance:
```bash
set -euo pipefail
! grep -nE 'A11-[0-9]+|\bfleet\b|[Tt]he owner|% bar|class bar|page bar|results/|\bround (one|two|three|four)\b|production exam|[0-9]+(\.[0-9]+)?%|stays private|nothing is published|"private": true|AE_RECORD|replay\.py|round\.py|`transcripts`|pull request|spike|Dependabot|pins\.env|dry run|capture protocol' \
  $(ls .changeset/*.md | grep -v '/0-1-0-release-candidate\.md$')
test -f .changeset/measured-agreement-for-playwright-1-65-and-1-66.md
test -f .changeset/foresay-s-own-diagnostics.md
for f in agreement-round-two-figures agreement-round-three-figures round-four-agreement-figures production-exam-agreement-figures production-exam-2-agreement-figures production-exam-3-agreement-figures lists-read-while-a-control-was-pressed-open a-recording-replays-as-the-run-made-it a-refused-event-is-dated-by-the-pages-clock units-table-diagnostics a-frame-that-takes-the-focus; do test ! -e ".changeset/$f.md"; done
grep -qx '"@a11ign/foresay": minor' .changeset/0-1-0-release-candidate.md
grep -qF 'Placeholder until the final exam round reports' .changeset/0-1-0-release-candidate.md
! grep -qF 'superseded by the figures here' .changeset/0-1-0-release-candidate.md
tmp=$(mktemp -d); git archive HEAD | tar -x -C "$tmp"
( cd "$tmp" && git init -q && git add -A && git -c user.name=t -c user.email=t@invalid commit -qm scratch \
  && pnpm install --frozen-lockfile --silent && pnpm exec changeset version >/dev/null \
  && grep -q '"version": "0.1.0"' middleware/package.json \
  && ! grep -nE 'A11-[0-9]+|\bfleet\b|results/|% bar|stays private|nothing is published' middleware/CHANGELOG.md )
rm -rf "${tmp:?}"
```
