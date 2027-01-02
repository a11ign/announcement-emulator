/** The lines a person reads: one for each announcement, in the form of the report, and one for each new page. */
import { printable } from "../printable/printable.ts";
import type { EventKind, EventOf, IncompleteReason, SessionEvent } from "../session/session.types.ts";
import type { LineOf, Lines, LinesByKind, LinesOptions, NewPage } from "./open.types.ts";

const INCOMPLETE: Record<IncompleteReason, string> = {
  timeout: "the engine did not answer in time, so the last speech and the flags may be missing",
  "engine-exited": "the engine had ended, so the last speech and the flags may be missing",
  "lost-events": "some events of the page were not told",
  "sweeps-skipped": "some lists were not read",
  "sweeps-failed": "some lists could not be read",
};

const NOT_PROOF = "That is not proof that NVDA would say nothing.";

/** The time of `t` from `start`, as the report writes it. */
const stamp = (t: number, start: number): string => `+${(Math.max(0, t - start) / 1000).toFixed(2)}s`;

/** What says that the end of a session is not all of it, for the reasons `incomplete`. */
export function cutShortLine(incomplete: IncompleteReason[]): string {
  return `! not all was told: ${incomplete.map((reason) => INCOMPLETE[reason]).join("; ")}`;
}

export function silentLine(url: string, seconds: number, since: string): string {
  return `nothing predicted for ${printable(url)} in the ${seconds} s since ${since}. ${NOT_PROOF}`;
}

const counted = (counts: Record<string, unknown>): string => Object.entries(counts).filter(([, count]) => Number(count) > 0).map(([kind, count]) => `${Number(count)} ${printable(kind)}`).join(", ");

function listLines(event: EventOf<"list">, { lists: inFull }: LinesOptions): string[] {
  const summary = `lists: ${counted(event.counts) || "nothing found"}`;
  return inFull ? [summary, ...Object.entries(event.lists).flatMap(([kind, items]) => itemsLine(kind, items))] : [summary];
}

function itemsLine(kind: string, items: unknown): string[] {
  return Array.isArray(items) && items.length > 0 ? [`    ${printable(kind)}: ${printable(items.join(" | "))}`] : [];
}

const LINES: LinesByKind = {
  speech: (event) => [`${printable(event.cause).padEnd(6)}  ${printable(event.text)}`],
  list: listLines,
  flag: (event) => [`flag    ${printable(event.flag)}: ${printable(event.detail)}`],
  gap: (event) => [`not told (${printable(event.reason)})${event.detail ? `: ${printable(event.detail)}` : ""}${event.count ? `: ${event.count} events` : ""}`],
  error: (event) => [`error (${printable(event.where)}): ${printable(event.message)}`],
};

/** The kinds whose lines start `!`: what is missing, and what failed. */
const MARKED = new Set<EventKind>(["gap", "error"]);

/**
 * What prints each event, its time counted from the start that `options` give. Status, provenance and observations print nothing, and nor does what the blank
 * page said before the first navigation, unless `options` keep it.
 */
export function lines(options: LinesOptions): Lines {
  const newPage = pages();
  return (event) => {
    const [first, ...rest] = ownLines(event, options);
    if (first === undefined) return [];
    const at = stamp(event.t, options.start);
    const printed = [MARKED.has(event.kind) ? `! ${at}  ${first}` : `${at}  ${first}`, ...rest];
    return [...newPage(event).map((url) => `${at}  page    ${printable(url)}`), ...printed];
  };
}

/** What gives the address of the page of each event, where it is another than the page of the event before. */
function pages(): NewPage {
  let shown = "";
  return ({ page }) => {
    const url = page?.url;
    if (!url || url === "about:blank" || `${page.id} ${url}` === shown) return [];
    shown = `${page.id} ${url}`;
    return [url];
  };
}

function ownLines(event: SessionEvent, options: LinesOptions): string[] {
  const line = LINES[event.kind] as LineOf<EventKind> | undefined;
  const isLeftOut = !options.keepsBlank && isBlankStart(event, options.start);
  return line && !isLeftOut ? line(event, options) : [];
}

/** Whether `event` is what the blank page said before the first navigation, at `start`. */
export function isBlankStart(event: SessionEvent, start: number): boolean {
  return event.page?.url === "about:blank" && event.t < start && isPrediction(event);
}

/** Whether `event` predicts something: speech, or a list with something in it. */
export function isPrediction(event: SessionEvent): boolean {
  if (event.kind === "list") return counted(event.counts) !== "";
  return event.kind === "speech";
}

/** `event` as one line of JSON. What a terminal would obey is written as JSON's own escape, which reads back as the same text. */
export function jsonLine(event: SessionEvent): string {
  return printable(JSON.stringify(event));
}
