# A11-756: the 0.1.0 release candidate carries the latest measured figures

The npm page (`middleware/README.md`) and the lead changeset now name the table's source (the exam of 2026-12-17) and state the later exam's figures beside it (Linux 92.8% on 22 fresh pages, macOS 79.8% / 82.6% on 20). Two pending changesets are reworded for an outside reader. The development figures 97.5% / 97.7% appear nowhere published. Nothing is published, tagged or announced.

Acceptance:
```bash
set -euo pipefail
grep -qF '92.8% on 22 fresh pages' middleware/README.md
grep -qF '92.8% on 22 fresh pages' .changeset/0-1-0-release-candidate.md
! grep -rnE '97\.5%|97\.7%' middleware/README.md .changeset middleware/supported-versions.json
! grep -qF 'the latest measurement' middleware/README.md
grep -qx '"@a11ign/foresay": minor' .changeset/0-1-0-release-candidate.md
grep -qF 'Placeholder until the final exam round reports' .changeset/0-1-0-release-candidate.md
! grep -nE 'A11-[0-9]+|\bfleet\b|[Tt]he owner|% bar|class bar|page bar|results/|\bround (one|two|three|four)\b|production exam|[0-9]+(\.[0-9]+)?%|stays private|nothing is published|"private": true|AE_RECORD|replay\.py|round\.py|`transcripts`|pull request|spike|Dependabot|pins\.env|dry run|capture protocol' \
  $(ls .changeset/*.md | grep -v '/0-1-0-release-candidate\.md$')
grep -q '"private": true' middleware/package.json
tmp=$(mktemp -d); git archive HEAD | tar -x -C "$tmp"
( cd "$tmp" && git init -q && git add -A && git -c user.name=t -c user.email=t@invalid commit -qm scratch \
  && pnpm install --frozen-lockfile --silent && pnpm exec changeset version >/dev/null \
  && grep -q '"version": "0.1.0"' middleware/package.json \
  && grep -q '^## 0.1.0' middleware/CHANGELOG.md \
  && ! grep -nE 'A11-[0-9]+|\bfleet\b|results/|% bar|stays private|nothing is published' middleware/CHANGELOG.md )
rm -rf "${tmp:?}"
```
