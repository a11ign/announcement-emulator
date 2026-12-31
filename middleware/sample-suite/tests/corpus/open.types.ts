import type { Page, Response } from "@playwright/test";

/** `watch`: what starts the watch of the page (left.ts). A load after the walk's last Tab starts none. */
export type Bounds = { restMs?: number; restCapMs?: number; waitForListener?: boolean; listenerCapMs?: number; watch?: (page: Page) => void; hasBeenRead?: boolean; };

export type OpenPageResult = { page: Page; opens: number; };

export type PageWithListener = { __aeKeys?: boolean; };

export type WatchNavigationsResult = { restedMs: () => number; lastResponse: () => Response | undefined; stop: () => void; };

export type WaitForRestRestedMs = () => number;
