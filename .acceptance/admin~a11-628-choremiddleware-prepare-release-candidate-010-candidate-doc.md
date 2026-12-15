# A11-628: the release candidate doc of 0.1.0 (preview)

`middleware/docs/release-candidate-0.1.0.md` records the candidate's commit, its green dry run on all three platforms, the files and the packed package, the notes, and the steps that are the chairman's alone. A sentence of `middleware/docs/maintainers.md` gains the step npm
requires before a trusted publisher can be set up. Nothing is published, tagged or released, and `private` stays `true`. No fleet and no published package is needed.

Acceptance:
```bash
grep -qF 'actions/runs/49672103948' middleware/docs/release-candidate-0.1.0.md
bash -c 'test "$(gh run view 49672103948 --repo a11ign/announcement-emulator --json conclusion,headSha -q ".conclusion + \" \" + .headSha[0:7]")" = "success 6b8273c"'
bash -c 'test "$(grep -c "^- \[ \] \*\*Chairman" middleware/docs/release-candidate-0.1.0.md)" = 6'
node -e 'if (require("./middleware/package.json").private !== true) process.exit(1)'
bash -c 'tags="$(git ls-remote --tags origin v0.1.0)" && test -z "$tags"'
bash -c 'published="$(npm view @a11ign/foresay versions 2>&1)"; test $? -ne 0 && grep -q E404 <<< "$published"'
```
