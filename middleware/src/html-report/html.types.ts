import type { Html } from "./html.ts";

/** What may be put into a page. */
export type Value = Html | string | number | Value[];
