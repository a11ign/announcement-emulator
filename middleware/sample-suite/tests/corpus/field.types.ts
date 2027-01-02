import type { Page } from "@playwright/test";

export type Pressed = { type: string; key: string; cancelled: boolean; };
// What a test attaches as `test-field.json`. `unfocused`: neither the field nor anything around it takes the focus.

/** What a scroll to a field is made on: its `page`, and whether the run is one a reading is compared in. */
export type Scrolled = { page: Page; isAgreement: boolean; };

/** `isAtLimit`: the page was still changing when the wait before the focus reached its limit (landing.ts). */
export type FieldReach = { reached: "none" | "focused" | "unfocused"; isAtLimit?: boolean; };
