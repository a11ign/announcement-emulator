import type { Page } from "@playwright/test";

export function placeAfterProbes(page: Page, job: { sweptTo: number; earlierTabs: number[] }, suite: Record<string, unknown>): Promise<number>;
