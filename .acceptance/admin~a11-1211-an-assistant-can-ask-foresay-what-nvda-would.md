# A11-1211, step 1 of 3: an assistant can ask Foresay what NVDA would say, over MCP

Stand-in sessions and an install from the packed package in a temporary folder. The run in a real browser (`middleware/runtime/test_a11_1211_mcp.py`) needs a bundle's full layout and a Chromium, so it is CI's `runtime-browser` job, and is reported in the pull request.

Acceptance:

```bash
env -C middleware node_modules/.bin/rstest run src/mcp
env -C middleware node_modules/.bin/rstest run src/core-package src/public-surface src/user-docs
```
