import type { Browser, Page } from "@playwright/test";

import type { BrowserEnd, BrowserEndWatch } from "../corpus/browser-end.types.ts";

export type WithStdout = { stdout: string; };

/** A test's note with no time in it. */
export type Noted = Pick<BrowserEnd, "ended" | "phase">[] | "not attached";

export type ChildRun = { pid?: number; };

export type Listening = { port: number; };

export type Reached = () => void;

export type Signal = (type: "renderer" | "browser", crashing?: Page) => Promise<void>;

export type Own = { browser: Browser; page: Page; watch: BrowserEndWatch; signal: Signal; };

export type During = (own: Own) => Promise<void>;
