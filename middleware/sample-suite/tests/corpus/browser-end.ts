/**
 * Whether the browser itself crashed under a test (A11-1191): its page crashed, or its process ended. Told by the browser's own events, never by the words of an error.
 * corpus.spec.ts watches from before the first open to the test's end and attaches what was noted, also where the test threw; agreement/browser_crash.py reads it, and the page is read again.
 * Nothing here knows about a screen reader.
 */
import type { Browser, BrowserContext, Page } from "@playwright/test";

import type { BrowserEnd, BrowserEndWatch, CrashListeners, ForgetTabs, Noted, PhaseNow, StopListening } from "./browser-end.types.ts";
import { forgetEndedTabs, isEndedForMemory } from "./memory.ts";

const tabs: ForgetTabs = {};

/** open.ts, once the page is at rest: a tab that crashed before now was opened again, and its reading is whole. Where no watch runs (the structure and large projects) there is nothing to forget. */
export function pageOpened(): void {
  tabs.forget?.();
}

export function watchBrowserEnd(browser: Browser, context: BrowserContext, phase: PhaseNow): BrowserEndWatch {
  forgetEndedTabs();
  const noted: Noted = { ends: [] };
  const stop = listenForEnds(browser, context, listenersNoting(noted, phase));
  tabs.forget = () => { noted.ends = noted.ends.filter((end) => end.ended !== "page"); };
  return { take: () => takeNoted(noted, stop) };
}

function takeNoted(noted: Noted, stop: StopListening): BrowserEnd[] {
  delete tabs.forget;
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
