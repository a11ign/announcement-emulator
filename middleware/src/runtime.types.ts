/** One thing the runtime predicted or noticed. `kind` is speech, observe, dialogs, sweep, sweep-skipped, flag, lost, error or verify; `t` is the page's clock in ms, as Playwright's is. */
export interface RuntimeRecord { kind: string; t: number;[field: string]: unknown; }

/** What the runtime heard of one page (predictor/page_events.py `hear`): the keys and focus moves the page's script told it, with the time of the first event or tree the page gave. */
export interface Heard { page: number; t: number | null; url: string | null; keys: number; focusMoves: number; byKey?: Record<string, number>; }

export interface DrainStats { snapshots: number; speechMs: number; sweepMs: number[]; keys: number; skippedSweeps: number; lostSnapshots: number; lostEvents: number; failedSweeps?: number; /** What each page told the runtime (predictor/page_events.py `hear`); a runtime bundle of before gives none. *//** What each page told the runtime (predictor/page_events.py `hear`); a runtime bundle of before gives none. */ heard?: Heard[]; }

/** How one runtime finds its worker's browser: the mark it is launched with, and the folder Playwright makes its profile in (own_browser.py). */
export interface OwnBrowser { mark: string; profiles: string; }

export type Waiting = (stats: DrainStats) => void;

export type RuntimeOptions = { sweeps?: boolean; log?: string; verify?: boolean; followNvdaFocus?: boolean; scrollAsNvda?: boolean; };

export interface EngineCommand { file: string; args: string[]; env: NodeJS.ProcessEnv; }

export type OnReady = (ms: number) => void;

export type Message = { type: string;[k: string]: unknown; };
