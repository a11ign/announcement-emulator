import type { Phase } from "./memory.types.ts";

export type BrowserEnd = { ended: "page" | "browser"; atMs: number; phase: Phase; };

export type BrowserEndWatch = {
  /** What was noted, and ends the watch. A tab the memory limit ended is no crash (memory.ts). */
  take: () => BrowserEnd[];
};

export type PhaseNow = () => Phase;

export type Noted = { ends: BrowserEnd[]; };

export type ForgetTabs = { count?: () => number; forgetSince?: (from: number) => void; };

export type StopListening = () => void;

export type WatchedBrowser = { watch?: BrowserEndWatch; };

export type CrashListeners = { crashed: () => void; disconnected: () => void; };
