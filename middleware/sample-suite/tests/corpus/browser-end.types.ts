import type { Page } from "@playwright/test";

import type { Phase } from "./memory.types.ts";

export type BrowserEnd = { ended: "page" | "browser"; atMs: number; phase: Phase; };

export type BrowserEndWatch = {
  /** What was noted, and ends the watch. A tab the memory limit ended is no crash (memory.ts). */
  take: () => BrowserEnd[];
};

export type PhaseNow = () => Phase;

/** An end as noted, with the tab it was of where it was a tab's. */
export type NotedEnd = { end: BrowserEnd; page?: Page; };

export type Noted = { ends: NotedEnd[]; reopened: Set<Page>; };

export type ForgetTabs = { forget?: (page: Page) => void; };

export type StopListening = () => void;

export type WatchedBrowser = { watch?: BrowserEndWatch; };

export type CrashListeners = { crashed: (page: Page) => void; disconnected: () => void; };
