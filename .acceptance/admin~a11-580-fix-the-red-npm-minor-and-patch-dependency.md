Closes A11-580

Takes Dependabot's `npm-minor-and-patch` group (#59: `@a11ign/toolchain` 0.17.0, `@playwright/test` 1.65.2, `@rslib/core` 1.1.1, `globals` 17.15.0) with what toolchain 0.17.0 needs to pass: `dependabot-auto.yml` regenerated onto `workflow_run`, both Octo STS policies rewritten to match, and the `dependabot-auto.yml` exemption removed from the `pull_request_target` guard.

`--root ..` and not `--root .`: `pnpm --dir middleware exec` runs inside `middleware/`, so `..` is the repository root (what `ci.yml` passes).

Acceptance:

```bash
pnpm --dir middleware install --frozen-lockfile
# the step that was red: the two generated files are the generator's output, and both policies name workflow_run, main's ref and (approve) dependabot[bot]'s pins
pnpm --dir middleware exec dependabot-config --check --root ..
# the guard: no workflow declares pull_request_target, the generated dependabot-auto.yml included
pnpm --dir middleware exec rstest run src/ci-shape.test.ts
# the rest of the `middleware` job
pnpm --dir middleware run build
pnpm --dir middleware run lint
pnpm --dir middleware run typecheck
pnpm --dir middleware test
```
