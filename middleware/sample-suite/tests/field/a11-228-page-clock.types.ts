import type { RequestListener } from "node:http";

import type { Browser, BrowserContext, Page, PlaywrightWorkerArgs } from "@playwright/test";

export type Served = { url: string; close: () => void; };

export type Answers = Record<string, [string, string | Buffer]>;

export type DrawnRun = { playwright: PlaywrightWorkerArgs["playwright"]; route: RequestListener; commandLine?: string[]; };

export type Held = { browser: Browser; context: BrowserContext; page: Page; url: string; };

export type Delays = Record<string, number>;

export type Seen = { ran: string; ticks: number; frames: number; at: number; };

export type Counting = { ran: [string, number][]; ticks: number; frames: number; };

export type Ran = { ran: string[]; };

export type Drawn = { seen: number[][]; };

export type Sent = [method: string, parameters: Record<string, unknown> | undefined];

export type Listener = (event: unknown) => void;

export type Asking = { id: string; type?: string; frame?: string; url?: string; priority?: string; accept?: string; };

export type Capture = () => Promise<{ data: string; }>;

export type Count = () => number;

export type Work = () => Promise<unknown>;

/** What is done while what it prints is kept. */
export type Printing = () => Promise<unknown>;

export type FilesOptions = { answerGuardMs?: number; };

/** What a test does with the files of a page whose session is a stand-in. */
export type StandInFiles = {
  paused: (asking: Asking, answer?: Record<string, unknown>) => unknown;
  answer: (asking: Asking) => Promise<void>;
  /** tells the session's listener of the event `name` */
  tell: (name: string, event: unknown) => unknown;
};

export type OnPage = (held: Held) => Promise<void>;

export type Told = { now: number | null; };

export type StandInForesay = { told: (number | null)[]; connections: Count; hangUp: () => void; close: () => void; };
