// Whether the browser itself crashed under a test (A11-1191): its page crashed, or its process ended. Told by the browser's own events, never by the words of an error.
// corpus.spec.ts watches from before the first open to the test's end and attaches what was noted, also where the test threw; agreement/browser_crash.py reads it, and the page is read again.
// Nothing here knows about a screen reader.
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { endedForMemory, forgetEndedTabs, type Phase } from "./memory.ts";

export type BrowserEnd = { ended: "page" | "browser"; atMs: number; phase: Phase };
export type BrowserEndWatch = {
  /** What was noted, and ends the watch. A tab the memory limit ended is no crash (memory.ts). */
  take: () => BrowserEnd[];
};

let forgetTabs: (() => void) | undefined;

/** open.ts, once the page is at rest: a tab that crashed before now was opened again, and its reading is whole. Where no watch runs (the structure and large projects) there is nothing to forget. */
export function pageOpened(): void {
  forgetTabs?.();
}

export function watchBrowserEnd(browser: Browser, context: BrowserContext, phase: () => Phase): BrowserEndWatch {
  forgetEndedTabs();      // a tab an earlier test of the worker lost to its memory says nothing of this one
  const began = Date.now();
  let ends: BrowserEnd[] = [];
  const note = (ended: BrowserEnd["ended"]) => () => { ends.push({ ended, atMs: Date.now() - began, phase: phase() }); };
  const crashed = note("page"), disconnected = note("browser");
  const listen = (page: Page) => { page.on("crash", crashed); };
  context.pages().forEach(listen);
  context.on("page", listen);
  browser.on("disconnected", disconnected);
  forgetTabs = () => { ends = ends.filter((end) => end.ended !== "page"); };
  return {
    take: () => {
      forgetTabs = undefined;
      context.off("page", listen);
      browser.off("disconnected", disconnected);      // the worker's browser outlives the test
      for (const page of context.pages()) page.off("crash", crashed);
      return endedForMemory() ? [] : ends;
    },
  };
}
