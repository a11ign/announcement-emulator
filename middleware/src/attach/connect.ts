/** A session that watches one page of a browser that is open already, at an endpoint the caller names (A11-1209). */
import { randomUUID } from "node:crypto";

import { startEngine } from "../session/engine.ts";
import type { Engine, ScopeNews } from "../session/engine.types.ts";
import { ForesayError } from "../session/errors.ts";
import { mustBeReadable, readiness } from "../session/expect/expect.ts";
import { provenanceOf } from "../session/provenance.ts";
import { LiveSession } from "../session/session.ts";
import type { Session, SessionEvent } from "../session/session.types.ts";
import { connectSettingsOf } from "../session/settings.ts";
import type { ConnectSettings } from "../session/settings.types.ts";
import { EventStream } from "../session/stream.ts";
import { AttachedBrowser } from "./attached-browser.ts";
import type { Attaching, ConnectOptions, EngineHears, Watched } from "./connect.types.ts";
import { pageAtEndpoint } from "./endpoint.ts";
import type { Chosen } from "./endpoint.types.ts";
import { limitationsOf } from "./limitations.ts";

/**
 * Attaches to one page of the browser at the `endpoint` of `options`, the one its `page` names, and resolves once that page is listened on. The session owns neither the
 * browser nor its profile: it opens and navigates nothing, reads no other page, and `close` leaves the browser, its tabs and the page as they were.
 */
export async function connect(options: ConnectOptions): Promise<Session> {
  const settings = connectSettingsOf(options);
  mustBeReadable(settings.bundle);
  const { timeouts, signal } = settings;
  const chosen = await pageAtEndpoint(options.endpoint, { page: options.page, ms: timeouts.browser, signal });
  const attached = attaching(settings, chosen);
  await listenedOrClosed(attached);
  attached.session.watch();
  return attached.session;
}

async function listenedOrClosed({ session, ready }: Attaching): Promise<void> {
  try {
    await ready.page;
  } catch (error) {
    await session.close();
    throw asAttachFailure(error, leftIn(session.history()));
  }
}

/** What the close of a start that failed said it left in the page, in the `events` that the caller never gets. */
function leftIn(events: SessionEvent[]): string {
  return events.map((event) => (event.kind === "error" && event.where === "detach" ? `; ${event.message}` : "")).join("");
}

/**
 * `error` of a start, with what was `left` in the page said after it. A browser that was never reached is the endpoint's failure: nothing was started that a
 * browser's remedy could name.
 */
function asAttachFailure(error: unknown, left: string): unknown {
  if (!(error instanceof ForesayError)) return error;
  const isUnreached = error.code === "browser-timeout";
  const isAsThrown = !isUnreached && !left;
  if (isAsThrown) return error;
  return new ForesayError(isUnreached ? "endpoint-failed" : error.code, `${error.message.replace(/^foresay: /, "")}${left}`, { cause: error });
}

/** The session of `settings`, its engine started for the browser and the page that were `chosen`. */
function attaching(settings: ConnectSettings, chosen: Chosen): Attaching {
  const id = randomUUID(), stream = new EventStream(id, settings.limits);
  const browser = new AttachedBrowser({ stream, provenance: provenanceWith(settings.bundle) });
  const engine = engineFor(settings, chosen, { browser, stream, onRecord: (record) => { browser.hear(record); session.record(record); } });
  const ready = readiness({ settings, engine, browser, stream, close: () => session.close(), unreached: "the engine did not reach the page" });
  const session: LiveSession = new LiveSession({ id, engine, browser, ready, stream, timeouts: settings.timeouts });
  void failedWithEngine(engine, browser);
  return { session, ready };
}

function provenanceWith(bundle: string) {
  return ({ build, flags, viewport }: Watched) => ({ ...provenanceOf({ bundle, build, flags, viewport }), limitations: limitationsOf(flags, build) });
}

/** An `engine` that ends while the page of `browser` is waited for ends the wait. */
async function failedWithEngine(engine: Engine, browser: AttachedBrowser): Promise<void> {
  const why = await engine.exited;
  browser.fail(new ForesayError("engine-exited", why));
}

function engineFor({ bundle, sweeps }: ConnectSettings, { address, page }: Chosen, { browser, stream, onRecord }: EngineHears): Engine {
  const onReady = () => { stream.emit({ kind: "status", status: "engine-ready" }); };
  const told = { onReady, onRecord, onPage: (_target: string, number: number) => { browser.numbered(number); }, onScope: (news: ScopeNews) => { browser.scoped(news); } };
  try {
    return startEngine({ bundle, sweeps, browserArgs: ["--address", address, "--target", page.id], ...told });
  } catch (error) {
    throw new ForesayError("engine-failed", `the engine could not be started: ${String(error)}`, { cause: error });
  }
}
