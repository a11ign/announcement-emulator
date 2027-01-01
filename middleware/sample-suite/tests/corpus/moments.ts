import type { Page } from "@playwright/test";

import { isPageClockHeld, now } from "./clock/page-clock.ts";
import type { Age, Moments, Step } from "./moments.types.ts";
import { agreementRun } from "./reading.ts";

/**
 * A11-1230: the box reads a page that goes on by itself (a text that types itself, a carousel, a counter), and what it heard is what the page showed at its age then. A page's entry holds those ages as `moments`
 * (agreement/capture_viewport.py), and each walk notes the age at which it made the same steps (`test-moments.json`, which agreement/step_ages.py sets beside the box's).
 * In an agreement run that holds the page's clock, the walk is paced: it waits, in the page's own time, until the page has the box's age before each step. A step whose age has passed is made at once, and a wait for a
 * reading comes first, as it did. No other run is paced: by the real clock the ages would cost minutes a page.
 */
export const isPacedRun = isPageClockHeld && agreementRun;
/**
 * How much of the computer's time a paced test is allowed for each ms of the page's it waits through: a step of the page's time (STEP_MS) is drawn and told to Foresay, which on a busy computer takes longer than the step.
 * Only the guard of a test that hangs.
 */
const ALLOWED_PER_PAGE_MS = 4;

/**
 * What a paced walk by `moments`, of at most `presses` presses of Tab, adds to its test's time limit: the ages it waits for, on the three loads a page can have.
 */
export function allowanceMs(moments: Moments, presses: number): number {
  const { lists = 0, escape = 0, typing = 0 } = moments;
  return ALLOWED_PER_PAGE_MS * (lists + (askedAge(moments, { press: presses - 1 }) ?? 0) + Math.max(escape, typing));
}

const loadedAt = new WeakMap<Page, number>();

/** `page` has just loaded: its age counts from here, as the box's does from its latest load (two_readers/moments.py `loads`). A load the page makes by itself is not counted, as the box counts none. */
export const noteLoad = (page: Page): void => { loadedAt.set(page, now(page)); };

/** The age of `page` since `noteLoad`, in ms of its own time; none for a page that was never noted. */
export const ageOf = (page: Page): number | undefined => {
  const loaded = loadedAt.get(page);
  return loaded === undefined ? undefined : now(page) - loaded;
};

/** The age at which the box made `step`, from its `moments`; past its last press of Tab, its walk goes on at its median gap. */
export function askedAge(moments: Moments, step: Step): number | undefined {
  if (typeof step === "string") return moments[step];
  const { tabs = [], tabGap = 0 } = moments;
  const last = tabs.at(-1);
  return tabs[step.press] ?? (last === undefined ? last : last + (step.press - tabs.length + 1) * tabGap);
}

/** Lets the page's time go on until `page` has the age `asked`; one that has it is not waited for. */
async function waitForAge(page: Page, asked: number): Promise<void> {
  const left = asked - (ageOf(page) ?? asked);
  if (left > 0) await page.waitForTimeout(left);
}

/** The pace and the ages of one test's walk. A page with no `moments` is not paced, and notes none. */
export class Pace {
  readonly ages: Age[] = [];
  readonly moments: Moments | undefined;
  private readonly isPaced: boolean;

  /** `moments` are the page's; `isPaced` says whether the walk waits for them. */
  constructor(moments?: Moments, isPaced = isPacedRun) {
    this.moments = moments;
    this.isPaced = isPaced && moments !== undefined;
  }

  /** Whether the box loaded the page again between its walk and Escape, and this walk is to do as it did. */
  get reloadsBeforeEscape(): boolean {
    return this.isPaced && !!this.moments?.reloadedBeforeEscape;
  }

  /** The wait after a second load, before `next`: none where the walk then waits for the age of `next`, which may be sooner than `otherwise` ms after the load. */
  settleMs(next: Step, otherwise: number): number {
    const isWaitedFor = !!this.moments && this.isPaced && askedAge(this.moments, next) !== undefined;
    return isWaitedFor ? 0 : otherwise;
  }

  /** How long after its load a page that turns is waited for, where `thenMs` more pass before its lists: to the box's age there where the walk is paced, and `otherwise` ms at most. A longer wait would make every later step after the box's (18170, A11-1230). */
  turningCapMs(otherwise: number, thenMs: number): number {
    const asked = this.isPaced && this.moments ? askedAge(this.moments, "lists") : undefined;
    return asked === undefined ? otherwise : Math.min(otherwise, Math.max(0, asked - thenMs));
  }

  /** Where the walk is paced, waits until `page` has the box's age at `step`; then notes the age the step is made at. */
  async reach(page: Page, step: Step): Promise<void> {
    if (!this.moments || ageOf(page) === undefined) return;
    const asked = askedAge(this.moments, step);
    if (asked !== undefined && this.isPaced) await waitForAge(page, asked);
    const age = ageOf(page) ?? 0;
    const made = typeof step === "string" ? { step } : { step: "tab" as const, press: step.press };
    this.ages.push({ ...made, ...(asked !== undefined && { asked }), age });
  }
}
