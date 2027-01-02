import type { SessionEvent } from "../session/session.types.ts";

/** One page of a report. */
export interface ReportPage { key: string; url: string; events: SessionEvent[]; }
