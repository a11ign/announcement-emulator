# Milestone 2: `foresay open` with no Playwright (A11-1207)

[decision.md](decision.md) is the decision, [map.md](map.md) the dependency map. The user's page is [middleware/docs/standalone.md](../../middleware/docs/standalone.md).

## Checklist

- [x] Step 1: find an installed browser; `doctor` names a missing browser, an unsupported build and a missing runtime.
- [x] Step 2: `foresay open`, with lines or `--jsonl`; nothing left after Ctrl+C, a closed browser or a failed start.
- [x] Step 3: the packed package with no Playwright, held by the gate (job `core-only`); `@playwright/test` is an optional peer.

## Dependencies

```
foresay open, install, doctor  ->  @a11ign/foresay/core  ->  JSON lines  ->  engine (the runtime bundle, GPL)
foresay test, withAnnouncements  ->  @playwright/test (optional peer, the team's own)
```

## Changed packages

`@a11ign/foresay` only. Nothing is published, and it stays `private`.

## Reproduce

On Linux, from the repository:

```bash
(cd middleware && pnpm install --frozen-lockfile)
middleware/bundle/build.sh linux-x64 "$HOME/foresay-bundle"
middleware/core-check/core-check.sh "$HOME/foresay-bundle" "$HOME/core-check.log"
```

`CORE_CHECK_BROWSER` names a browser that is not installed where Foresay looks, and `CORE_CHECK_SANDBOX=off` is for one with no sandbox. The temporary folder's path must be short: Chromium refuses a long one.

## What was run, and on what

- `core-check.sh` on Linux x64, with a lean bundle built from this tree and Playwright's Chrome for Testing 161.0.8219.4 named by `FORESAY_BROWSER`, headless, with no sandbox. A real browser and the real runtime. The keys were pressed by a DevTools client: **no person pressed a key**.
- In CI, the job `core-only` runs it with the runner image's Chrome, which Foresay finds by itself, with its sandbox.
- `runtime/test_a11_1207_open.py` (step 2) holds the endings (signals, closed browser, killed command, failed starts) in a real browser.
- **Not run:** macOS, Windows, Linux arm64, a browser with a window.

## Figures

Medians of 5 runs of `core-check.sh` (ranges in brackets), Linux x64, 16 cores under a load of 18 to 24 from other work, Chrome 161 headless, the test site.

| Figure | After |
|---|---|
| Start of the command to its first event | 4.6 s (1.7 to 4.7) |
| Start of the command to the first predicted speech | 5.2 s (1.9 to 5.2) |
| Memory at rest, the command, the browser and the engine (PSS) | 521 MiB (408 to 523) |
| Ctrl+C to exit | 0.9 s (0.6 to 1.0) |

There is no "before" for the command: it did not exist. The nearest is [milestone 1](milestone-1.md)'s probe of the engine and a browser (first prediction 0.9 and 1.7 s, drain 0.25 s, the engine alone 152 MiB), which starts them side by side and is not the same measure.

## Compatibility exceptions

- `@playwright/test` is no longer installed by `npm i @a11ign/foresay`. A project that relied on that installs it itself; `foresay test` says how.
- The package root (`@a11ign/foresay`) still names Playwright's types, so a TypeScript project with no Playwright imports `@a11ign/foresay/core`. The root is moved by A11-1208.

## Open

- Attaching to an open browser (A11-1209), recordings (A11-1210), MCP (A11-1211) and the Playwright add-on (A11-1208).

## Rollback

Revert the step's pull request: step 3 puts the required peer back and removes the job; steps 2 and 1 remove the command and the browser lookup. No data and no cache layout changed.
