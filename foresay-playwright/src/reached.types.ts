import type { Ran } from "./reached.ts";
import type { StepLike } from "./silence.types.ts";

export type RanMore = { steps?: Ran["result"]["steps"]; use?: object; };

export type MissedTitlesRecord = { kind: string; t: number; };

export type StartRecord = { kind: string; what: string; t: number; };

export type AnyStepHolds = (step: StepLike) => boolean;
