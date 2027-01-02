# Foresay SDK quick start

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

**Everything Foresay reports is a prediction. It is advisory and never evidence** of what NVDA says.

`@a11ign/foresay/core` is Foresay with no test runner. It imports nothing of Playwright, its types included. For Playwright tests, [the add-on](playwright.md) is the shorter way, and [moving to it](migration.md) says which versions work together. What you need installed (Node, the runtime) is in the [README](../README.md).

- [A browser of Foresay's own](#a-browser-of-foresays-own)
- [A browser you launch](#a-browser-you-launch)
- [A browser that is open already](#a-browser-that-is-open-already)
- [Events](#events)
- [Readiness](#readiness)
- [Drain and close](#drain-and-close)
- [Who owns what](#who-owns-what)
- [Limits](#limits)

## A browser of Foresay's own

```ts
import { foresay } from "@a11ign/foresay/core";

const session = await foresay.launch({ executablePath: "/path/to/chrome" });
try {
  session.on("speech", (event) => console.log(event.text));
  await session.navigate("https://example.com");
  // Use the page for as long as you like.
  await session.drain();
} finally {
  await session.close();
}
```

`launch` starts Chrome, Chromium or Edge, given as `executablePath` or in `FORESAY_BROWSER`, with a window unless `headless: true`. It navigates nowhere: it resolves with one blank page that is already listened on, so a listener you add next hears the first announcement. The browser's sandbox is on. Where it cannot make one, the launch fails with `browser-sandbox`; `sandbox: false` is for pages you trust.

Without a window, pages are laid out at the size the agreement is measured at. With one, they have the window's size, unless you give `viewport`.

`session.navigate` and `session.openPage` work on pages Foresay opened. A page that a page opens is heard, and is not Foresay's to navigate (`not-managed`).

## A browser you launch

```ts
import { foresay } from "@a11ign/foresay/core";
import { chromium } from "@playwright/test";

const session = await foresay.expectBrowser();
session.on("speech", (event) => console.log(event.text));

const browser = await chromium.launch({ args: session.launchArgs });
await session.ready.browser;
const page = await browser.newPage();
await page.goto("https://example.com");

await session.drain();
await session.close();      // the browser goes on
await browser.close();
```

`expectBrowser` resolves once the engine has booted. Launch the browser with `session.launchArgs`: without them it is not found and nothing is heard. Wait for `ready.browser` before you open a page.

- A drain before any browser is reached has nothing to wait for, and answers complete. That `ready.browser` resolved is what says there was one.
- The `url` of a page is the address of the last thing heard on it: until then it is empty in `session.pages()`, and `null` in an event.
- The session opens and navigates nothing: use Playwright (`navigate` and `openPage` reject with `not-managed`).
- One session observes one browser at a time. A test worker makes one session and keeps it for all its tests: each context and page is heard, and a closed page leaves `session.pages()`.
- A browser may be closed and another launched with the same `launchArgs`. The session reaches it, emits a `status` event `browser-ready`, then a `session` event once it has a page, and goes on. Wait for that `browser-ready` before you open a page in the new browser: `ready.browser` is the first one's.
- The browser is found in the profile folder Playwright makes for it, under the temporary folder of the process that launches it. If that is another process with another temporary folder, give it as `profiles`. A browser with a folder of your own (`launchPersistentContext`) is not found, nor is one you connect to (`connect`, `connectOverCDP`).
- Foresay sets no window size here. For the size the agreement is measured at, pass `FLEET_VIEWPORT` as your context's `viewport`.

## A browser that is open already

```ts
import { foresay } from "@a11ign/foresay/core";

const session = await foresay.connect({ endpoint: "http://127.0.0.1:9222" });
for await (const event of session.events({ since: 0 })) {
  if (event.kind === "speech") console.log(event.text);
}
```

`connect` watches **one page** of a browser on this machine that was started with a debugging port, and resolves once that page is listened on. The page may already have been read from by then: `events({ since: 0 })` and `history()` give what came before your listener.

**A debugging port gives full control of the browser, its signed-in sites included, to any program on this machine.** Start a browser with one only for as long as you need it, with a profile folder of its own.

- The `endpoint` is `http://` or `ws://` on `127.0.0.1`, `[::1]` or `localhost`, with its port. There is no default and no port is scanned. No other host is taken, no redirect is followed and no proxy is used (`endpoint-not-local`, `endpoint-failed`).
- With one page open, it is the one watched. With several, `connect` rejects with `page-ambiguous`, and its `pages` lists each page's `id` and address, without query or fragment and without its title. Name one as `page`, by its `id` or by its whole address, query and fragment included, where only it has that one. With none, or no such page: `page-missing`.
- No other page is attached to or read. The browser's list of open pages is asked for once, to find yours.
- A window or tab that the page opens is not watched: a `gap` with the reason `window-opened` says that one was.
- A connection that is lost is made again, to the same browser and page only: a `gap` with the reason `reconnected` says that what happened in between was not heard. The page then has a new `id`.
- The session ends with `page-closed` when the page closes, and with `browser-closed` when the browser is gone or another one has its port.
- `navigate` and `openPage` reject with `not-managed`.

The `session` event's `limitations` says what is limited: the page's load was not heard, links visited before are not known, and each launch argument that Foresay starts its own browser with and yours was started without.

`close` takes Foresay's listener out of the page and leaves the browser, its profile and its tabs. A page that cannot run script at that moment (an open dialog, a busy page), or whose engine was killed, keeps an idle listener that reports to nobody until its next load; a browser that has stopped reading its connection keeps it until it reads again. Where Foresay can tell, it says so in an `error` event with `where: "detach"`. Foresay never answers your dialog.

## Events

`session.on(kind, listener)` calls you as events come and returns what stops it. `session.events()` is an async iterator over all of them, and `session.history()` is what is kept.

| kind | |
|---|---|
| `session` | Where the predictions come from: package and engine, NVDA release, browser build, launch arguments, the agreement line |
| `status` | `engine-ready`, `browser-ready`, `page-ready`, `browser-reached`, and `closed` with its reason |
| `speech` | `text`, `utterances` and the `cause` |
| `list` | The headings, links, form fields and other lists of a page |
| `flag` | Something that looks wrong, such as a focused control with no name |
| `observation` | What the page did that is no speech |
| `gap` | What is missing: an event lost, a list skipped or failed, events dropped from a full queue, the engine gone, a window that is not watched, a connection that was lost |
| `error` | What went wrong, and where |

Every event has `v` (the schema version, 1), `session`, `seq` (from 1, with no holes: the order of delivery), `t` (epoch milliseconds) with its `clock`, `page`, `prediction` (`predicted` or `none`) and `browser`. `t` can go back, because a late event keeps its own time; it says so with `late: true`. The field `source` is the engine's own record. Its shape is not stable.

To read events back from a file or another process, use `parseEvent`. It keeps fields it does not know, marks a kind it does not know `unknown`, and refuses a higher `v` with `unsupported-schema`.

## Readiness

A start has three stages, each with its own time limit and error: the engine has booted (`engine-timeout`), the browser is reached and is this session's (`browser-timeout`), a page is listened on (`page-timeout`). `session.ready.engine`, `.browser` and `.page` are their promises.

`launch` resolves only when all three are reached, and a failure or a cancelled `signal` leaves no process and no profile. With `expectBrowser`, a browser that does not come in time ends the session. A page that does not come in time ends only the wait: the session goes on and reports a page when one opens.

## Drain and close

`await session.drain()` waits for everything the browser had told the engine when you asked, the lists then waiting and the flags. It promises nothing about what the page does later. It answers `{ complete, incomplete, counts }`, where `incomplete` names each reason: `timeout`, `engine-exited`, `lost-events`, `sweeps-skipped`, `sweeps-failed`. Where the engine answered, `source` holds its own totals since it started, unchanged; like an event's `source`, their shape is not stable. You can drain as often as you like: each answers for what is new.

`close` ends the iterators, then the engine, then the browser and its profile if Foresay made them. It is safe to call twice, or during a drain. It does not drain first.

A session is not restarted. If the engine dies, the session ends with an `error` and a `gap`. If a browser of Foresay's own closes, it ends with `browser-closed`.

## Who owns what

`session.owns` says it: `{ browser, profile }`. With `launch` both are true, and `close` ends the browser and removes its profile. With `expectBrowser` and `connect` both are false, and the browser is yours.

## Limits

| option | default | |
|---|---|---|
| `limits.history` | 1000 | Events `history` keeps |
| `limits.queue` | 10000 | Events an iterator holds for a consumer that has not taken them. The oldest go first, and the consumer gets one `gap` with their count and range of `seq` |
| `timeouts.engine`, `.browser`, `.page`, `.navigate` | 30 s | |
| `timeouts.drain` | 60 s | |
| `timeouts.close` | 5 s | For each process, before it is killed |

A time limit of `Infinity` is no limit.

Listeners are called at once and queue nothing. `sweeps: false` leaves the lists out. NVDA's speech in Chromium is the only thing predicted: no other screen reader and no other browser.
