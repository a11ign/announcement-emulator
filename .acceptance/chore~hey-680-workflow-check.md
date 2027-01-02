Every job has a time limit. In the two workflows that end in a `gate` (`ci.yml`) or wait for one result (`middleware-spike.yml`), a red job ends the rest of its run; the others have no such job, and the rule asks none of them. `workflow-check` holds both. `@a11ign/toolchain` becomes `@hey-proxie/toolchain` (HEY-680).

Acceptance:

```bash
cd middleware && pnpm exec workflow-check --root ..
cd middleware && pnpm test
```
