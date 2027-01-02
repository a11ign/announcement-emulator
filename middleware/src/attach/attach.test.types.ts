import type { standIn } from "./stand-in-bundle.ts";

/** Whether what a test waits for has come. */
export type IsMet = () => boolean;

/** `attach` as it runs: what it has written so far, and the exit code it will give. */
export interface Running { stand: ReturnType<typeof standIn>; out: string; err: string; code: Promise<number>; }
