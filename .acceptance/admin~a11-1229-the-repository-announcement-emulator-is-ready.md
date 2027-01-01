# The owner's runbook for renaming the repository to `foresay` (A11-1229, step 2 of 2)

`docs/rename-to-foresay/runbook.md` gives the order of the rename, one command for each step, how each is checked and how to go back. Nothing is renamed.

Acceptance:

```bash
f=docs/rename-to-foresay/runbook.md
test "$(grep -c '^### [1-9]\. ' $f)" = 9 && test "$(grep -cF '* **Passes:**' $f)" = 9 && test "$(grep -cF '* **Back:**' $f)" = 9
test "$(grep -cF 'Never create the old name again' $f)" = 2 && ! grep -n HELD $f docs/rename-to-foresay/uses.md
node --test middleware/src/ci-shape.test.ts
```
