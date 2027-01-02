import type { RuntimeRecord } from "@a11ign/foresay/integration";
import { ANNOTATION } from "@a11ign/foresay/integration";

import { isChromium } from "./config.ts";
import { LAG_MS } from "./format.ts";
import type { Window } from "./format.types.ts";
import type { AnyStepHolds } from "./reached.types.ts";
import type { StepLike } from "./silence.types.ts";

/** The steps by which Playwright says a browser or a page was opened, as 1.65 and 1.66 title them and as older versions did. A test with none (an API test) asked for no browser. */
const OPENED_TITLE = /^(?:Launch browser|Launch persistent context|Create page|Fixture "page"|fixture: page|browserType\.launch(?:PersistentContext)?|browser(?:Context)?\.newPage)(?!\w)/;

/** An API test's requests, which use no page: `GET "/x"`, `Create request context`, and the older `apiRequestContext.get`. */
const REQUEST_TITLE = /^(?:(?:GET|POST|PUT|PATCH|DELETE|HEAD|Fetch)\b|(?:Create|Dispose) request context|apiRequest)/;

/** A `test.step` is titled by the team, so its title says nothing; the steps inside it are Playwright's. */
export const openedBrowser = (steps: readonly StepLike[] | undefined): boolean => anyStep(steps, (step) => step.category !== "test.step" && OPENED_TITLE.test(step.title ?? ""));

function anyStep(steps: readonly StepLike[] | undefined, holds: AnyStepHolds): boolean {
  return (steps ?? []).some((step) => holds(step) || anyStep(step.steps, holds));
}

/** Whether a test called a browser at all: any call of Playwright's API that is not a request. */
const calledBrowser = (steps: readonly StepLike[] | undefined): boolean => anyStep(steps, (step) => step.category === "pw:api" && !REQUEST_TITLE.test(step.title ?? ""));

/** What one test is judged by: its Playwright worker process, its steps, its project's `use` and when it ran. */
export interface Ran {
  test: { parent?: { project(): { use?: object } | undefined } };
  result: { workerIndex: number; steps?: readonly StepLike[] };
  window: Window;
}

/**
 * The tests of one runtime that used a chromium browser the runtime never reached (A11-945): its worker's browser was not found, or was not proven to be its own, so nothing is predicted for them and each says so.
 * A Firefox or WebKit project and a test that used no browser are not judged. `tests` are all those of the runtime's worker slot, which a restarted worker process shares.
 */
export function notReached<T extends Ran>(tests: readonly T[], records: readonly RuntimeRecord[]): Set<T["result"]> {
  const processes = new Map<number, T[]>();
  for (const ran of tests) processes.set(ran.result.workerIndex, [...(processes.get(ran.result.workerIndex) ?? []), ran]);
  const missed = [...processes.values()].filter((of) => !reachedDuring(of, records)).flatMap(usingABrowser);
  return new Set(missed.filter((t) => isChromium(t.test.parent?.project()?.use ?? {})).map((t) => t.result));
}

/** The tests of one worker process that used a browser: each that opened one or a page, and each after the first of those that calls it (a page shared from `beforeAll` or a worker fixture is opened in one test's steps only). */
function usingABrowser<T extends Ran>(tests: readonly T[]): T[] {
  let isOpen = false;
  return [...tests].sort((a, b) => a.window.start - b.window.start).filter((t) => {
    const isOpened = openedBrowser(t.result.steps);
    isOpen ||= isOpened;
    return isOpened || (isOpen && calledBrowser(t.result.steps));
  });
}

/** Whether the runtime reached a browser from the first test of one worker process to the end of its last: a process launches its browser once, so its later tests have no record of their own. */
function reachedDuring(tests: readonly Ran[], records: readonly RuntimeRecord[]): boolean {
  const from = Math.min(...tests.map((t) => t.window.start));
  const until = Math.max(...tests.map((t) => t.window.end)) + LAG_MS;
  return records.some((r) => r.kind === "start" && r.what === "tree-source" && r.t >= from && r.t <= until);
}

/** What a reader is told, in the text, the annotation and the terminal. */
export const browserNotReachedMessage = "Foresay did not reach this test's browser, so no speech is predicted here. Do not read this as a page with nothing to announce.";

export const browserNotReachedAnnotation = () => ({ type: ANNOTATION, description: `browser-not-reached: ${browserNotReachedMessage}` });
