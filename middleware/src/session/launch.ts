import { randomUUID } from "node:crypto";
import { once } from "node:events";

import type { Viewport } from "../viewport.types.ts";
import { Chromium } from "./chromium.ts";
import { bounded } from "./deadline.ts";
import { startEngine } from "./engine.ts";
import type { Engine, EngineOptions } from "./engine.types.ts";
import { ForesayError } from "./errors.ts";
import type { EngineFor, Found, Settings, Stage, Started } from "./launch.types.ts";
import { ManagedBrowser } from "./managed-browser.ts";
import { Pages } from "./pages.ts";
import { provenanceOf } from "./provenance.ts";
import { LiveSession } from "./session.ts";
import type { LaunchOptions, Session } from "./session.types.ts";
import { settingsOf } from "./settings.ts";
import { EventStream } from "./stream.ts";

const DONE = Promise.resolve();
/** A launched session is handed out once it has been through all three stages, so each is reached. */
const REACHED = Object.freeze({ engine: DONE, browser: DONE, page: DONE });

/**
 * Starts Chromium and the engine that observes it, as `options` say, and resolves with a session whose one blank page is already listened on: a listener added next
 * hears the first announcement. It navigates nowhere. A start that fails or is cancelled ends what it had started before it rejects.
 */
export async function launch(options: LaunchOptions = {}): Promise<Session> {
  const settings = settingsOf(options);
  const started = await start(settings);
  await readyOrClosed(started, settings);
  started.session.watch();
  return started.session;
}

/** Makes the parts of a session as `settings` say and starts its two processes. Nothing is waited for here. */
async function start(settings: Settings): Promise<Started> {
  const { executable, headless, sandbox, limits, timeouts } = settings;
  const id = randomUUID(), mark = randomUUID(), stream = new EventStream(id, limits);
  const chromium = new Chromium({ executable, mark, headless, sandbox });
  const pages = new Pages(chromium, settings.viewport);
  const reached = new EventTarget();
  const proven = once(reached, "proven");
  const onRecord = hearing(reached, (record) => session.record(record));
  const engine = await engineOf(settings, { mark, chromium, pages, onReady: telling(stream), onRecord });
  const session = new LiveSession({ id, engine, browser: new ManagedBrowser(chromium, pages, timeouts), ready: REACHED, stream, timeouts });
  return { session, engine, chromium, pages, stream, proven };
}

/** Tells on `stream` that the engine has booted. */
function telling(stream: EventStream): EngineOptions["onReady"] {
  return () => { stream.emit({ kind: "status", status: "engine-ready" }); };
}

/** Hands each record on to `tell`, and says on `reached` that the engine has proven its browser where a record does. */
function hearing(reached: EventTarget, tell: EngineOptions["onRecord"]): EngineOptions["onRecord"] {
  return (record) => {
    if (record.kind === "start" && record.what === "devtools") reached.dispatchEvent(new Event("proven"));
    tell(record);
  };
}

/** The engine of the browser that `wanted` names by its mark, telling of its records and of the pages it listens in, as `settings` say. */
async function engineOf(settings: Settings, wanted: EngineFor): Promise<Engine> {
  const { mark, chromium, pages, onReady, onRecord } = wanted;
  const onPage = (target: string, number: number) => pages.numbered(target, number);
  const browserArguments = ["--browser-mark", mark, "--profile", chromium.profile];
  try {
    return startEngine({ bundle: settings.bundle, sweeps: settings.sweeps, browserArgs: browserArguments, onReady, onRecord, onPage });
  } catch (error) {
    await chromium.close(settings.timeouts.close);
    throw new ForesayError("engine-failed", `the engine could not be started: ${String(error)}`, { cause: error });
  }
}

async function readyOrClosed(started: Started, settings: Settings): Promise<void> {
  try {
    await ready(started, settings);
  } catch (error) {
    await started.session.close();
    throw error;
  }
}

/** The three stages of the start of `started`, each reported as it is reached, and then where the session came from, within what `settings` give. */
async function ready(started: Started, settings: Settings): Promise<void> {
  const connected = attached(started);
  void Promise.allSettled([connected]);
  await booted(started, settings);
  const found = await observing(started, settings, connected);
  await listening(started, settings, found);
}

/** Learns the browser's build over the pipe of `started` and attaches to its pages; gives the first. */
async function attached(started: Started): Promise<Found> {
  const { product } = await started.chromium.send("Browser.getVersion");
  const build = String(product).split("/", 2)[1] ?? null;
  started.stream.browserIs(build);
  return { build, first: await started.pages.start() };
}

async function booted(started: Started, settings: Settings): Promise<void> {
  await reach(started, settings, { work: started.engine.ready, ms: settings.timeouts.engine, code: "engine-timeout", what: "the engine did not boot" });
}

async function observing(started: Started, settings: Settings, connected: Promise<Found>): Promise<Found> {
  const both = Promise.all([connected, started.proven]);
  const work = Promise.race([both, engineEnded(started)]);
  const [found] = await reach(started, settings, { work, ms: settings.timeouts.browser, code: "browser-timeout", what: "the engine did not reach the browser" });
  started.stream.emit({ kind: "status", status: "browser-ready" });
  return found;
}

async function listening(started: Started, settings: Settings, { build, first }: Found): Promise<void> {
  const { pages, stream, chromium } = started;
  const bound = { ms: settings.timeouts.page, code: "page-timeout" } as const;
  const page = await reach(started, settings, { ...bound, work: Promise.race([pages.listed(first), engineEnded(started)]), what: "the first page was not listened on" });
  const viewport = await reach(started, settings, { ...bound, work: viewportOf(started, settings, first), what: "the first page's size was not told" });
  stream.emit({ kind: "session", ...provenanceOf({ bundle: settings.bundle, flags: chromium.flags, build, viewport }) });
  stream.emit({ kind: "status", status: "page-ready", page: { id: page.id, url: page.url } });
}

/** The result of the work of `stage`, unless its time goes, the launch of `settings` is cancelled, or the browser of `started` ends first. */
async function reach<T>(started: Started, settings: Settings, stage: Stage<T>): Promise<T> {
  const { work, ms, code, what } = stage;
  return await bounded(Promise.race([work, browserEnded(started)]), { ms, code, what, signal: settings.signal });
}

async function browserEnded({ chromium }: Started): Promise<never> {
  throw chromium.startFailure(await chromium.exited);
}

async function engineEnded({ engine }: Started): Promise<never> {
  throw new ForesayError("engine-exited", await engine.exited);
}

/** The size the pages of `started` are laid out at: the one `settings` give, or the window's own as the page of `target` says it. */
async function viewportOf(started: Started, settings: Settings, target: string): Promise<Viewport> {
  if (settings.viewport) return settings.viewport;
  const { cssLayoutViewport } = await started.chromium.send("Page.getLayoutMetrics", {}, started.pages.sessionOf(target));
  const { clientWidth: width = 0, clientHeight: height = 0 } = cssLayoutViewport as Partial<Record<string, number>>;
  return { width, height };
}
