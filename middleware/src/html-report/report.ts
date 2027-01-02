/**
 * A recording as one HTML page. It is static: no script, link, form or image, and its content security policy lets it load nothing and apply its one style
 * alone, so that nothing in a recording can run or fetch.
 */
import { createHash } from "node:crypto";

import { isOfAPage, Pages } from "../comparison/pages.ts";
import { LABEL } from "../label.ts";
import type { Recording, RecordingHeader } from "../recording/recording.types.ts";
import { silence, startOf, warnings } from "../recording/told.ts";
import type { EventOf, SessionEvent } from "../session/session.types.ts";
import { Html, html } from "./html.ts";
import type { ReportPage } from "./report.types.ts";

const STYLE = `
:root { color-scheme: light dark; }
body { font: 1rem/1.5 system-ui, sans-serif; max-width: 60rem; margin: 0 auto; padding: 1rem; overflow-wrap: anywhere; }
h1 { font-size: 1.4rem; } h2 { font-size: 1.2rem; margin-top: 2rem; } h3 { font-size: 1rem; }
table { border-collapse: collapse; width: 100%; }
caption { text-align: start; }
th, td { border-bottom: 1px solid GrayText; padding: 0.25rem 0.5rem; text-align: start; vertical-align: top; }
th:nth-child(-n+2), td:nth-child(-n+2) { width: 1%; white-space: nowrap; overflow-wrap: normal; }
dt { font-weight: bold; } dd { margin: 0 0 0.5rem; }
.warning { border: 2px solid; padding: 0.5rem; }
`;

const POLICY = `default-src 'none'; style-src 'sha256-${createHash("sha256").update(STYLE).digest("base64")}'; base-uri 'none'; form-action 'none'`;

/** The report of `recording` as one string. */
export function htmlReport(recording: Recording): string {
  return [...reportParts(recording)].join("");
}

/** The report of `recording`, in parts that are written one after another. */
export function* reportParts(recording: Recording): Generator<string> {
  yield head().text;
  yield summary(recording).text;
  const start = startOf(recording.events);
  for (const [at, page] of reportPages(recording.events, start).entries()) yield section(page, at + 1, start).text;
  yield "</main>\n</body>\n</html>\n";
}

function head(): Html {
  return html`<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${POLICY}">
${titled()}</head>
<body>
<main>
`;
}

function titled(): Html {
  return html`<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Foresay report: ${LABEL}</title>
<style>${new Html(STYLE)}</style>
`;
}

function summary(recording: Recording): Html {
  const { header, end } = recording;
  const notes = [...warnings(end), ...silence(recording)];
  return html`<h1>Foresay report</h1>
<p><strong>${LABEL}</strong></p>
${notes.map((note) => html`<p class="warning">${note}</p>
`)}<dl>
${facts(header).map(([name, value]) => html`<dt>${name}</dt><dd>${value}</dd>
`)}</dl>
`;
}

/** Where the recording of `header` came from. */
function facts(header: RecordingHeader): [string, string][] {
  const { viewport, options } = header;
  return [
    ["Foresay", header.package], ["Engine", header.engine ?? "unknown"], ["NVDA", header.nvda ?? "unknown"], ["Browser", header.browserBuild ?? "unknown"],
    ["Viewport", viewport ? `${viewport.width} by ${viewport.height}` : "the window's own size"],
    ["Options", `${options.headless ? "no window" : "a window"}, ${options.sweeps ? "lists read" : "lists not read"}`],
    ["Kept", header.level === "events" ? "predictions" : "predictions and what the engine was told"],
  ];
}

/** The events of each page of `events` from `start`, in the order the pages were first shown, each page's events in time order. */
function reportPages(events: SessionEvent[], start: number): ReportPage[] {
  const pages = new Pages<ReportPage>((key, url) => ({ key, url: url || "no page", events: [] }));
  const shown = events.filter((each) => isShown(each, start));
  for (const event of shown) pages.of(event).events.push(...(ROWS.has(event.kind) ? [event] : []));
  for (const page of pages.all) page.events.sort((a, b) => a.t - b.t);
  return pages.all;
}

const ROWS = new Set(["speech", "list", "flag", "gap", "error"]);

/** Whether `event`, from `start` on, is on a page of the report or shows that a page was there. A gap and an error are shown though they name no page. */
const isShown = (event: SessionEvent, start: number): boolean => event.kind === "gap" || event.kind === "error" || isOfAPage(event, start);

function section({ url, events }: ReportPage, number: number, start: number): Html {
  const rows = events.filter((event) => event.kind !== "list");
  const lists = events.filter((event): event is EventOf<"list"> => event.kind === "list");
  return html`<h2>Page ${number}: ${url}</h2>
${rows.length > 0 ? table(rows, number, start) : html`<p>Nothing was announced for this page. That is not proof that NVDA would say nothing.</p>
`}${lists.map((event) => listsOf(event, start))}`;
}

function table(events: SessionEvent[], number: number, start: number): Html {
  return html`<table>
<caption>Predicted announcements, flags and gaps of page ${number}</caption>
<thead><tr><th scope="col">Time</th><th scope="col">Cause</th><th scope="col">Predicted words</th></tr></thead>
<tbody>
${events.map((event) => row(event, start))}</tbody>
</table>
`;
}

const stamp = (t: number, start: number): string => `+${(Math.max(0, t - start) / 1000).toFixed(2)}s`;

function row(event: SessionEvent, start: number): Html {
  const [cause, words] = cellsOf(event);
  return html`<tr><td>${stamp(event.t, start)}</td><td>${cause}</td><td dir="auto">${words}</td></tr>
`;
}

/** What led to `event`, and what it says. A gap and an error say so in words, as colour would not. */
function cellsOf(event: SessionEvent): [string, string] {
  if (event.kind === "speech") return [event.cause, event.text];
  if (event.kind === "flag") return ["flag", `${event.flag}: ${event.detail}`];
  if (event.kind === "error") return ["error", `${event.where}: ${event.message}`];
  const { reason, detail, count } = event as EventOf<"gap">;
  return ["not told", [reason, detail, count ? `${count} events` : ""].filter(Boolean).join(": ")];
}

function listsOf({ lists, trigger = "", t: readAt }: EventOf<"list">, start: number): Html {
  const found = Object.entries(lists).filter((entry): entry is [string, unknown[]] => Array.isArray(entry[1]) && entry[1].length > 0);
  return html`${found.map(([kind, items]) => html`<h3>Predicted ${kind} list, read at ${stamp(readAt, start)}${trigger ? ` (${trigger})` : ""}</h3>
<ul>
${items.map((item) => html`<li dir="auto">${typeof item === "string" ? item : JSON.stringify(item)}</li>
`)}</ul>
`)}`;
}
