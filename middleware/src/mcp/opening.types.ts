import type { Session } from "../session/session.types.ts";
import type { Answer } from "./mcp.types.ts";

export interface Opening { url: string; headless: boolean; }

export interface Opened { session: Session; answer: Answer; }

export type Tidy = () => void;

export interface LoadBound {
  /** Aborted as the call is cancelled, as the client goes, or as the open's time goes. */
  until: AbortSignal;
  /** How long the page's load is waited for. */
  ms: number;
}
