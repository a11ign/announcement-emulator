import type { Page } from "@playwright/test";

import type { Walk } from "../corpus/walk.types.ts";

export type ReadSideways = (page: unknown) => Promise<void>;

export type StartWhereBoxDid = (page: unknown, address: string) => Promise<void>;

export type LoadAgain = (page: Page, address: string) => Promise<Page>;

export type LoadAgainIfLeft = (page: Page, address: string, walk: Pick<Walk, "hasLeft">) => Promise<Page>;

export type InOneStep = (walk: () => Promise<void>) => Promise<void>;
