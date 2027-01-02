import { createHash } from "node:crypto";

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
 * The fleet's 150 stops begin where its walk begins, which on some pages is one stop after this walk's first (A11-761: 18148, 18173). Its last stop is then this walk's 151st, which a walk of 150 never made, so that stop had no counterpart
 * (stop 149, on 11 development pages in both builds). Stops past what the fleet walked are in no figure (measure.py), so the margin costs nothing where the starts agree (walk.ts `MAX_STOPS`).
 */
export const START_MARGIN = 10;
/**
 * How much of the computer's time a paced test is allowed for each ms of the page's it waits through: a step of the page's time (STEP_MS) is drawn and told to Foresay, which on a busy computer takes longer than the step.
 * Only the guard of a test that hangs.
 */
const ALLOWED_PER_PAGE_MS = 4;

/**
 * What a paced walk by `moments`, of at most `presses` presses of Tab, adds to its test's time limit: the ages it waits for, on the three loads a page can have.
 */
export function allowanceMs(moments: Moments, presses: number): number {
  const { reads = 0, lists = 0, escape = 0, typing = 0 } = moments;
  return ALLOWED_PER_PAGE_MS * (reads + lists + (askedAge(moments, { press: presses - 1 }) ?? 0) + Math.max(escape, typing));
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

/**
 * What the focus of `page` is on, named as the box's focus log names it (screenreader-worker `browser-session.ts` `FOCUS_EVENT_NAME_OF`, whose log holds no role): "" where nothing has it.
 */
const focusedName = (page: Page): Promise<string> => page.evaluate(() => {
  const element = document.activeElement as HTMLInputElement | null;
  if (!element || element === document.body) return "";
  return (element.getAttribute("aria-label") || element.labels?.[0]?.textContent?.trim() || element.placeholder || element.getAttribute("title") || element.id || element.tagName).slice(0, 60);
});

/** A `name` as `starts` holds it, so that no word of the page is in a pages file. */
export const digestOf = (name: string): string => createHash("sha1").update(name).digest("hex").slice(0, 12);

/** The first of the walk's presses from which its `landings` are all of the box's `starts`: none while the walk has made too few presses to tell. */
const shiftOf = (landings: string[], starts: string[]): number | undefined => {
  const first = landings.slice(0, START_MARGIN).findIndex((_, at) => starts.every((start, on) => landings[at + on] === start));
  return first === -1 ? undefined : first;
};

/** Lets the page's time go on until `page` has the age `asked`; one that has it is not waited for. */
async function waitForAge(page: Page, asked: number): Promise<void> {
  const left = asked - (ageOf(page) ?? asked);
  if (left > 0) await page.waitForTimeout(left);
}

/** The pace and the ages of one test's walk. A page with no `moments` is not paced, and notes none. */
export class Pace {
  private readonly made: Age[] = [];
  readonly moments: Moments | undefined;
  private readonly isPaced: boolean;
  /** how many presses this walk made before the box's first; none until one lands where that did */
  private shift: number | undefined;
  private readonly landings: string[] = [];

  /** The steps made so far, each press of Tab with the box's number for it where that is another. */
  get ages(): Age[] {
    const { shift } = this;
    return this.made.map((age) => (shift && age.press !== undefined ? { ...age, box: age.press - shift } : age));
  }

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

  /**
   * After the walk's `press` of Tab on `page`: the box's press 0 is the first of this walk's presses from which it lands where the box's first presses did (`shiftOf`; A11-761: this walk can start one stop before the
   * box's). A walk that matches nothing in its first START_MARGIN presses keeps the press number. Gives the ms from now at which the box asked NVDA+Tab of this stop: none where its records give none, where that age
   * has passed, and while no press is yet known to be the box's first.
   */
  async landed(page: Page, press: number): Promise<number | undefined> {
    const starts = this.moments?.starts ?? [];
    const isSought = starts.length > 0 && press < START_MARGIN + starts.length - 1;
    if (isSought) await this.seekStart(page, starts);
    const isNotYetTheBoxs = isSought && press < START_MARGIN && this.shift === undefined;
    return isNotYetTheBoxs ? undefined : this.askedInMs(page, press - (this.shift ?? 0));
  }

  private async seekStart(page: Page, starts: string[]): Promise<void> {
    this.landings.push(digestOf(await focusedName(page)));
    this.shift = shiftOf(this.landings, starts);
  }

  private askedInMs(page: Page, boxPress: number): number | undefined {
    const age = ageOf(page);
    const asked = this.moments?.asks?.[boxPress];
    if (age === undefined || typeof asked !== "number" || !this.isPaced) return undefined;
    return asked > age ? asked - age : undefined;
  }

  /** Where the walk is paced, waits until `page` has the box's age at `step`; then notes the age the step is made at. */
  async reach(page: Page, step: Step): Promise<void> {
    if (!this.moments || ageOf(page) === undefined) return;
    const boxed = typeof step === "string" ? step : { press: step.press - (this.shift ?? 0) };
    const asked = askedAge(this.moments, boxed);
    if (asked !== undefined && this.isPaced) await waitForAge(page, asked);
    const age = ageOf(page) ?? 0;
    const made = typeof step === "string" ? { step } : { step: "tab" as const, press: step.press };
    this.made.push({ ...made, ...(asked !== undefined && { asked }), age });
  }
}
