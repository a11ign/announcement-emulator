import type { Browser, BrowserContext, TestInfo } from "@playwright/test";

export type Processes = Map<number, { ppid: number; name: string; }>;

/** `renderer` is the largest one (Pss and swap), `rendererRss` the largest resident one; `browser` and `copy` are sums. All in MB. */
export type Sizes = { renderer: number; rendererRss: number; browser: number; copy: number; };

/** `renderers` is each renderer with what the limit reads of it. */
export type Sample = Sizes & { renderers: { pid: number; mb: number; }[]; copyProcesses: Record<string, number>; };

export type BrowserProcess = { id: number; type: string; };

export type Phase = "load" | "before the Tab walk" | "Tab walk" | "after the Tab walk";
type Peak = { mb: number; atS: number; phase: Phase; };

export type Report = {
  workers: number; limitMb: number; samples: number; failedSamples: number; lastFailure?: string;
  peak: Partial<Record<keyof Sizes, Peak>>;
  /** The first and the last sample taken while the Tab walk ran. */
  tabWalk: { start: Sizes | null; end: Sizes | null; };
  /** How many processes of each name the copy held at its peak, so that it can be seen that the runtime and its readers are in it. */
  copyProcesses: Record<string, number>;
  /** The first tab found over the limit; in a limited copy, the copy's limit, where the kernel ended this page's tab at it. */
  overLimit?: { mb: number; atS: number; phase: Phase; };
};

/** The limit the copy is held to: its size, the group's `memory.events`, the folder the open page of each test is noted in, and the pages that are not to be opened (agreement/copy_limit.py). */
export type CopyLimit = { limitMb: number; events: string; notes: string; over: string[]; };

export type Watch = { browser: Browser; context: BrowserContext; info: TestInfo; address: string; limitMb?: number; root?: string; everyMs?: number; copy?: CopyLimit; };

export type MemoryProbe = { finish: () => Promise<void>; };

export type TabWalk = { state: "not begun" | "under way" | "done"; };

export type At = { atS: number; phase: Phase; };

export type WatchCopyResult = () => boolean;

export type OpenSessionResult = { unavailable: string; };
