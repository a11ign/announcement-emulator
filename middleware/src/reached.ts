import { isChromium } from "./config.ts";
import { LAG_MS, type Window } from "./format.ts";
import { ANNOTATION } from "./label.ts";
import type { RuntimeRecord } from "./runtime.ts";
import type { StepLike } from "./silence.ts";

/** The steps by which Playwright says a browser or a page was opened, as 1.65 and 1.66 title them and as older versions did. A test with none (an API test) asked for no browser. */
const OPENED_TITLE = /^(?:Launch browser|Launch persistent context|Create page|Fixture "page"|fixture: page|browserType\.launch(?:PersistentContext)?|browser(?:Context)?\.newPage)(?!\w)/;

export function openedBrowser(steps: readonly StepLike[] | undefined): boolean {
  return (steps ?? []).some((step) => OPENED_TITLE.test(step.title ?? "") || openedBrowser(step.steps));
}

/** What one test is judged by: its Playwright worker process, its steps, its project's `use` and when it ran. */
export interface Ran {
  test: { parent?: { project(): { use?: object } | undefined } };
  result: { workerIndex: number; steps?: readonly StepLike[] };
  window: Window;
}

/** Whether the runtime reached a browser from the first test of one worker process to the end of its last: a process launches its browser once, so its later tests have no record of their own. */
function reachedDuring(tests: readonly Ran[], records: readonly RuntimeRecord[]): boolean {
  const from = Math.min(...tests.map((t) => t.window.start));
  const until = Math.max(...tests.map((t) => t.window.end)) + LAG_MS;
  return records.some((r) => r.kind === "start" && r.what === "tree-source" && r.t >= from && r.t <= until);
}

/**
 * The tests of one runtime that opened a chromium browser the runtime never reached (A11-945): its worker's browser was not found, or was not proven to be its own, so nothing is predicted for them and each says so.
 * A Firefox or WebKit project and a test that opened no browser are not judged. `tests` are all those of the runtime's worker slot, which a restarted worker process shares.
 */
export function notReached<T extends Ran>(tests: readonly T[], records: readonly RuntimeRecord[]): Set<T["result"]> {
  const processes = new Map<number, T[]>();
  for (const ran of tests) processes.set(ran.result.workerIndex, [...(processes.get(ran.result.workerIndex) ?? []), ran]);
  const missed = [...processes.values()].filter((of) => !reachedDuring(of, records)).flat();
  return new Set(missed.filter((t) => openedBrowser(t.result.steps) && isChromium(t.test.parent?.project()?.use ?? {})).map((t) => t.result));
}

/** What a reader is told, in the text, the annotation and the terminal. */
export const browserNotReachedMessage = "Foresay did not reach this test's browser, so no speech is predicted here. Do not read this as a page with nothing to announce.";

export const browserNotReachedAnnotation = () => ({ type: ANNOTATION, description: `browser-not-reached: ${browserNotReachedMessage}` });
