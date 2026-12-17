# A11-644: Foresay takes the window size as an input, and the development set is read at the fleet's 1920x1080

`withAnnouncements(config, { viewport })` and `foresay test --viewport <W>x<H>|none` set the window of a Chromium project that has none of its own. The default is the fleet's recorded viewport, 1920 x 1009. A viewport a team wrote down (project, config, device, `null`) is never changed. The harness reads each page's viewport from its fleet records, and the 65 frozen pages, captured again at the fleet's 1920x1080 window, are read beside the old figure in `middleware/results/frozen-pages-1920x1080/README.md`.

Acceptance:
```bash
pnpm -C middleware install --frozen-lockfile
pnpm -C middleware run typecheck
pnpm -C middleware exec rstest run src/viewport.test.ts src/config.test.ts src/wrapper.test.ts src/cli.test.ts src/user-docs.test.ts
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
grep -q '^| 160.0.8195.19 | 1920x1080 (this folder)' middleware/results/frozen-pages-1920x1080/README.md
grep -q '^| 160.0.8195.19 | 1008 x 729 | dev-loop pass 23' middleware/results/frozen-pages-1920x1080/README.md
grep -qx 'results/frozen-pages-1920x1080' middleware/results/dev-loop/rounds.txt
python3 middleware/agreement/round2_records.py unpack middleware/results/frozen-pages-1920x1080 "$(mktemp -d)"
python3 middleware/agreement/frozen_pages.py refuse-address middleware/results/frozen-pages-1920x1080 192.168.1.108
```
