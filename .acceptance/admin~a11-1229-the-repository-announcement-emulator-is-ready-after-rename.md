# Dependabot's two trust policies name the repository `foresay` (A11-1229, step 2 of 2)

`.github/chainguard/dependabot-approve.sts.yaml` and `dependabot-guard.sts.yaml` name `a11ign/foresay`. **It merges after the repository is renamed, by step 8 of `docs/rename-to-foresay/runbook.md`, never before:** until then `hold:after-rename` keeps it from being armed.

Acceptance:

```bash
pnpm --dir middleware exec dependabot-config --check --root ..
node -e 'const fs=require("fs"),a=require("assert");for(const f of ["approve","guard"]){const s=fs.readFileSync(".github/chainguard/dependabot-"+f+".sts.yaml","utf8");a.match(s,/a11ign@320310787\/foresay@1423581964/);a.match(s,/job_workflow_ref: a11ign\/foresay\//);a.doesNotMatch(s,/announcement-emulator/)}'
```
