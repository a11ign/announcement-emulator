import type { Browser, Page } from "@playwright/test";

import type { BrowserEndWatch } from "../corpus/browser-end.types.ts";

export type Signal = (type: "renderer" | "browser") => Promise<void>;

export type Own = { browser: Browser; page: Page; watch: BrowserEndWatch; signal: Signal; };

export type During = (own: Own) => Promise<void>;
