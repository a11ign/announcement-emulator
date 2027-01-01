import type { Frame, Page } from "@playwright/test";

export type Reading = { e: string; ended: string; waitedMs: number; waitedFor?: string[]; elements: { box: number[] | null; }[]; heard: number; ranAt: number; runs: number[]; };

export type WithRuns = { runs: number[]; };

export type WithSent = { sent: Reading[]; };

export type TabAndReadFrame = () => Page | Frame;

export type WithGot = { got?: unknown; };

export type WithSaid = { said?: unknown; };

export type ManifestWithRepository = { sent: { e: string; stop?: string; }[]; };
