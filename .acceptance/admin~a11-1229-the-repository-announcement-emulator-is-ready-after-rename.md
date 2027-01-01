# Dependabot's two trust policies name the repository `foresay` (A11-1229, step 2 of 2)

`.github/chainguard/dependabot-approve.sts.yaml` and `dependabot-guard.sts.yaml` name `a11ign/foresay`. **It merges after the repository is renamed, by step 8 of `docs/rename-to-foresay/runbook.md`, never before:** until then `hold:after-rename` keeps it from being armed.

Acceptance:

```bash
(cd middleware && pnpm exec dependabot-config --check --root ..)
test "$(grep -l 'a11ign@320310787/foresay@1423581964' .github/chainguard/dependabot-approve.sts.yaml .github/chainguard/dependabot-guard.sts.yaml | wc -l)" = 2 && ! grep -n announcement-emulator .github/chainguard/dependabot-approve.sts.yaml .github/chainguard/dependabot-guard.sts.yaml
```
