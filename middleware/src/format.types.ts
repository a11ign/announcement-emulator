import type { RuntimeRecord } from "./runtime.types.ts";
import type { Agreement } from "./supported.types.ts";

export type PassedOptions = { sameMs?: boolean; };

export type WithLine = { line: string; };

export type WithByKey = { byKey?: unknown; };

export type WithByResolutionElements = { byResolution: Record<string, number>; elements: string[]; };

export type WithByResolution = { byResolution: Record<string, number>; };

export type ManifestWithRepository = { byResolution?: unknown; elements?: unknown; };

export type WithCauseCount = { cause: string; count: number; };

export type WithReasons = { reasons?: string[]; };

export type WithTreeAtMs = { treeAtMs?: number; };

export type WithCutShort = { cutShort?: unknown; };

export type WithNearlyEmpty = { nearlyEmpty?: unknown; };

export type WithDialogOnly = { dialogOnly?: boolean; };

export type WithNoticeAfterMs = { noticeAfterMs?: number; };

export type WithSeq = { seq: number; };

export type WithLate = { late?: unknown; };

export type WithTree = { tree: unknown; };

/** The slice of a run one test owns: what happened on its worker's browser while the test ran. */
export interface Window { title: string; start: number; end: number; }

/** What a run knows about a test's browser that its own records do not say: what is measured of the browser's build, and why the runtime did not reach the end of the run, where it did not. */
export interface RunNote { agreement?: Agreement; runtimeFailure?: string; }

/** Events of one test that were not told, for one address and cause. `reasons` are the browser's, for an element it leaves out of the accessibility tree. For focus moves, `byResolution` counts how the runtime's question to the browser ended (`node`, `ignored`, `timeout`, `no-element`, `failed`, `closed`, `none`), and `elements` are at most `MOST_ELEMENTS` of the elements, as `tag#id "name"` (A11-659). */
export interface Loss { cause: string; count: number; byKind: Record<string, number>; atMs: number; byKey?: Record<string, number>; url: unknown; reasons?: string[]; byResolution?: Record<string, number>; elements?: string[]; }

/** Kinds a sweep may not have listed to the end, and why. */
export interface CutShort { reason: string; kinds: string[]; }

/** One dialog mark of a test: a page dialog that opened or closed (the `dialogs` record's events, in the fleet's shape), a dialog in a frame (which that shape leaves out), or a native alert, confirm or prompt box. `t` is the page's clock. */
export interface DialogMark { t: number; scope: "page" | "frame" | "native"; event: "opened" | "closed"; step: number | null; name: string | null; modal: boolean | null; role?: string; type?: string; focusMovedIn?: boolean | null; trigger?: string; }

export interface Output { text: string; json: Record<string, unknown>; flags: { flag: string; detail: string; }[]; }

/** An element NVDA or the browser put the focus on, as a `tab-differs` record names it (predictor/speaking.py `node_info`). */
export interface TabTarget {
  role: string; name: string | null;
}

/** The window that owns a record of `page`, if it has one, whose time (its page's first, or its own) is `time`. */
export type OwnerSearch = (page: unknown, time: number) => Window | undefined;
export type AssignResult = { byWindow: Map<Window, RuntimeRecord[]>; unassigned: number; };

export type NamedElement = { tag?: unknown; id?: unknown; name?: unknown; };

export type DialogEvent = { event: string; step: number | null; atMs: number; role: string; name: string | null; modal: boolean; focusMovedIn: boolean | null; trigger: string; };

export type TimedTree = { t: number; };

export type TabFinding = { before: { treeAt: number; } | null; after: { treeAt: number; } | null; staysOffScreen: boolean; reading?: object | null; answeredBy?: string; };

export type SideTree = { treeAt: number; };

export type TabDifference = { nvda: TabTarget; browser: TabTarget | null; };

export type FollowedNode = { node: TabTarget; };

export type WithTreeNodes = { treeNodes: number; };

export type WithQuietNodes = { quietNodes: number; };
