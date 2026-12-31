import type { Page } from "@playwright/test";

import type { Left, Stop } from "./left.types.ts";

// Whether the test's page went away between the end of its load and the end of the Tab walk (A11-1153). A page can leave by itself: a saved page sent itself to another address after 150 s with no input, the server
// answered 404, and every Tab was pressed on an empty document. Nothing here knows about a screen reader.
// open.ts starts the watch once the page is at rest, corpus.spec.ts stops it after the walk's last Tab, and walk-start.ts stops it before the loop's own second load.

let notes: Left[] = [];
let stop: Stop | undefined;

export function watchForLeaving(page: Page): void {
  stopWatching();
  const began = Date.now();
  const note = (kind: Left["kind"]) => () => { notes.push({ kind, atMs: Date.now() - began }); };
  // `domcontentloaded` and not `framenavigated`: a change of address within one document fires the latter too, and only another document fires this (an error page included)
  const closed = note("closed"), crashed = note("crashed"), replaced = note("another-document");
  page.on("close", closed).on("crash", crashed).on("domcontentloaded", replaced);
  stop = () => { page.off("close", closed).off("crash", crashed).off("domcontentloaded", replaced); };
}

/** Stops the watch, where one runs. What it noted is kept. */
export function stopWatching(): void {
  stop?.();
  stop = undefined;
}

/** What was noted since the last call, and ends the watch. */
export function takeNotes(): Left[] {
  stopWatching();
  const taken = notes;
  notes = [];
  return taken;
}
