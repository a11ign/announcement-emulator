# Milestone 4: attaching to a browser that is open already (A11-1209)

[decision.md](decision.md) is the decision, [map.md](map.md) the dependency map, [middleware/docs/attach.md](../../middleware/docs/attach.md) the user's page.

## Words

- **Attach**: watch one page of a browser that Foresay did not start, named by an endpoint on this machine and a page.
- **Detach**: end that, taking the listener out of the page and leaving the browser, its profile and its tabs.
- **Scope**: the one browser and one page an attached engine may read.

## Checklist

- [x] Step 1: the engine watches one page (`main.py --address --target`), and leaves it as it was.
- [x] Step 2: `foresay.connect`.
- [x] Step 3: `foresay attach`.

## Changed packages and what depends on what

`@a11ign/foresay` and its runtime changed; `@a11ign/foresay-playwright` did not. Nothing is published.

```
foresay attach ──> foresay.connect ──> endpoint (two HTTP questions, once)
                          │
                          └──> engine (main.py --address --target) ──> one page of the browser
```

## Check it

`<layout>` is a bundle's full layout (`middleware/bundle/build.sh linux-x64 <dir> --full-dir <layout> --layout-only`).

```bash
cd middleware && pnpm exec rstest run src/attach src/open src/session src/public-surface.test.ts src/user-docs.test.ts
cd runtime && EMU_DOWNLOADS=<layout> python3 -B -m unittest -v test_a11_1209_scoped test_a11_1209_connect test_a11_1209_attach
```

## What was run

On 2027-01-02, Linux x64, headless Chromium 161.0.8219.4.

- Real browser and runtime: the three modules above, and `test_a11_1207_open`, since `open` and `attach` share how a session is driven.
- The packed package, installed by npm in an empty folder, which brings no other package: the usage, a refused address, and five attaches to one local page.

## Figures

There is no "before": attaching is new. From the packed package, one local page with two frames, a sweep of its lists on, medians of 5 runs on one core of a shared machine.

| Figure | Median (range) |
|---|---|
| Command start to "attached" | 1.8 s (1.0 to 2.0) |
| Command start to the first lists | 3.9 s (2.8 to 4.2) |
| A Tab to its speech | 24 ms (20 to 83) |
| Memory, the command and its engine (PSS) | 139 MiB |
| Ctrl+C to exit, drain and detach | 0.6 s (0.5 to 0.8) |

## Exceptions

- A page that cannot run script at the detach (an open dialog, a busy page), or whose engine was itself killed, keeps an idle listener until its next load; a browser that has stopped reading its connection keeps it until it reads again.
- The browser's list of open pages is asked for once, to find the chosen one.

## Not run

macOS and Windows. Linux arm64. A browser with a window, and a branded Chrome or Edge.

## Rollback

Revert the three pull requests, newest first. Nothing else uses `attach` or `connect`, and a launched session behaves as before each of them.
