# A11-837: a macOS job that got no runner is rerun by itself

GitHub cancels a macOS job it has no runner for, and nothing reran it. `.github/workflows/rerun-no-runner.yml` runs `middleware/src/rerun-no-runner.ts` when a watched workflow completes and every 10 minutes, and reruns the failed jobs at once and then after 15, 30, 60, 60 and 60 minutes.

The first two commands need no GitHub access: the tests answer from recorded API responses. The third runs actionlint 1.7.12, which neither the host nor CI has, from a folder it removes.

Acceptance:

```bash
(cd middleware && pnpm install --frozen-lockfile && pnpm run typecheck && pnpm run lint)
(cd middleware && pnpm exec rstest run src/rerun-no-runner src/ci-shape)
( set -eu
  repo="$(pwd)"; dir="$(mktemp -d)"; base=https://github.com/rhysd/actionlint/releases/download/v1.7.12; tar=actionlint_1.7.12_linux_amd64.tar.gz
  cd "${dir:?}"
  curl -fsSLO "$base/$tar"; curl -fsSLO "$base/actionlint_1.7.12_checksums.txt"
  grep " $tar\$" actionlint_1.7.12_checksums.txt | sha256sum -c -
  tar -xzf "$tar" actionlint
  "${dir:?}/actionlint" "$repo/.github/workflows/rerun-no-runner.yml"
  cd "$repo"; rm -rf "${dir:?}" )
```
