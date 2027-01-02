import type { Page } from "@playwright/test";

export type Pressed = { type: string; key: string; cancelled: boolean; };
/** What a scroll to a field is made on: its `page`, and whether the run is one a reading is compared in. */
export type Scrolled = { page: Page; isAgreement: boolean; };

/** What a test attaches as `test-field.json`. `unfocused`: neither the field nor anything around it takes the focus. `isAtLimit`: the page was still changing when the wait before the focus reached its limit (landing/landing.ts). */
export type FieldReach = { reached: "none" | "focused" | "unfocused"; isAtLimit?: boolean; };

/** What a page is between the scroll to a field and its focus (landing/landing.ts). */
export type PageSeen = { markup: string; isLoading: boolean; };

/** A page as it has been since the time `since`. */
export type Standing = { seen: PageSeen; since: number; };

/** The wait before the focus: true where the page was still changing at its limit. */
export type Landed = () => Promise<boolean>;
