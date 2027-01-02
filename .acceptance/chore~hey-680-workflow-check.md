Every job has a time limit, a red job ends the rest of its run, and `workflow-check` holds both. `@a11ign/toolchain` becomes `@hey-proxie/toolchain` (HEY-680).

Acceptance:

```bash
cd middleware && pnpm exec workflow-check --root ..
cd middleware && pnpm test
```
