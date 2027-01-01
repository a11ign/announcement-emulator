# Foresay launches a session of its own: events, drain and close (A11-1206, step 3 of 4)

`foresay.launch()` starts Chromium over a pipe and the engine that observes it, reports its events as schema version 1, drains, and closes leaving no process and no profile.

The first command uses a stand-in engine and browser. The second runs a real browser with NVDA and skips where the pinned NVDA's source is not in `EMU_DOWNLOADS`; the `runtime-browser` job of CI runs it.

Acceptance:

```bash
node --test middleware/src/session/session.test.ts middleware/src/session/events.test.ts middleware/src/session/core.test.ts middleware/src/session/process.test.ts
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p test_a11_1206_session.py
```
