import type { Attachment } from "./reporter.types.ts";

/** One test of a made run: it starts `at` ms after now, on the worker slot `worker`. */
export interface MadeTest { title: string; worker: number; at: number; }

export interface MadeResult { startTime: Date; duration: number; parallelIndex: number; attachments: Attachment[]; steps: never[]; }

export interface Seen { test: { titlePath: () => string[]; annotations: never[]; }; result: MadeResult; }

export interface Held { predictedSpeech: { text: string; }[]; }

export interface HeldWorker { bootMs: number; lostEvents: number; failure?: string; text?: string; }

export interface HeldRun { workers: HeldWorker[]; browserNotReachedTests: number; }

export interface HeldRecord { text: string; }

export interface Said { rec: object; }

export interface Ran { speech: string[][]; run: HeldRun; records: HeldRecord[][]; terminal: string; directory: string; }
