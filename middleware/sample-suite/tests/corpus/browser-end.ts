/**
 * Whether the browser itself crashed under a test (A11-1191): its page crashed, or its process ended. Told by the browser's own events, never by the words of an error.
 * corpus.spec.ts watches from before the first open to the test's end and attaches what was noted, also where the test threw; agreement/browser_crash.py reads it, and the page is read again.
 * Nothing here knows about a screen reader.
 */
import type { Browser, BrowserContext, Page } from "@playwright/test";

import type { BrowserEnd, BrowserEndWatch, CrashListeners, ForgetTabs, Noted, PhaseNow, StopListening } from "./browser-end.types.ts";
import { forgetEndedTabs, isEndedForMemory } from "./memory.ts";

const tabs: ForgetTabs = {};

/**
 * open.ts, as it opens the crashed tab `page` again in a new one before anything was read of it: that crash spoiled nothing (the ticket's Decision of 2026-12-31). The tab and not the time says which crash, since the browser may tell
 * of it only after the load has failed. Every crash open.ts does not answer with a new tab stays noted. Where no watch runs (the structure and large projects) there is nothing to forget.
 */
export function openingAgain(page: Page): void {
  tabs.forget?.(page);
}

export function watchBrowserEnd(browser: Browser, context: BrowserContext, phase: PhaseNow): BrowserEndWatch {
  forgetEndedTabs();
  const noted: Noted = { ends: [], reopened: new Set() };
  const stop = listenForEnds(browser, context, listenersNoting(noted, phase));
  tabs.forget = (page) => { noted.reopened.add(page); };
  return { take: () => takeNoted(noted, stop) };
}

function takeNoted({ ends, reopened }: Noted, stop: StopListening): BrowserEnd[] {
  delete tabs.forget;
  stop();
  return isEndedForMemory() ? [] : ends.filter(({ page }) => !page || !reopened.has(page)).map(({ end }) => end);
}

function listenersNoting(noted: Noted, phase: PhaseNow): CrashListeners {
  const began = Date.now();
  const note = (ended: BrowserEnd["ended"], page?: Page) => { noted.ends.push({ end: { ended, atMs: Date.now() - began, phase: phase() }, page }); };
  return { crashed: (page) => { note("page", page); }, disconnected: () => { note("browser"); } };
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
