// A11-1062: what a corpus reading reports to the monitoring as it runs (agreement/monitor/, whose sender reads it): a sign of life every minute, each page as its test ends, and at the end the lists that came back
// empty on a page that has such elements. It writes a page's number and the names of kinds and lists, never an address, an error's words, page text or speech (ADR 0047). It is a reporter of the development suite,
// listed (base.config.ts) only where $FORESAY_EVENTS names the folder of a pass that reports; a write that fails is ignored.
import { appendFileSync, readFileSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";
import { stripVTControlCharacters } from "node:util";
import type { Reporter, TestCase, TestResult } from "@playwright/test/reporter";

const TITLE = "keyboard walk of ";
export const ALIVE_MS = 60_000;

type Sweep = { trigger?: string; lists?: Record<string, unknown>; census?: Record<string, number> };
type Attached = Pick<TestResult, "attachments">;

export function attached<T>(result: Attached, name: string): T | undefined {
  try {
    const found = result.attachments.find((a) => a.name === name);
    const text = found?.body ?? (found?.path ? readFileSync(found.path) : undefined);
    return text === undefined ? undefined : (JSON.parse(text.toString()) as T);
  } catch { return undefined; }
}

/** A page's number: the port of a saved page, else its place in the set (`number`, dev_loop.py write_batches). Never its address. */
export function numberOf(address: string, places: Map<string, number>): number | undefined {
  const port = URL.canParse(address) ? new URL(address).port : "";
  return port ? Number(port) : places.get(address);
}

type Failing = Pick<TestResult, "status" | "errors">;
// the check of the text field, which is the walk's last step: a test that fails only there has read its page. Playwright's messages hold colour codes.
const TYPING_CHECK = /^(Error: )?expect\(locator\)\.(toHaveValue|toContainText)\(/;
const onlyTypingFailed = ({ status, errors }: Failing) => status === "failed" && errors.length > 0 && errors.every((e) => TYPING_CHECK.test(stripVTControlCharacters(e.message ?? "")));
/** The kind of failure of a page that was not read, or none where it was (a failed typing check alone is none). `overLimit` is its `test-memory.json`'s. */
export function kindsOf({ status, errors }: Failing, overLimit: boolean): string[] {
  if (overLimit) return ["memory-limit"];
  if (status === "passed") return [];
  if (status === "timedOut") return ["page-timed-out"];      // before the errors: a test that runs out of time also says its page closed
  const said = errors.map((e) => e.message ?? "").join("\n");
  if (/browserType\.launch|Failed to launch|Executable doesn't exist/.test(said)) return ["browser-not-started"];
  if (/Page crashed|Target crashed|Target page, context or browser has been closed|Browser closed|browser has been closed|browser has disconnected/i.test(said)) return ["browser-crashed"];
  return onlyTypingFailed({ status, errors }) ? [] : ["page-failed"];
}

const COUNTED_BY_CENSUS: [list: string, census: string][] = [["headings", "heading"], ["links", "link"], ["graphics", "graphic"], ["landmarks", "landmark"]];
// what a phrase of one list says of an element of another kind: a role is a part of its own between commas, so that "time frame" in a page's text is not one
const NAMED_ELSEWHERE: [list: string, said: RegExp][] = [["lists", /(^|, )list, with \d+ items?(,|$)/], ["frames", /(^|, )frame(,|$)/]];

/** The lists of the load sweep that are empty though the same report shows the page has such elements. */
export function emptyLists(sweep: Sweep, reachedAField: boolean): string[] {
  const lists = sweep.lists ?? {};
  const empty = (name: string) => Array.isArray(lists[name]) && (lists[name] as unknown[]).length === 0;
  const found = COUNTED_BY_CENSUS.filter(([list, kind]) => empty(list) && (sweep.census?.[kind] ?? 0) >= 1).map(([list]) => list);
  if (empty("formFields") && reachedAField) found.push("formFields");
  for (const [list, said] of NAMED_ELSEWHERE) {
    const others = Object.entries(lists).filter(([name]) => name !== list).flatMap(([, phrases]) => (Array.isArray(phrases) ? phrases : []));
    if (empty(list) && others.some((phrase) => said.test(String(phrase)))) found.push(list);
  }
  return found;
}

function placesOf(file: string | undefined): Map<string, number> {
  try {
    const listed = JSON.parse(readFileSync(file!, "utf8")) as { address: string; number?: number }[] | { sample: { address: string; number?: number }[] };
    const pages = Array.isArray(listed) ? listed : listed.sample;
    return new Map(pages.flatMap((p) => (p.number === undefined ? [] : [[p.address, p.number] as const])));
  } catch { return new Map(); }
}

export default class ProgressReporter implements Reporter {
  private readonly seen: { result: TestResult; page: number | undefined }[] = [];
  private readonly run: string = process.env.FORESAY_RUN ?? `own-${process.pid}`;
  private readonly chromium = (process.env.ANNOUNCEMENT_EMULATOR_PATH ?? "").split("/").filter(Boolean).at(-1) ?? "unknown";
  private places = new Map<string, number>();
  private alive: NodeJS.Timeout | undefined;
  private readonly everyMs: number;
  // Playwright hands a reporter its options, which these are not: only a test names another pace
  constructor(everyMs: unknown = ALIVE_MS) { this.everyMs = typeof everyMs === "number" ? everyMs : ALIVE_MS; }

  printsToStdio(): boolean { return false; }

  private emit(event: string, fields: object = {}): void {
    const folder = process.env.FORESAY_EVENTS;
    if (!folder) return;
    try { appendFileSync(join(folder, `reporter-${process.pid}.jsonl`), `${JSON.stringify({ e: event, t: Date.now() / 1000, run: this.run, chromium: this.chromium, ...fields })}\n`); } catch { /* a reading never fails for its monitoring */ }
  }

  onBegin(): void {
    this.places = placesOf(process.env.CORPUS_PAGES);
    this.emit("report-begin");
    this.alive = setInterval(() => this.emit("alive"), this.everyMs);
    this.alive.unref();
  }

  onTestEnd(test: Pick<TestCase, "title">, result: TestResult): void {
    if (!test.title.startsWith(TITLE)) return;
    const page = numberOf(test.title.slice(TITLE.length), this.places);
    this.seen.push({ result, page });
    const memory = attached<{ overLimit?: unknown; peak?: { copy?: { mb: number } } }>(result, "test-memory.json");
    const kinds = kindsOf(result, !!memory?.overLimit);
    this.emit("page", { page, result: kinds.length ? "failed" : "read", seconds: result.duration / 1000, copyMb: memory?.peak?.copy?.mb, errors: kinds });
  }

  // Foresay's own reporter is first in the list and has attached each test's sweeps by now
  onEnd(): void {
    clearInterval(this.alive);
    for (const { result, page } of this.seen) {
      const sweep = attached<{ sweeps?: Sweep[] }>(result, "predicted-nvda-speech.json")?.sweeps?.find((s) => s.trigger === "load");
      const reach = attached<{ reached?: string }>(result, "test-field.json")?.reached;
      for (const list of sweep ? emptyLists(sweep, reach !== undefined && reach !== "none") : []) this.emit("list-empty", { page, list });
    }
    this.emit("report-end");
  }
}
