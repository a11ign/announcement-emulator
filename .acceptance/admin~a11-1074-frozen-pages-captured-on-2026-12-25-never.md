# A11-1074: why the pages of 2026-12-25 did not load, and why 18657 showed 7 headings

The answers are in `middleware/results/dev-loop/a11-1074/closing.md`. `run_probe.sh`, beside it, serves the saved page of 18657 on loopback, runs `draw_probe.mjs` against it and stops the server.
It **needs the agents host**, which holds the saved page (`~/.local/share/a11ign/production-exam-5`, read only here) and the headless shell of Playwright's build 1259. It takes under two minutes.

Acceptance:

```bash
bash middleware/results/dev-loop/a11-1074/run_probe.sh
```
