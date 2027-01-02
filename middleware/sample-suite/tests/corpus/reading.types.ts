import type { Frame } from "@playwright/test";

export type PageBeingRead = { __aeReading?: () => boolean; __aeAskReading?: (ms: number) => void; };

/** What is done in one frame on the way down to the focused element (reading.ts). */
export type FrameTask = (frame: Frame) => Promise<void>;
