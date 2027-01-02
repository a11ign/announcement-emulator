import { randomUUID } from "node:crypto";

import { browserArgs as browserArguments } from "../../launch.ts";
import { bounded } from "../deadline.ts";
import { startEngine } from "../engine.ts";
import type { Engine } from "../engine.types.ts";
import { ForesayError } from "../errors.ts";
import { provenanceOf } from "../provenance.ts";
import { LiveSession } from "../session.ts";
import type { ExpectedSession, ExpectOptions, Readiness } from "../session.types.ts";
import { expectSettingsOf } from "../settings.ts";
import { EventStream } from "../stream.ts";
import type { Close, Ending, EngineFor, ExpectSettings, Observing, ObservingSession, Stage, Stages } from "./expect.types.ts";
import { ExpectedBrowser } from "./expected-browser.ts";

/**
 * Starts the engine for a browser that the caller launches next, with the session's `launchArgs`, and resolves once the engine has booted, as `options` say. The
 * session observes that browser and owns neither it nor its profile. `ready.browser` resolves when it is reached, and `ready.page` when a first page of it is
 * listened on; a browser that does not come ends the session, and a page that does not come ends only the wait.
 */
export async function expectBrowser(options: ExpectOptions = {}): Promise<ExpectedSession> {
  const settings = expectSettingsOf(options);
  mustBeReadable(settings.bundle);
  const { session, ready } = observing(settings);
  await endedOnFailure(ready.engine, () => session.close());
  session.watch();
  return session;
}

/** Waits for `work` and, where it fails and `isEnding` says so, ends the session by `close` before it rejects. */
async function endedOnFailure(work: Promise<unknown>, close: Close, isEnding: Ending = () => true): Promise<void> {
  try {
    await work;
  } catch (error) {
    if (isEnding()) await close();
    throw error;
  }
}

/** The session of `settings`, its engine started and looking for the browser that is launched with `mark`. */
export function observing(settings: ExpectSettings, mark: string = randomUUID()): Observing {
  const id = randomUUID(), stream = new EventStream(id, settings.limits);
  const launchArguments = browserArguments(mark);
  const provenance = (build: string | null) => provenanceOf({ bundle: settings.bundle, flags: launchArguments, build, viewport: null });
  const browser = new ExpectedBrowser({ stream, provenance });
  const onReady = () => { stream.emit({ kind: "status", status: "engine-ready" }); };
  const engine = engineFor(settings, { mark, browser, onReady, onRecord: (record) => browser.hear(record, (heard) => session.record(heard)) });
  const unreached = "no browser with the session's `launchArgs` was reached";
  const ready = readiness({ settings, engine, browser, stream, close: () => session.close(), unreached });
  const session: ObservingSession = Object.assign(new LiveSession({ id, engine, browser, ready, stream, timeouts: settings.timeouts }), { launchArgs: [...launchArguments] });
  return { session, ready, engine };
}

/** A `bundle` whose provenance cannot be told is refused here, before anything is started: later it would be asked for as the engine's output is read. */
export function mustBeReadable(bundle: string): void {
  try {
    provenanceOf({ bundle, flags: [], build: null, viewport: null });
  } catch (error) {
    throw new ForesayError("engine-missing", `the runtime bundle cannot be read: ${String(error)}`, { cause: error });
  }
}

function engineFor({ bundle, sweeps, profiles, runner }: ExpectSettings, { mark, browser, onReady, onRecord }: EngineFor): Engine {
  const browserArguments = ["--browser-mark", mark, "--profiles", profiles];
  try {
    return startEngine({ ...runner, bundle, sweeps, browserArgs: browserArguments, onReady, onRecord, onPage: (_target, page) => browser.numbered(page), onPageClosed: (page) => browser.closed(page) });
  } catch (error) {
    throw new ForesayError("engine-failed", `the engine could not be started: ${String(error)}`, { cause: error });
  }
}

/** The three stages of `stages`, each timed from the one before it. */
export function readiness(stages: Stages): Readiness {
  const engine = booted(stages);
  const browser = reached(stages, engine);
  const page = listened(stages, browser);
  void Promise.allSettled([engine, browser, page]);
  return Object.freeze({ engine, browser, page });
}

async function booted({ settings, engine }: Stages): Promise<void> {
  const { timeouts, signal } = settings;
  await bounded(engine.ready, { ms: timeouts.engine, code: "engine-timeout", what: "the engine did not boot", signal });
}

/** As `stages` say: a browser that is not reached once the engine has booted (`boot`), or a wait that is cancelled, ends the session before this rejects. */
async function reached(stages: Stages, boot: Promise<void>): Promise<void> {
  const { timeouts, signal } = stages.settings;
  const bound = { ms: timeouts.browser, code: "browser-timeout", what: stages.unreached, signal } as const;
  const wait = after(boot, () => bounded(stages.browser.reached.done, bound));
  await endedOnFailure(saidWhenLate(wait, stages.stream), stages.close);
}

/** Waits for `work`, and says on `stream`, to those who read the events and not `ready`, that no browser came in time. */
async function saidWhenLate(work: Promise<void>, stream: EventStream): Promise<void> {
  try {
    await work;
  } catch (error) {
    if (error instanceof ForesayError && error.code === "browser-timeout") stream.emit({ kind: "error", where: "browser", message: error.message });
    throw error;
  }
}

async function after(first: Promise<void>, then: Stage): Promise<void> {
  await first;
  await then();
}

/** As `stages` say, timed from when the browser is `reach`ed. A page that does not come ends only this wait: the browser is there, and may open one later. */
async function listened(stages: Stages, reach: Promise<void>): Promise<void> {
  const { timeouts, signal } = stages.settings;
  await reach;
  const bound = { ms: timeouts.page, code: "page-timeout", what: "no page was listened on", signal } as const;
  await endedOnFailure(bounded(stages.browser.listening.done, bound), stages.close, () => !!signal?.aborted);
}
