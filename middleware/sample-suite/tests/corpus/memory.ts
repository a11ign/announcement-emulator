// What each page of the corpus walk holds in memory, and a limit for its tab (A11-940). Once a second, on Linux, this reads from /proc the worker's own browser and the whole copy: the Playwright runner, which is the
// worker's parent, and everything it started. The peaks are attached to the test as `test-memory.json`, which agreement/page_memory.py reads. A renderer over the limit has its page closed, and that test alone fails.
// A sample that fails never fails a test. It is part of the development suite and not of the shipped package: a team's own test is not failed for the size of its page.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import process from "node:process";
import type { Browser, BrowserContext, CDPSession, TestInfo } from "@playwright/test";

/** What frozen_join.py already refuses a page at (MEMORY_LIMIT_MB). */
export const TAB_LIMIT_MB = 1500;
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

/** The resident memory of a process in MB, which is what the worker's own limit reads (its working set). */
export function residentMb(root: string, pid: number): number {
  return toMb(kbOf(readOrGone(join(root, String(pid), "status")) ?? "", "VmRSS"));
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
  const renderers = ofBrowser.filter((p) => p.type === "renderer").map(({ id }) => ({ pid: id, held: heldMb(root, id), rss: residentMb(root, id) }));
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

export type Phase = "load" | "before the Tab walk" | "Tab walk" | "after the Tab walk";
type Peak = { mb: number; atS: number; phase: Phase };
export type Report = {
  workers: number; limitMb: number; samples: number; failedSamples: number; lastFailure?: string;
  peak: Partial<Record<keyof Sizes, Peak>>;
  /** The first and the last sample taken while the Tab walk ran. */
  tabWalk: { start: Sizes | null; end: Sizes | null };
  /** How many processes of each name the copy held at its peak, so that it can be seen that the runtime and its readers are in it. */
  copyProcesses: Record<string, number>;
  /** The first tab found over the limit. */
  overLimit?: { mb: number; atS: number; phase: Phase };
};

export type Watch = { browser: Browser; context: BrowserContext; info: TestInfo; address: string; limitMb?: number; root?: string; everyMs?: number };
export type MemoryProbe = { finish: () => Promise<void> };

const phaseNow = (info: TestInfo): Phase => {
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

/** Watches the memory of one test until `finish`, which attaches what was seen, and throws where a tab passed the limit. */
export async function watchMemory({ browser, context, info, address, limitMb = TAB_LIMIT_MB, root = "/proc", everyMs = SAMPLE_MS }: Watch): Promise<MemoryProbe> {
  tabWalk.state = "not begun";
  const session = await openSession(browser, root);
  if ("unavailable" in session) return { finish: () => attach(info, session) };
  const report: Report = { workers: info.config.workers, limitMb, samples: 0, failedSamples: 0, peak: {}, tabWalk: { start: null, end: null }, copyProcesses: {} };
  const startedAt = Date.now();
  let refusal: string | undefined, timer: NodeJS.Timeout | undefined, stopped = false;
  const ended = new Set<number>();      // one may still be listed while it exits

  const enforceLimit = ({ renderers }: Sample, at: { atS: number; phase: Phase }) => {
    const over = renderers.filter((r) => r.mb > limitMb && !ended.has(r.pid));
    if (!over.length) return;
    for (const { pid } of over) ended.add(pid);
    const mb = Math.max(...over.map((r) => r.mb));
    report.overLimit ??= { mb, ...at };
    refusal ??= `the tab of ${address} held ${mb} MB, over the limit of ${limitMb} MB`;
    endTabs(context, over.map((r) => r.pid), refusal);
  };
  const sample = async () => {
    try {
      const { processInfo } = await session.send("SystemInfo.getProcessInfo");
      const read = readSample(root, process.ppid, processInfo);
      const at = { atS: Math.round((Date.now() - startedAt) / 1000), phase: phaseNow(info) };
      addSample(report, read, at);
      enforceLimit(read, at);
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
      await attach(info, report);
      if (refusal) throw new Error(refusal);
    },
  };
}
