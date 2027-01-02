# 18174's advert is a row the capture cannot settle (A11-1283, step 3 of 5)

The plan's stop rule: the scripts had already been given when the page asked for its advert, so the order of the file queue is not changed. Only the findings are written down; the measurements need the saved page, which stays on its host.

Acceptance:

```bash
grep -n '## 18174, links 47, 87, 88 (step 3: the capture cannot settle it, no change)' middleware/results/dev-loop/a11-1283/causes.md
git diff --quiet origin/main...HEAD -- middleware/sample-suite middleware/runtime
```
