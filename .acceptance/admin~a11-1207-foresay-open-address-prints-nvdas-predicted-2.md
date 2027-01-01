# `foresay open <address>` prints predicted speech live (A11-1207, step 2 of 3)

The command is a consumer of the public session: it finds a browser, launches, prints each announcement (or, with `--jsonl`, each event), and on Ctrl+C or a closed browser drains and closes, leaving no process and no profile. `runtime/test_a11_1207_open.py` holds the same in a real browser with the runtime; the `runtime-browser` job runs it.

Acceptance:

```bash
node --test middleware/src/open/open.test.ts middleware/src/open/lines.test.ts middleware/src/open/watch.test.ts middleware/src/open/drive.test.ts middleware/src/open/stop.test.ts middleware/src/open/output.test.ts middleware/src/profile/profile.test.ts middleware/src/printable/printable.test.ts middleware/src/session/session.test.ts middleware/src/session/process.test.ts middleware/src/public-surface.test.ts
```
