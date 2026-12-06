Refs A11-536 (step 9 of 12: announcement-emulator's `auto-arm.yml`)

`.github/workflows/auto-arm.yml` no longer triggers on `pull_request_target`, which GitHub refuses to start on a public repository by default. A non-minting `relay` job on `pull_request` and `pull_request_review` dispatches `main`'s copy with `workflow_dispatch`, and only `main`'s copy mints (agent-org #2162's pattern, as toolchain #76 and documents #48 ported it). The sweep `arm` keeps its job and runs only on a `push` to `main` and on a dispatch that names no pull request. `.github/chainguard/auto-arm.sts.yaml` admits only the subject `ref:refs/heads/main` and the events `push` and `workflow_dispatch`. `middleware/src/ci-shape.test.ts` pins all of it, and refuses any workflow in this repository that declares `pull_request_target`, except the generated `dependabot-auto.yml` (A11-534's, until it regenerates).

Acceptance:

```bash
pnpm --dir middleware install --frozen-lockfile
# the policy, the workflow's `if:` expressions evaluated event by event, the guard that refuses the trigger, and the two workflow-shape tests that auto-arm.yml's new pull_request trigger touches
pnpm --dir middleware exec rstest run src/ci-shape.test.ts
# the repository's own checks
pnpm --dir middleware run typecheck
pnpm --dir middleware run lint
pnpm --dir middleware test
# no workflow declares the trigger except the generated dependabot-auto.yml (this prints only that file)
for f in .github/workflows/*.y*ml; do grep -qE '^[[:space:]]*pull_request_target:' "$f" && echo "$f"; done; true
```
