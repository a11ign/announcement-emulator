# A Foresay session owns its browser through a pipe, and the engine observes it through the port

Status: accepted for A11-1206 to A11-1211, and not yet built. The dependency map is [map.md](map.md), the checklist [milestone-1.md](milestone-1.md).

## Context

Foresay must open a website with no test runner installed, and the engine must observe that browser exactly as it observes a Playwright worker's.

## Decision

`@a11ign/foresay` starts Chromium itself with `--remote-debugging-pipe` and `--remote-debugging-port=0`: Node controls the browser over the pipe, and the engine reads it over the port after proving a per-launch mark. A session, not a test, is the unit of execution, and a test window is metadata that an integration adds.

## Considered options

- **`playwright-core` as the launcher.** Ruled out by the assignment: core would depend on Playwright under another name.
- **Control through the engine's connection.** The GPL engine would then navigate and close browsers for the Apache package, and an engine that died would leave a browser nobody owns.
- **A WebSocket client in Node.** Node 20 has no stable one built in, so core would gain a dependency for what the pipe gives.

## Consequences

- When Node dies, the pipe closes and the browser ends by itself.
- Dependency direction: the Playwright add-on, the commands, reports and MCP depend on core; core depends on the engine's protocol; the engine depends on none of them.
- The process boundary stays (`docs/release-decisions.md`, licence option A): the Apache-2.0 package starts the GPL runtime and exchanges JSON lines with it, and copies no file out of the bundle.
- Rollback: the session is new code beside the reporter. Reverting its pull requests leaves the Playwright path as it was, until A11-1208 builds the reporter on it.

## Ownership

| What | Who makes it | Who ends it |
|---|---|---|
| Engine process | the session | the session |
| Browser and profile of `launch` | the session | the session |
| Browser and profile of `expectBrowser` | the caller | the caller |

## Compatibility

Nothing predicted changes: the engine's words, order, flags and lost counts for a Playwright run stay as they are, apart from times. Teams that use `withAnnouncements` see no change. Nothing is published, and every package stays `private`.

## Words

- **Session**: one engine process and one browser that it observes. Tests are not part of it.
- **Engine**: the Python runtime (`middleware/runtime/main.py`) that reads the browser and predicts the speech.
- **Managed page**: a page Foresay opened, which it may navigate and close.
- **Owned**: a browser or profile the session made, and so ends.
- **Recording**: one session kept in a file, opt-in and advisory.
- **Replay**: showing the predictions a recording holds, as they were made.
- **Recompute**: running the engine again over what a recording kept of what the engine was told. Speech alone cannot give it.
- **Gap**: something that happened and is not in the events: a lost event, a sweep not made, an event dropped from a full queue.
