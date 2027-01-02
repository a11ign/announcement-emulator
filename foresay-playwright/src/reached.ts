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

/**
 * The steps that are lost to a Foresay that was not listening yet: a key pressed or typed, and a page's content loaded, by Playwright's titles and by the older ones. `Create page` is not one: it loads nothing, and in a
 * run that loses nothing it can come before Foresay listens. `Fill` presses no key.
 */
const HEARD_TITLE = /^(?:Press\b|Type\b|Key down\b|Navigate\b|Set content\b|Reload\b|Go back\b|Go forward\b|(?:keyboard|locator|page|frame|frameLocator)\.(?:press|pressSequentially|type|down|goto|setContent|reload|goBack|goForward)\()/;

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
  const missed = byProcess(tests).filter((of) => !reachedDuring(of, records)).flatMap(usingABrowser);
  return new Set(missed.filter(isOnChromium).map((t) => t.result));
}

/**
 * Which of `tests`, those of one runtime, pressed a key or opened a page before Foresay was listening to their worker process's browser (A11-1233), each with how many milliseconds before, by the runtime's `records`:
 * it can reach a browser seconds after the process's first test began, and what was done until then is not predicted. Each step is judged by its own start, so a test that only began earlier is not named, and a
 * browser never reached is `notReached`'s.
 */
export function startedLate<T extends Ran>(tests: readonly T[], records: readonly RuntimeRecord[]): Map<T["result"], number> {
  return new Map(byProcess(tests).flatMap((of) => lateInProcess(of, records)));
}

/** The late ones of `tests`, one worker process's, by the runtime's `records`: each result with its milliseconds. A test with no step that is heard is late by less than nothing. */
function lateInProcess<T extends Ran>(tests: readonly T[], records: readonly RuntimeRecord[]): [T["result"], number][] {
  const listening = listeningFrom(tests, records);
  if (listening === null) return [];
  const lateness = tests.filter(isOnChromium).map((ran): [T["result"], number] => [ran.result, listening - firstHeardStep(ran.result.steps)]);
  return lateness.filter(([, lateByMs]) => lateByMs > 0);
}

/** Whether `ran` ran in a chromium project. */
const isOnChromium = (ran: Ran) => isChromium(ran.test.parent?.project()?.use ?? {});

/** The `tests` by the Playwright worker process that ran them. */
function byProcess<T extends Ran>(tests: readonly T[]): T[][] {
  const processes = new Map<number, T[]>();
  for (const ran of tests) processes.set(ran.result.workerIndex, [...(processes.get(ran.result.workerIndex) ?? []), ran]);
  return [...processes.values()];
}

/** When the runtime first reached the browser of one worker process, by the `devtools` record of `records` in the time of its `tests`, or null where there is none. */
function listeningFrom(tests: readonly Ran[], records: readonly RuntimeRecord[]): number | null {
  const { from, until } = spanOf(tests);
  const times = records.filter((r) => r.kind === "start" && r.what === "devtools" && r.t >= from && r.t <= until).map((r) => r.t);
  return times.length > 0 ? Math.min(...times) : null;
}

/** When the first of `steps`, at any depth, that Foresay has to be listening for began, or Infinity where none is. */
function firstHeardStep(steps: readonly StepLike[] = []): number {
  return Math.min(Infinity, ...steps.map(heardFrom));
}

/** When `step` began, where Foresay has to hear it, and else the first inside it that it has to. Only a call of Playwright's API is judged by its title: the team titles a `test.step`, and an `expect` by its message. */
function heardFrom(step: StepLike): number {
  const isHeard = step.category === "pw:api" && HEARD_TITLE.test(step.title ?? "");
  return isHeard && step.startTime ? step.startTime.getTime() : firstHeardStep(step.steps);
}

/** From the start of the first of `tests` to the end of the last, with the lag after it. */
const spanOf = (tests: readonly Ran[]) => ({ from: Math.min(...tests.map((t) => t.window.start)), until: Math.max(...tests.map((t) => t.window.end)) + LAG_MS });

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
  const { from, until } = spanOf(tests);
  return records.some((r) => r.kind === "start" && r.what === "tree-source" && r.t >= from && r.t <= until);
}

/** What a reader is told, in the text, the annotation and the terminal. */
export const browserNotReachedMessage = "Foresay did not reach this test's browser, so no speech is predicted here. Do not read this as a page with nothing to announce.";

export const browserNotReachedAnnotation = () => ({ type: ANNOTATION, description: `browser-not-reached: ${browserNotReachedMessage}` });

export const lateStartMessage = (lateByMs: number) => `Foresay started listening ${(Math.ceil(lateByMs / 100) / 10).toFixed(1)} s after this test first pressed a key or opened a page, so what the test did before then is not predicted here.`;

export const lateStartAnnotation = (lateByMs: number) => ({ type: ANNOTATION, description: `late-start: ${lateStartMessage(lateByMs)}` });
