/** The page's ages, in ms since its latest load, at which the box made each step of the walk (agreement/capture_viewport.py `recorded_moments`, A11-1230). */
export type Moments = { lists?: number; tabs?: number[]; tabGap?: number; escape?: number; typing?: number; reloadedBeforeEscape?: boolean; };

export type Step = "lists" | "escape" | "typing" | { press: number; };

/** A step as the walk made it: the age the box made it at (`asked`, none where its records give none) and the age of the page here. */
export type Age = { step: "lists" | "escape" | "typing" | "tab"; press?: number; asked?: number; age: number; };
