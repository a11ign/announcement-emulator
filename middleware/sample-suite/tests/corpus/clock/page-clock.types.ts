import type { BrowserContext, CDPSession, Page } from "@playwright/test";

import type { Foresay } from "./foresay-clock.types.ts";

export type Policy = "advance" | "pauseIfNetworkFetchesPending";

/** How long the walk waits for what may never come. Each is there for a test to shorten; a reading gives none. */
export type HeldBounds = {
  /** of the computer's time: a step the browser has not ended by then goes on without its files */
  stepGuardMs?: number;
  /** of the computer's time: a file that has not come whole by then holds up those after it no longer */
  answerGuardMs?: number;
  /** of the page's time: Playwright's own limit of a `goto` */
  loadLimitMs?: number;
};

export type Wake = () => void;

export type IsStillNeeded = () => boolean;

export type Tracked<T> = { done: Promise<T>; isOver: () => boolean; };

export type Limit = { until: number; ms: number; };

export type Drawing = { last: Promise<unknown>; };

export type Work<T> = () => Promise<T>;

export type Marks = { marks: string[]; };

/** What a page's clock is made of: the `page`, its `cdp` session, `foresay`, the time it is at the `start`, and the `bounds`. */
export type ClockGiven = { page: Page; cdp: CDPSession; foresay: Foresay | undefined; start: number; bounds: Required<HeldBounds>; };

/** Playwright's `use` of a fixture that is a page. */
export type Use = (page: Page) => Promise<void>;

export type Fixtures = { context: BrowserContext; };
