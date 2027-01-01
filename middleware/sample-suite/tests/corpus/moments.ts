import type { Page } from "@playwright/test";

import { now } from "./clock/page-clock.ts";
import type { Age, Moments, Step } from "./moments.types.ts";

/**
 * A11-1230: the box reads a page that goes on by itself (a text that types itself, a carousel, a counter), and what it heard is what the page showed at its age then. A page's entry holds those ages as `moments`
 * (agreement/capture_viewport.py), and each walk notes the age at which it made the same steps (`test-moments.json`, which agreement/step_ages.py sets beside the box's).
 */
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

/** The ages of one test's walk. A page with no `moments` notes none. */
export class Pace {
  readonly ages: Age[] = [];
  private readonly moments: Moments | undefined;

  constructor(moments?: Moments) {
    this.moments = moments;
  }

  /** Notes the age of `page` as it comes to `step`. */
  async reach(page: Page, step: Step): Promise<void> {
    const age = ageOf(page);
    if (age === undefined || !this.moments) return;
    const asked = askedAge(this.moments, step);
    const made = typeof step === "string" ? { step } : { step: "tab" as const, press: step.press };
    this.ages.push({ ...made, ...(asked !== undefined && { asked }), age });
  }
}
