import type { EventOf, SessionEvent } from "../session/session.types.ts";
import type { Answer } from "./mcp.types.ts";

export type Tell<Event extends SessionEvent = SessionEvent> = (event: Event) => Answer | null;

/** What `read_speech` tells of each kind of event it tells. */
export type Told = { [Kind in SessionEvent["kind"]]?: Tell<EventOf<Kind>>; };

export interface ListBound {
  signal: AbortSignal;
  /** How long the first list is waited for. */
  firstListMs: number;
}

export interface From { cursor: number; waitMs: number; }
