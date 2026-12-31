import type { Frame } from "@playwright/test";

export interface Word {
  id?: string; atWork?: number; done?: boolean; n?: number; uid?: number; more?: boolean; movedBefore?: boolean;
}

export type WithBound = { bound: boolean; };

export type ManifestWithRepository = (value: unknown) => void;

export type InDocumentScript = (argument: unknown) => void;

export type Globals = { location?: object; };

export type Done = () => void;

export type WithAtWork = { atWork: number; };

export type Evaluate = (script: unknown, argument?: unknown) => Promise<unknown>;

export type WithEvaluate = { evaluate: unknown; };

export type Waiting = (argument: unknown) => Promise<unknown>;

export interface Ask {
  id: string; n: number; uid: number; fresh?: boolean; done?: boolean;
  /** more scrolls of the same question follow; an earlier one of it moved the page */
  more?: boolean; movedBefore?: boolean;
}

export interface AtWork {
  id: string; atWork: number;
}

export type Heard = typeof globalThis & { __ae?: (message: string) => void; __aeAsked?: Ask; __aeAtWork?: AtWork; __aeCalls?: Set<string>; __aeAskHear?: (message: Ask | AtWork) => void; __aeScrollTarget?: { n: number; element: Node; }; __aeScrolled?: Map<Element, { left: number; top: number; }>; };

export type ReadListsAsNvdaOptions = { leaveScrolled?: boolean; };

export type NextWordOptions = { id: string; after: number; atWork: number; };

export type ScrollToResult = { moved: boolean; still?: boolean; };

export type StepBackOptions = { step: number; last: boolean; windowOnly: boolean; };

export type InEachFrameWork = (frame: Frame) => Promise<unknown>;
