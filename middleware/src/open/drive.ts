/** A session that is running: its events are printed until the browser is closed or the command is stopped, and it is drained and closed. */
import { setTimeout as sleep } from "node:timers/promises";

import type { ForesayError } from "../session/errors.ts";
import type { EventOf, IncompleteReason, Session, SessionEvent } from "../session/session.types.ts";
import { DOCTOR, failed, failure } from "./failures.ts";
import { cutShortLine, isPrediction, jsonLine, lines, silentLine } from "./lines.ts";
import type { Ending, Lines, Opened, PrintTo, Stop, Watcher } from "./open.types.ts";
import { watchPages } from "./watch.ts";

const DRAIN_MS = 5000;
const SILENT_MS = 10_000;
const LOOK_MS = 500;

const SKIPPED = "! the drain was skipped, so the last speech and the flags may be missing";

/** Prints what `opened` predicts until it ends, then closes it, and gives the exit code. */
export async function drive(opened: Opened): Promise<number> {
  const { session, asked } = opened;
  const start = Date.now();
  const watcher = watchPages(session, { everyMs: LOOK_MS, silentMs: SILENT_MS, onSilent: (url) => { void tell(opened, silentLine(url, SILENT_MS / 1000)); } });
  try {
    return await untilEnded(opened, watcher, print(opened, lines({ start, lists: asked.lists }), watcher));
  } finally {
    await closed(opened, watcher);
  }
}

async function closed({ session, output }: Opened, watcher: Watcher): Promise<void> {
  watcher.stop();
  await session.close();
  output.say("foresay: the session has ended");
}

/** Navigates, waits for what ends the session of `opened` (what `watcher` finds, or the end of `printed`), and ends it. */
async function untilEnded(opened: Opened, watcher: Watcher, printed: Promise<Ending>): Promise<number> {
  const { stop } = opened;
  const ending = await Promise.race([asStopped(stop), noPages(watcher), navigation(opened), printed]);
  const missing = await end(opened, ending);
  await Promise.race([printed, sleep(DRAIN_MS, undefined, { ref: false })]);
  if (missing) await Promise.race([tell(opened, missing), sleep(DRAIN_MS, undefined, { ref: false })]);
  return exitCode(opened, ending);
}

async function noPages({ noPagesLeft }: Watcher): Promise<Ending> {
  await noPagesLeft;
  return { how: "closed" };
}

/** Says `line`, one of the command's own, where a person reads it: on `output`, and never among the events that `asked` may want on stdout. */
function tell({ asked, output }: Opened, line: string): Promise<void> {
  if (!asked.jsonl) return output.write(line);
  output.say(line);
  return Promise.resolve();
}

/** Prints each event of the session of `opened` as it comes, as `linesOf` says, telling `watcher` of what is predicted; gives how the session ended. */
async function print(opened: Opened, linesOf: Lines, watcher: Watcher): Promise<Ending> {
  const { session, asked, output } = opened;
  const textOf = asked.jsonl ? asJson : linesOf;
  let ending: Ending = { how: "closed" };
  const events = session.events({ since: 0 });
  for await (const event of events) {
    ending = endingAfter(event, ending);
    await printOne(event, textOf(event), { output, watcher });
  }
  return ending;
}

async function printOne(event: SessionEvent, text: string[], { output, watcher }: PrintTo): Promise<void> {
  if (isPrediction(event)) watcher.heard(event);
  for (const line of text) await output.write(line);
}

const asJson: Lines = (event) => [jsonLine(event)];

/** How the session has ended after `event`, which had ended `before`. */
function endingAfter(event: SessionEvent, before: Ending): Ending {
  return event.kind === "status" && event.status === "closed" ? endingOf(event) : before;
}

function endingOf({ reason, incomplete }: EventOf<"status">): Ending {
  return reason === "engine-exited" ? { how: "engine-exited" } : { how: "closed", incomplete };
}

function asStopped({ first }: Stop): Promise<Ending> {
  const stopped = (): Ending => ({ how: "stopped", code: first.reason as number });
  return new Promise((resolve) => {
    if (first.aborted) resolve(stopped());
    else first.addEventListener("abort", () => resolve(stopped()), { once: true });
  });
}

const STILL_LOADING = "foresay: the page has not finished loading; what is predicted for it is printed as it comes";

/**
 * Opens the address that `opened` was asked for. It resolves only for a navigation that failed of itself: one cut by the end of the session, or of the browser,
 * or by the closing of its page, is told by that, and a load that is slow to finish goes on.
 */
async function navigation(opened: Opened): Promise<Ending> {
  const { session, asked, stop, output } = opened;
  const failed = await failureOf(session, asked.url, stop);
  if (failed?.code === "navigation-timeout") output.say(STILL_LOADING);
  else if (failed) return { how: "failed", error: failed };
  return new Promise(() => {});
}

async function failureOf(session: Session, url: string, { first }: Stop): Promise<ForesayError | null> {
  try {
    await session.navigate(url, { signal: first });
    return null;
  } catch (error) {
    return isOfItself(session, error as ForesayError) ? error as ForesayError : null;
  }
}

function isOfItself(session: Session, { code }: ForesayError): boolean {
  const isOfTheEnd = code === "closed" || code === "browser-closed" || code === "cancelled";
  return !isOfTheEnd && session.pages().some((page) => page.managed);
}

/** Drains `session` where `ending` leaves something to tell, unless `stop` skips it, closes it, and gives the line that says what is missing, if anything is. */
async function end({ session, stop }: Opened, ending: Ending): Promise<string | null> {
  const missing = await missingAfter(session, stop, ending);
  await session.close();
  return missing;
}

async function missingAfter(session: Session, stop: Stop, ending: Ending): Promise<string | null> {
  const isReaderGone = ending.how === "stopped" && ending.code === 0;
  if (isReaderGone) return null;
  if (ending.how === "closed" && ending.incomplete) return cutShortLine(ending.incomplete);
  const incomplete = await drained(session, stop);
  if (incomplete === "skipped") return SKIPPED;
  return incomplete.length > 0 ? cutShortLine(incomplete) : null;
}

/** What is missing after one drain of `session`, which the `second` signal skips. A session that has ended has nothing more to give. */
async function drained(session: Session, { second }: Stop): Promise<IncompleteReason[] | "skipped"> {
  if (second.aborted) return "skipped";
  if (session.history().some((event) => event.kind === "status" && event.status === "closed")) return [];
  const skipped = new Promise<"skipped">((resolve) => { second.addEventListener("abort", () => resolve("skipped"), { once: true }); });
  return await Promise.race([incompleteAfterDrain(session), skipped]);
}

async function incompleteAfterDrain(session: Session): Promise<IncompleteReason[]> {
  const { incomplete } = await session.drain({ timeoutMs: DRAIN_MS });
  return incomplete;
}

function exitCode({ output }: Opened, ending: Ending): number {
  if (ending.how === "stopped") return ending.code;
  if (ending.how === "failed") return failure(output, ending.error);
  if (ending.how === "engine-exited") return failed(output, "foresay: the engine ended, so nothing more is predicted", DOCTOR);
  return 0;
}
