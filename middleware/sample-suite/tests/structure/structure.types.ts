import type { Page } from "@playwright/test";

export type ReadSideways = (page: unknown) => Promise<void>;

export type StartWhereBoxDid = (page: unknown, address: string) => Promise<void>;

export type LoadAgain = (page: Page, address: string) => Promise<Page>;
