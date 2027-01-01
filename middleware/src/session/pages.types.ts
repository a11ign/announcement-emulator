import type { CdpResult, Hearer } from "./chromium.types.ts";

export interface Pipe {
  send: (method: string, parameters?: object, sessionId?: string) => Promise<CdpResult>;
}

export interface Page { targetId: string; sessionId: string; url: string; }

export interface TargetInfo { targetId: string; type: string; url: string; }

export interface Attached { sessionId: string; targetInfo: TargetInfo; }

export type Look = () => void;

export type IsNewest = () => boolean;

export type Fits = (target: string) => boolean;

export interface NavigationBounds {
  ms: number;
  signal?: AbortSignal;
  /** Hears every event of the browser until what it returns is called. */
  events: (hearer: Hearer) => () => void;
}

export interface Navigation { url: string; sessionId: string; }
