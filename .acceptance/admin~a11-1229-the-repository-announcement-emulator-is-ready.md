# The arming policy takes both of the repository's names, and the list of uses (A11-1229, step 1 of 2)

`.github/chainguard/auto-arm.sts.yaml` admits `announcement-emulator` and `foresay`, so approved pull requests go on being armed across the rename. `docs/rename-to-foresay/uses.md` lists the uses of the old name and how each was tried. Nothing is renamed.

Acceptance:

```bash
node --test middleware/src/ci-shape.test.ts
test -f docs/rename-to-foresay/uses.md
```
