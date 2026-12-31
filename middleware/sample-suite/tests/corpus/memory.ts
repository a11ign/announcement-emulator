// What each page of the corpus walk holds in memory, and a limit for its tab (A11-940). Once a second, on Linux, this reads from /proc the worker's own browser and the whole copy: the Playwright runner, which is the
// worker's parent, and everything it started. The peaks are attached to the test as `test-memory.json`, which agreement/page_memory.py reads. A renderer over the limit has its page closed, and that test alone fails.
// A sample that fails never fails a test. In a copy the kernel holds to a limit (agreement/copy_limit.sh, A11-1057) the poll only measures: the kernel ends the tab that takes the copy over, and the test
// of that page fails as not read. It is part of the development suite and not of the shipped package: a team's own test is not failed for the size of its page.
import { readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";
import { residentMb } from "./resident_mb.mjs";
import type { Browser, BrowserContext, CDPSession, Page, TestInfo } from "@playwright/test";

/** A tab at this stays inside a copy's figure (budget.sh COPY_MIB): the rest of a copy beside its largest renderer was at most 1076 MB in the full pass owner-6, and the largest tab there held 910 MB resident. */
export const TAB_LIMIT_MB = 1200;
export const SAMPLE_MS = 1000;
const KB_PER_MB = 1024;

// ---- /proc, under a root the caller names

export type Processes = Map<number, { ppid: number; name: string }>;

// a process that went away between the list and the read: it holds nothing. Any other failure is the sample's, so that what cannot be read is never counted as small.
function readOrGone(path: string): string | null {
  try { return readFileSync(path, "utf8"); } catch (error) {
    if (["ENOENT", "ESRCH"].includes((error as NodeJS.ErrnoException).code ?? "")) return null;
    throw error;
  }
}

/** Every process under `root`, with its parent. */
export function readProcesses(root: string): Processes {
  const found: Processes = new Map();
  for (const entry of readdirSync(root)) {
    if (!/^\d+$/.test(entry)) continue;
    // `pid (name) state ppid ...`, and a name may hold spaces and brackets
    const stat = /^\d+ \((.*)\) \S (\d+) /s.exec(readOrGone(join(root, entry, "stat")) ?? "");
    if (stat) found.set(Number(entry), { name: stat[1]!, ppid: Number(stat[2]) });
  }
  return found;
}

/** `top` and everything under it. */
export function treeOf(processes: Processes, top: number): number[] {
  const tree = processes.has(top) ? [top] : [];
  for (const parent of tree) for (const [pid, { ppid }] of processes) if (ppid === parent) tree.push(pid);
  return tree;
}

const kbOf = (text: string, field: string): number => Number(new RegExp(`^${field}:\\s+(\\d+) kB`, "m").exec(text)?.[1] ?? 0);
const toMb = (kb: number): number => Math.round(kb / KB_PER_MB);

/** `Pss` and `SwapPss` of a process in MB, so that memory shared between processes is counted once. */
export function heldMb(root: string, pid: number): number {
  const rollup = readOrGone(join(root, String(pid), "smaps_rollup")) ?? "";
  return toMb(kbOf(rollup, "Pss") + kbOf(rollup, "SwapPss"));
}

/** `renderer` is the largest one (Pss and swap), `rendererRss` the largest resident one; `browser` and `copy` are sums. All in MB. */
export type Sizes = { renderer: number; rendererRss: number; browser: number; copy: number };
/** `renderers` is each renderer with what the limit reads of it. */
export type Sample = Sizes & { renderers: { pid: number; mb: number }[]; copyProcesses: Record<string, number> };
type BrowserProcess = { id: number; type: string };

/** One reading: of the browser whose processes the browser itself names, and of the copy under `runner`. */
export function readSample(root: string, runner: number, ofBrowser: BrowserProcess[]): Sample {
  const processes = readProcesses(root);
  const sum = (pids: number[]) => pids.reduce((total, pid) => total + heldMb(root, pid), 0);
  const renderers = ofBrowser.filter((p) => p.type === "renderer").map(({ id }) => ({ pid: id, held: heldMb(root, id), rss: residentMb(id, root) ?? 0 }));
  const tree = treeOf(processes, runner);
  const copyProcesses: Record<string, number> = {};
  for (const pid of tree) { const { name } = processes.get(pid)!; copyProcesses[name] = (copyProcesses[name] ?? 0) + 1; }
  return {
    renderer: Math.max(0, ...renderers.map((r) => r.held)),
    rendererRss: Math.max(0, ...renderers.map((r) => r.rss)),
    renderers: renderers.map(({ pid, held, rss }) => ({ pid, mb: Math.max(held, rss) })),      // the larger: what is swapped out is held too
    browser: sum(ofBrowser.filter((p) => p.type === "browser").flatMap((p) => treeOf(processes, p.id))),
    copy: sum(tree),
    copyProcesses,
  };
}

// ---- the watch of one test

/** Where the Tab walk of the test that runs now is: walk.ts says so. It is kept here because an older walk.ts is put in this suite's place (agreement/production_exam.sh), and this file must load beside it. */
export const tabWalk: { state: "not begun" | "under way" | "done" } = { state: "not begun" };

/** Whether the kernel ended a tab of the test that runs now, at the copy's limit. Kept here as `tabWalk` is: open.ts does not open such a page again. */
export const kernelEnd = { ended: false };
/** Whether the poll ended a tab of this test, at TAB_LIMIT_MB, where no kernel holds the limit. */
const pollEnd = { ended: false };
/** Whether a tab of the test that runs now was ended for its memory, by either: not a crash of the browser (browser-end.ts). */
export const endedForMemory = (): boolean => kernelEnd.ended || pollEnd.ended;
/** A test starts with no tab ended: both flags outlive the test that set them, and not every test watches the memory. */
export function forgetEndedTabs(): void {
  kernelEnd.ended = false;
  pollEnd.ended = false;
}

export type Phase = "load" | "before the Tab walk" | "Tab walk" | "after the Tab walk";
type Peak = { mb: number; atS: number; phase: Phase };
export type Report = {
  workers: number; limitMb: number; samples: number; failedSamples: number; lastFailure?: string;
  peak: Partial<Record<keyof Sizes, Peak>>;
  /** The first and the last sample taken while the Tab walk ran. */
  tabWalk: { start: Sizes | null; end: Sizes | null };
  /** How many processes of each name the copy held at its peak, so that it can be seen that the runtime and its readers are in it. */
  copyProcesses: Record<string, number>;
  /** The first tab found over the limit; in a limited copy, the copy's limit, where the kernel ended this page's tab at it. */
  overLimit?: { mb: number; atS: number; phase: Phase };
};

/** The limit the copy is held to: its size, the group's `memory.events`, the folder the open page of each test is noted in, and the pages that are not to be opened (agreement/copy_limit.py). */
export type CopyLimit = { limitMb: number; events: string; notes: string; over: string[] };
export type Watch = { browser: Browser; context: BrowserContext; info: TestInfo; address: string; limitMb?: number; root?: string; everyMs?: number; copy?: CopyLimit };
export type MemoryProbe = { finish: () => Promise<void> };

export const phaseNow = (info: TestInfo): Phase => {
  if (tabWalk.state === "under way") return "Tab walk";
  if (tabWalk.state === "done") return "after the Tab walk";
  return info.attachments.some((a) => a.name === "test-opens.json") ? "before the Tab walk" : "load";
};

function addSample(report: Report, read: Sample, at: { atS: number; phase: Phase }): void {
  const { renderer, rendererRss, browser, copy, copyProcesses } = read;
  const sizes: Sizes = { renderer, rendererRss, browser, copy };
  report.samples += 1;
  if (sizes.copy > (report.peak.copy?.mb ?? -1)) report.copyProcesses = copyProcesses;
  for (const [key, mb] of Object.entries(sizes) as [keyof Sizes, number][]) if (mb > (report.peak[key]?.mb ?? -1)) report.peak[key] = { mb, ...at };
  if (at.phase !== "Tab walk" || report.overLimit) return;      // what is read once a tab is ended would stand as the end of its Tab walk
  report.tabWalk.start ??= sizes;
  report.tabWalk.end = sizes;
}

const attach = (info: TestInfo, body: object) => info.attach("test-memory.json", { body: JSON.stringify(body), contentType: "application/json" });

/** Why this host or browser cannot be read, or the session that names the browser's processes. */
async function openSession(browser: Browser, root: string): Promise<CDPSession | { unavailable: string }> {
  try {
    if (readProcesses(root).size === 0) return { unavailable: `no process is listed under ${root}` };
    return await browser.newBrowserCDPSession();
  } catch (error) {
    return { unavailable: String(error).split("\n")[0]! };
  }
}

// ---- the end of a tab over the limit

/**
 * Ends the renderers `pids`, and closes the pages that crash with them; the other tabs go on. The process is ended, and the page not looked for first: a tab that runs without end answers no question about what it holds.
 * A renderer that holds a frame of a page alone takes that frame with it, and the page stays; the test fails all the same.
 */
function endTabs(context: BrowserContext, pids: number[], reason: string): void {
  for (const page of context.pages()) page.once("crash", () => { page.close({ reason }).catch(() => {}); });      // a page that is already gone needs no close
  for (const pid of pids) {
    try { process.kill(pid, "SIGKILL"); } catch { /* it is gone already */ }
  }
}

// ---- the copy's own limit, which the kernel holds

export function copyLimitOf(env: NodeJS.ProcessEnv): CopyLimit | undefined {
  const { COPY_LIMIT_MB: mb, COPY_LIMIT_EVENTS: events, COPY_LIMIT_NOTES: notes, COPY_LIMIT_OVER: over } = env;
  return mb && events && notes ? { limitMb: Number(mb), events, notes, over: JSON.parse(over ?? "[]") as string[] } : undefined;
}

const notRead = (address: string, { limitMb }: CopyLimit) => `${address}: not read, over its memory limit of ${limitMb} MB`;
const oomKills = ({ events }: CopyLimit): number => Number(/^oom_kill (\d+)/m.exec(readFileSync(events, "utf8"))?.[1] ?? 0);

/**
 * Notes the page of a test while it is open, and ends the test where the kernel ended its tab: a page crashes and the count of kills has risen. That page is closed, which fails every call that waits on it, a CDP
 * session's too: a tab that is gone answers none of them, and a corpus test has no limit of its own to end the wait (A11-1181). Says at the test's end whether that happened. Where the count rose and it did not,
 * something else was killed, and the note stays for copy_limit.py, as it does where the test never ends.
 */
function watchCopy(copy: CopyLimit, context: BrowserContext, info: TestInfo, address: string): () => boolean {
  const note = join(copy.notes, `${info.testId}.json`);
  const from = oomKills(copy);
  writeFileSync(note, JSON.stringify({ address, from }));
  const listen = (page: Page) => page.on("crash", () => {
    if (oomKills(copy) === from) return;      // the browser's own crash (open.ts)
    kernelEnd.ended = true;
    page.close({ reason: notRead(address, copy) }).catch(() => {});      // a page that is already gone needs no close
  });
  context.pages().forEach(listen);
  context.on("page", listen);
  return () => {
    const to = oomKills(copy), over = kernelEnd.ended;
    if (to === from) rmSync(note, { force: true });
    else writeFileSync(note, JSON.stringify({ address, from, to, over }));
    return over;
  };
}

/** The test of a page that an earlier run of this copy could not hold: it is reported as one over the limit, and the page is not opened. */
async function refuseUnopened(copy: CopyLimit, info: TestInfo, address: string): Promise<never> {
  await attach(info, { limitMb: copy.limitMb, peak: {}, overLimit: { mb: copy.limitMb, atS: 0, phase: "load" } });
  throw new Error(notRead(address, copy));
}

/** Watches the memory of one test until `finish`, which attaches what was seen, and throws where a tab passed the limit. */
export async function watchMemory({ browser, context, info, address, limitMb = TAB_LIMIT_MB, root = "/proc", everyMs = SAMPLE_MS, copy = copyLimitOf(process.env) }: Watch): Promise<MemoryProbe> {
  tabWalk.state = "not begun";
  forgetEndedTabs();
  if (copy?.over.includes(address)) return refuseUnopened(copy, info, address);
  const startedAt = Date.now();
  const endedByKernel = copy && watchCopy(copy, context, info, address);
  /** Attaches `body`. Where the kernel ended this page's tab it is attached with the mark of a page over the copy's limit, and the test fails. */
  const attachEnd = async (body: object) => {
    if (!copy || !endedByKernel?.()) return attach(info, body);
    await attach(info, { ...body, limitMb: copy.limitMb, overLimit: { mb: copy.limitMb, atS: Math.round((Date.now() - startedAt) / 1000), phase: phaseNow(info) } });
    throw new Error(notRead(address, copy));
  };
  const session = await openSession(browser, root);
  if ("unavailable" in session) return { finish: () => attachEnd(session) };
  const report: Report = { workers: info.config.workers, limitMb, samples: 0, failedSamples: 0, peak: {}, tabWalk: { start: null, end: null }, copyProcesses: {} };
  let refusal: string | undefined, timer: NodeJS.Timeout | undefined, stopped = false;
  const ended = new Set<number>();      // one may still be listed while it exits

  const enforceLimit = ({ renderers }: Sample, at: { atS: number; phase: Phase }) => {
    const over = renderers.filter((r) => r.mb > limitMb && !ended.has(r.pid));
    if (!over.length) return;
    for (const { pid } of over) ended.add(pid);
    const mb = Math.max(...over.map((r) => r.mb));
    report.overLimit ??= { mb, ...at };
    refusal ??= `the tab of ${address} held ${mb} MB, over the limit of ${limitMb} MB`;
    pollEnd.ended = true;
    endTabs(context, over.map((r) => r.pid), refusal);
  };
  const sample = async () => {
    try {
      const { processInfo } = await session.send("SystemInfo.getProcessInfo");
      const read = readSample(root, process.ppid, processInfo);
      const at = { atS: Math.round((Date.now() - startedAt) / 1000), phase: phaseNow(info) };
      addSample(report, read, at);
      if (!copy) enforceLimit(read, at);
    } catch (error) {
      report.failedSamples += 1;
      report.lastFailure = String(error).split("\n")[0];
    }
  };
  const loop = async (): Promise<void> => {
    await sample();
    if (!stopped) timer = setTimeout(() => { underWay = loop(); }, everyMs);
  };
  let underWay = loop();

  return {
    finish: async () => {
      stopped = true;
      clearTimeout(timer);
      await underWay;
      await sample();      // a test shorter than a second still has its last state
      await session.detach().catch(() => {});      // a browser that crashed has no session to leave
      await attachEnd(report);
      if (refusal) throw new Error(refusal);
    },
  };
}
