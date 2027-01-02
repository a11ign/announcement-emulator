/** A command over a session: what it says at the start, and the run of it, in which its events are printed until it ends or the command is stopped, and it is drained and closed. */
import { setTimeout as sleep } from "node:timers/promises";

import { LABEL } from "../label.ts";
import { printable } from "../printable/printable.ts";
import type { ForesayError } from "../session/errors.ts";
import type { EventOf, IncompleteReason, Session, SessionEvent } from "../session/session.types.ts";
import { DOCTOR, failed, failure } from "./failures.ts";
import { cutShortLine, isPrediction, jsonLine, lines, silentLine } from "./lines.ts";
import type { Announced, Ending, Lines, Manner, Opened, Output, PrintTo, Stop, Streams, Watcher, Work } from "./open.types.ts";
import { outputTo } from "./output.ts";
import { listenForStop } from "./stop.ts";
import { watchPages } from "./watch.ts";

const DRAIN_MS = 5000;
const SILENT_MS = 10_000;
const LOOK_MS = 500;

const SKIPPED = "! the drain was skipped, so the last speech and the flags may be missing";

/** Runs `work` as a command that writes to `streams` and listens for the signals, and gives its exit code. */
export async function asCommand(streams: Streams, work: Work): Promise<number> {
  const stop = listenForStop();
  const output = outputTo(streams, stop.readerGone);
  try {
    return await work({ stop, output });
  } finally {
    await output.flush();
    stop.release();
  }
}

/** What the person is told first of `session`, on the stderr of `output`: the command's own lines, `about`, among what every command says, and `toEnd`, how it is ended. */
export function announce(session: Session, output: Output, { about, toEnd }: Announced): void {
  const provenance = provenanceIn(session);
  output.say(`foresay: ${LABEL}`);
  for (const line of about) output.say(`foresay: ${printable(line)}`);
  output.say(`foresay: runtime with NVDA ${provenance?.nvda ?? "unknown"}, engine ${provenance?.engine ?? "unknown"}`);
  output.say(`foresay: ${printable(String(provenance?.agreement))}`);
  output.say(`foresay: ${toEnd}`);
}

/** Where the predictions of `session` come from, as it has said it. */
export function provenanceIn(session: Session): EventOf<"session"> | undefined {
  return session.history().find((event): event is EventOf<"session"> => event.kind === "session");
}

/** Prints what `opened` predicts until it ends, in the `manner` of its command, then closes it, and gives the exit code. */
export async function drive(opened: Opened, manner: Manner): Promise<number> {
  const { session, asked } = opened;
  const start = Date.now();
  const onSilent = (url: string) => { void tell(opened, silentLine(url, SILENT_MS / 1000, manner.since)); };
  const watcher = watchPages(session, { everyMs: LOOK_MS, silentMs: SILENT_MS, onSilent });
  try {
    const printed = print(opened, lines({ start, lists: asked.lists, keepsBlank: manner.keepsBlank }), watcher);
    return await untilEnded(opened, [noPages(watcher), manner.first(opened)], printed);
  } finally {
    await closeDown(opened, watcher, manner);
  }
}

async function closeDown({ session, output }: Opened, watcher: Watcher, { last }: Manner): Promise<void> {
  watcher.stop();
  await session.close();
  output.say(`foresay: ${printable(last(session))}`);
}

/** Waits for what ends the session of `opened` (a signal, what is found of `others`, or the end of `printed`), and ends it. */
async function untilEnded(opened: Opened, others: Promise<Ending>[], printed: Promise<Ending>): Promise<number> {
  const { stop } = opened;
  const ending = await Promise.race([asStopped(stop), ...others, printed]);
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
 * What opens `url` in the session that is printed. It resolves only for a navigation that failed of itself: one cut by the end of the session, or of the browser,
 * or by the closing of its page, is told by that, and a load that is slow to finish goes on.
 */
export function navigating(url: string): Manner["first"] {
  return (opened) => navigation(opened, url);
}

async function navigation({ session, stop, output }: Opened, url: string): Promise<Ending> {
  const error = await failureOf(session, url, stop);
  if (error?.code === "navigation-timeout") output.say(STILL_LOADING);
  else if (error) return { how: "failed", error };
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
