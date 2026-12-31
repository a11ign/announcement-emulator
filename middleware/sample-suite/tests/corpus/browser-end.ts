/**
 * Whether the browser itself crashed under a test (A11-1191): its page crashed, or its process ended. Told by the browser's own events, never by the words of an error.
 * corpus.spec.ts watches from before the first open to the test's end and attaches what was noted, also where the test threw; agreement/browser_crash.py reads it, and the page is read again.
 * Nothing here knows about a screen reader.
 */
import type { Browser, BrowserContext, Page } from "@playwright/test";

import type { BrowserEnd, BrowserEndWatch, CrashListeners, ForgetTabs, Noted, PhaseNow, StopListening } from "./browser-end.types.ts";
import { forgetEndedTabs, isEndedForMemory } from "./memory.ts";

const tabs: ForgetTabs = {};

/** How much the running watch has noted: what open.ts hands back to `pageOpened`. */
export function endsNoted(): number {
  return tabs.count?.() ?? 0;
}

/**
 * open.ts, once the page is at rest: a tab that crashed while it was being opened was opened again, and its reading is whole. What was noted before (`notedBefore`, `endsNoted`) stays: a second load (walk-start.ts) does not
 * make whole what was read before it. Where no watch runs (the structure and large projects) there is nothing to forget.
 */
export function pageOpened(notedBefore: number): void {
  tabs.forgetSince?.(notedBefore);
}

export function watchBrowserEnd(browser: Browser, context: BrowserContext, phase: PhaseNow): BrowserEndWatch {
  forgetEndedTabs();
  const noted: Noted = { ends: [] };
  const stop = listenForEnds(browser, context, listenersNoting(noted, phase));
  tabs.count = () => noted.ends.length;
  tabs.forgetSince = (from) => { noted.ends = noted.ends.filter((end, at) => at < from || end.ended !== "page"); };
  return { take: () => takeNoted(noted, stop) };
}

function takeNoted(noted: Noted, stop: StopListening): BrowserEnd[] {
  delete tabs.count;
  delete tabs.forgetSince;
  stop();
  return isEndedForMemory() ? [] : noted.ends;
}

function listenersNoting(noted: Noted, phase: PhaseNow): CrashListeners {
  const began = Date.now();
  const note = (ended: BrowserEnd["ended"]) => () => { noted.ends.push({ ended, atMs: Date.now() - began, phase: phase() }); };
  return { crashed: note("page"), disconnected: note("browser") };
}

function listenForEnds(browser: Browser, context: BrowserContext, { crashed, disconnected }: CrashListeners): StopListening {
  const listen = (page: Page) => { page.on("crash", crashed); };
  for (const page of context.pages()) listen(page);
  context.on("page", listen);
  browser.on("disconnected", disconnected);
  return () => {
    context.off("page", listen);
    browser.off("disconnected", disconnected);
    for (const page of context.pages()) page.off("crash", crashed);
  };
}
