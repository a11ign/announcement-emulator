# A11-757: the candidate doc's dry-run sections are filled from main 5fcc684

`middleware/docs/release-candidate-0.1.0.md` now reports the dry run of `main` at `5fcc684` (holding #147 to #166): the local commands with their exit statuses, `release-dry-run.yml` run 50574229956, the bundles and sums, the packed package, and the notes. The block below reads the candidate from the doc, rebuilds it and compares. It needs `gh`, `pnpm`, `npm`, `node` and the network. Nothing is published, tagged or announced.

Acceptance:
```bash
set -euo pipefail
DOC=middleware/docs/release-candidate-0.1.0.md
SHA=$(sed -n 's/.*commit\/\([0-9a-f]\{40\}\).*/\1/p' "$DOC" | head -1); test -n "$SHA"
RUN=$(sed -n 's/.*actions\/runs\/\([0-9]*\)).*of `release-dry-run.yml` (a manual dispatch.*/\1/p' "$DOC" | head -1); test -n "$RUN"
# the candidate bullet and the dry-run section cite the same run
test "$(grep -o "actions/runs/$RUN)" "$DOC" | wc -l)" -ge 2
# the run the doc cites is of that commit, and ended as the doc says (success, no failed job reported)
got=$(gh run view "$RUN" -R a11ign/announcement-emulator --json headSha,conclusion,workflowName --jq '"\(.headSha) \(.conclusion) \(.workflowName)"')
test "$got" = "$SHA success release-dry-run"
# the candidate rebuilt: versioned, built, tested, packed
tmp=$(mktemp -d); git archive "$SHA" | tar -x -C "$tmp"
( cd "$tmp" && git init -q && git add -A && git -c user.name=t -c user.email=t@invalid commit -qm scratch \
  && pnpm install --frozen-lockfile --silent && pnpm exec changeset version >/dev/null \
  && cd middleware && pnpm install --frozen-lockfile --silent && pnpm run build >/dev/null && pnpm test >/dev/null \
  && npm pack --dry-run --json --ignore-scripts > "$tmp/pack.json" )
# the doc's npm-pack-dry-run block is that listing, line for line, and its size and entry count are the doc's
node -e 'const p=JSON.parse(require("fs").readFileSync(process.argv[1]))[0];for(const f of p.files)console.log(f.size+" "+f.path);console.error(p.size+" "+p.entryCount)' "$tmp/pack.json" > "$tmp/want.txt" 2> "$tmp/sizes.txt"
# the lines of the fenced block that follows the marker
awk '/<!-- npm-pack-dry-run -->/{g=1;next} g&&/^```$/{c++; if(c==2)exit; next} g&&c==1{print}' "$DOC" > "$tmp/doc.txt"
diff "$tmp/want.txt" "$tmp/doc.txt"
read -r size entries < "$tmp/sizes.txt"
grep -qF "$size bytes" "$DOC"; grep -qF "$entries entries" "$DOC"
# nothing was published or tagged
grep -q '"private": true' middleware/package.json
! npm view @a11ign/foresay version 2>/dev/null | grep -q '^0\.1\.0$'
! git ls-remote --tags origin | grep -q 'foresay@\|v0\.1\.0'
test "$(grep -c '^- \[ \] \*\*Chairman' "$DOC")" = 6
rm -rf "${tmp:?}"
```
