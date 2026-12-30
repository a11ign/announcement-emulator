import { randomUUID } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import type { FullConfig, Reporter, TestCase, TestResult } from "@playwright/test/reporter";
import { readManifest } from "./bundle.ts";
import { annotationsFor, assign, attachments, browserBuild, describe, type Output, type Window } from "./format.ts";
import { treeSettingNote } from "./launch.ts";
import { browserNotReachedAnnotation, browserNotReachedMessage, notReached } from "./reached.ts";
import { publishRun } from "./run.ts";
import { Runtime, type DrainStats, type RuntimeRecord } from "./runtime.ts";
import { assignHeard, heardElsewhere, judge, nearlySilentAnnotation, nearlySilentMessage, unheardOf, unheardRecords, withNearlySilent, withWarning, type Judgement, type NearlySilent } from "./silence.ts";
import { agreementFor, loadSupported, withListError, type Agreement, type SupportedVersions } from "./supported.ts";

export const NOTHING_ASKED = "foresay: `scrollAsNvda` is on and no list was read with it: call `readListsAsNvda(page)` in a test, on a chromium page and with `sweeps` on.";

/** Whether a runtime's record is of a call of `readListsAsNvda`, answered or not. */
const isOfACall = (record: { kind?: unknown; trigger?: unknown }) => (record.kind === "sweep" || record.kind === "sweep-skipped") && record.trigger === "asked";

/** How many tests of one warning the terminal names before it counts the rest. */
const MOST_NAMED = 5;
interface ReporterOptions { bundle: string; sweeps?: boolean; verify?: boolean; followNvdaFocus?: boolean; scrollAsNvda?: boolean }
interface Seen { test: TestCase; result: TestResult; worker: number; window: Window }

/**
 * The part of the middleware that lives in Playwright's main process. It starts one runtime for each worker before the workers exist (they read their marks from the environment it sets),
 * notes when each test ran, and at the end asks every runtime for its predictions and attaches them to the tests they belong to.
 */
export default class AnnouncementsReporter implements Reporter {
  private runtimes: Runtime[] = [];
  private readonly seen: Seen[] = [];
  private dir = "";
  private supported: SupportedVersions = { builds: [] };
  private supportedError: string | null = null;
  private started = 0;
  private readonly options: ReporterOptions;
  constructor(options: ReporterOptions) { this.options = options; }

  printsToStdio(): boolean { return false; }

  async onBegin(config: FullConfig): Promise<void> {
    this.started = Date.now();
    this.dir = join(config.configFile ? dirname(config.configFile) : config.rootDir, "test-results", "announcement-emulator");
    mkdirSync(this.dir, { recursive: true });
    const count = Math.max(1, config.workers);
    const marks = Array.from({ length: count }, () => randomUUID());
    const leftover = treeSettingNote();
    if (leftover) console.error(leftover);
    ({ list: this.supported, error: this.supportedError } = loadSupported());
    if (this.supportedError) console.error(`foresay: the package's supported-versions.json ${this.supportedError}. Every report says its agreement is not measured; reinstall the package.`);
    publishRun({ bundle: this.options.bundle, dir: this.dir, marks, verify: !!this.options.verify, sweeps: sweepsOn(this.options), scrollAsNvda: !!this.options.scrollAsNvda });
    this.runtimes = marks.map((mark, i) => new Runtime(this.options.bundle, { mark, profiles: tmpdir() }, { sweeps: sweepsOn(this.options), log: join(this.dir, `runtime-${i}.log`), verify: !!this.options.verify, followNvdaFocus: !!this.options.followNvdaFocus, scrollAsNvda: !!this.options.scrollAsNvda }));
  }

  onTestEnd(test: TestCase, result: TestResult): void {
    const start = result.startTime.getTime();
    this.seen.push({ test, result, worker: result.parallelIndex, window: { title: test.titlePath().filter(Boolean).join(" > "), start, end: start + result.duration + 50 } });
  }

  async onEnd(): Promise<void> {
    const waited = Date.now();
    const stats = await Promise.all(this.runtimes.map(async (r) => { await r.ready.catch(() => 0); return r.drain(); }));
    for (const [i, r] of this.runtimes.entries()) if (r.failure) console.error(this.failureLine(i, r));
    const drainMs = Date.now() - waited;
    const emulator = readManifestOrNull(this.options.bundle);
    let flagged = 0, unassigned = 0, unheardKeys = 0;
    const silent: { title: string; nearly: NearlySilent }[] = [];
    const unreached: string[] = [];
    this.runtimes.forEach((runtime, worker) => {
      const mine = this.seen.filter((s) => s.worker === worker);
      const agreement = this.agreement(runtime);
      const owned = assign(runtime.records.filter((rec) => rec.kind !== "start"), mine.map((s) => s.window));
      unassigned += owned.unassigned;
      const missed = runtime.failure ? new Set<TestResult>() : notReached(mine, runtime.records);
      const heard = stats[worker]?.heard === undefined ? undefined : assignHeard(stats[worker]!.heard!, mine.map((s) => s.window));
      const elsewhere = heardElsewhere(mine.map((s) => ({ window: s.window, steps: s.result.steps })), stats[worker]?.heard);
      for (const { test, result, window } of mine) {
        const records = owned.byWindow.get(window) ?? [];
        const reached = !missed.has(result);      // a browser that was not reached was not heard at all, which is said in place of how much was
        const judged = { window, steps: result.steps, records, heard: heard?.get(window), workerRecords: runtime.records, runtimeFailed: !!runtime.failure };
        const unheard = neverHeard(judged, reached, elsewhere);
        const described = describe(window, [...records, ...unheard], emulator, { agreement, ...(runtime.failure ? { runtimeFailure: runtime.failure } : {}) });
        const nearly = reached ? judge(judged) : null;
        attach({ test, result }, withGap(described, window, { reached, nearly }), { reached, nearly });
        unheardKeys += unheard.length;
        if (!reached) unreached.push(window.title);
        flagged += described.flags.length;
        if (nearly) silent.push({ title: window.title, nearly });
      }
    });
    sayNamed(unreached.map((title) => `"${title}": ${browserNotReachedMessage}`), "did not reach their browser");
    sayNamed(silent.map(({ title, nearly }) => `"${title}": ${nearlySilentMessage(nearly)}`), "are nearly silent");
    if (this.options.scrollAsNvda && !this.runtimes.some((r) => r.records.some(isOfACall))) console.log(NOTHING_ASKED);
    this.write(stats, drainMs, { flagged, unassigned, unheardKeys, nearlySilent: silent.length, browserNotReached: unreached.length });
    await Promise.all(this.runtimes.map((r) => r.stop()));
  }

  /** What a runtime that failed means for its tests: one that never booted said nothing for any, one that stopped later is missing what it had not sent. */
  private failureLine(worker: number, runtime: Runtime): string {
    const [what, means] = runtime.bootMs ? ["did not reach the end of the run", "Speech it had not sent is missing from its tests."] : ["did not run", "No speech is attached for its tests."];
    return `foresay: runtime ${worker} ${what} (${runtime.failure}); see ${join(this.dir, `runtime-${worker}.log`)}. ${means}`;
  }

  private agreement(runtime: Runtime): Agreement {
    return withListError(agreementFor(this.supported, browserBuild(runtime.records)), this.supportedError);
  }

  /** When the browser's side came up, against when the worker's first test began: positive means the test began first, and what it did before then was not seen. */
  private startup(runtime: Runtime, worker: number): Record<string, number | string | null> {
    const first = Math.min(...this.seen.filter((s) => s.worker === worker).map((s) => s.window.start));
    const at = (what: string) => { const t = runtime.records.find((r) => r.kind === "start" && r.what === what)?.t; return t === undefined || !Number.isFinite(first) ? null : t - first; };
    return { treeSource: "devtools", chromium: browserBuild(runtime.records), agreement: this.agreement(runtime).line, treeSourceUpAfterFirstTestStartedMs: at("tree-source"), devtoolsAttachedAfterFirstTestStartedMs: at("devtools") };
  }

  private write(stats: DrainStats[], drainMs: number, { flagged, unassigned, unheardKeys, nearlySilent: nearlySilentTests, browserNotReached: browserNotReachedTests }: { flagged: number; unassigned: number; unheardKeys: number; nearlySilent: number; browserNotReached: number }): void {
    this.runtimes.forEach((r, i) => writeFileSync(join(this.dir, `records-${i}.json`), JSON.stringify(r.records, null, 1)));
    const lostEvents = stats.reduce((sum, s) => sum + (s.lostEvents ?? 0), 0);      // a runtime bundle of before counts none
    const run = { label: "predicted NVDA speech: run summary", supportedVersionsError: this.supportedError, wallMs: Date.now() - this.started, drainMs, workers: this.runtimes.map((r, i) => ({ bootMs: r.bootMs, startup: this.startup(r, i), ...stats[i], ...(r.failure ? { failure: r.failure } : {}) })), tests: this.seen.length, flags: flagged, lostEvents, unheardKeys, nearlySilentTests, browserNotReachedTests, recordsOutsideAnyTest: unassigned, ...(this.options.scrollAsNvda ? { scrollAsNvda: true } : {}) };      // a reading made with the option says so: the scoring gives it a second list figure (A11-1127)
    writeFileSync(join(this.dir, "run.json"), JSON.stringify(run, null, 2));
    const sweepsNotMade = stats.reduce((sum, s) => sum + (s.failedSweeps ?? 0) + (s.skippedSweeps ?? 0), 0);      // failed, and refused by the runtime's bound
    const gaps = [lostEvents ? `${lostEvents} events not told` : "", unheardKeys ? `${unheardKeys} ${unheardKeys === 1 ? "key" : "keys"} pressed and not heard` : "", sweepsNotMade ? `${sweepsNotMade} sweeps not made` : "", nearlySilentTests ? `${nearlySilentTests} ${nearlySilentTests === 1 ? "test" : "tests"} nearly silent` : "", browserNotReachedTests ? `${browserNotReachedTests} ${browserNotReachedTests === 1 ? "test" : "tests"} with no browser reached` : ""].filter(Boolean);
    const notTold = gaps.length ? `, ${gaps.join(", ")} (see run.json)` : "";
    console.log(`foresay: predicted NVDA speech attached to ${this.seen.length} tests, ${flagged} flags${notTold}; the runtime waited ${drainMs} ms at the end (${join(this.dir, "run.json")})`);
  }
}

/** What Foresay has to say of a test's own reading: that its browser was not reached, or that most of it is missing. */
interface Gap { reached: boolean; nearly: NearlySilent | null }

/** A test's output, with the warning of its gap where it has one. */
function withGap(described: Output, window: Window, { reached, nearly }: Gap): Output {
  if (!reached) return withWarning(described, window, browserNotReachedMessage, { browserNotReached: true });
  return nearly ? withNearlySilent(described, window, nearly) : described;
}

/** The records of the presses a test lost on their way to Foresay. Of a browser that was not reached there is none to claim: it was not heard at all. */
function neverHeard(judged: Judgement, reached: boolean, elsewhere: ReadonlySet<string>): RuntimeRecord[] {
  return reached ? unheardRecords(unheardOf(judged, elsewhere), judged.window.end, judged.heard?.[0]?.url ?? null) : [];
}

/** Puts a test's output on it: its attachments, and the annotations of its flags and of its gap. */
function attach({ test, result }: Pick<Seen, "test" | "result">, output: Output, { reached, nearly }: Gap): void {
  result.attachments.push(...attachments(output));
  test.annotations.push(...annotationsFor(output.flags), ...(nearly ? [nearlySilentAnnotation(nearly)] : []), ...(reached ? [] : [browserNotReachedAnnotation()]));
}

/** Each line, at most `MOST_NAMED` of them and then how many more tests `what`: the terminal is where a run that passed is read. */
function sayNamed(lines: string[], what: string): void {
  for (const line of lines.slice(0, MOST_NAMED)) console.error(`foresay: ${line}`);
  if (lines.length > MOST_NAMED) console.error(`foresay: and ${lines.length - MOST_NAMED} more tests ${what} (see their attachments and run.json).`);
}

/** Sweeps are on unless the config or ANNOUNCEMENT_EMULATOR_SWEEPS=0 says not: the second is how the cost of a sweep is measured without editing the config. */
function sweepsOn(options: ReporterOptions): boolean {
  return options.sweeps !== false && process.env.ANNOUNCEMENT_EMULATOR_SWEEPS !== "0";
}

function readManifestOrNull(bundle: string) {
  try { return readManifest(bundle); } catch { return null; }
}

