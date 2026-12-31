import type { Page, Response } from "@playwright/test";

export type Bounds = { restMs?: number; restCapMs?: number; waitForListener?: boolean; listenerCapMs?: number; };

export type OpenPageResult = { page: Page; opens: number; };

export type PageWithListener = { __aeKeys?: boolean; };

export type WatchNavigationsResult = { restedMs: () => number; lastResponse: () => Response | undefined; stop: () => void; };

export type WaitForRestRestedMs = () => number;
