import type { Window } from "./format.types.ts";
import type { RuntimeRecord } from "./runtime.types.ts";

/** A number in [0, 1), the next of a seeded sequence. */
export type Random = () => number;
export type Make<T> = (index: number) => T;
export type Pick = <T>(from: readonly T[]) => T;
export interface MadeCase { records: RuntimeRecord[]; windows: Window[]; }
export type Search = (windows: Window[]) => void;
