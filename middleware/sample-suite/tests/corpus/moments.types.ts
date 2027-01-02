/**
 * The page's ages, in ms since its latest load, at which the box made each step of the walk (agreement/capture_viewport.py `recorded_moments`, A11-1230).
 * `asks`: for each press of `tabs`, the age at which the box sent NVDA+Tab, `null` where it sent none. `starts`: a digest of what each of the box's first presses landed on (moments.ts `digestOf`), in order (A11-1234).
 */
export type Moments = { reads?: number; lists?: number; tabs?: number[]; tabGap?: number; asks?: (number | null)[]; starts?: string[]; escape?: number; typing?: number; reloadedBeforeEscape?: boolean; };

export type Step = "reads" | "lists" | "escape" | "typing" | { press: number; };

/** A step as the walk made it: the age the box made it at (`asked`, none where its records give none) and the age of the page here. `box`: the box's press that a `press` of this walk is, where it is another's number. */
export type Age = { step: "reads" | "lists" | "escape" | "typing" | "tab"; press?: number; box?: number; asked?: number; age: number; };
