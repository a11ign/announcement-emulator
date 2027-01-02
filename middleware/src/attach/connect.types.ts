import type { EngineOptions } from "../session/engine.types.ts";
import type { LiveSession } from "../session/session.ts";
import type { Provenance, Readiness, SessionOptions } from "../session/session.types.ts";
import type { EventStream } from "../session/stream.ts";
import type { Viewport } from "../viewport.types.ts";
import type { AttachedBrowser } from "./attached-browser.ts";

export interface ConnectOptions extends SessionOptions {
  /** The debugging endpoint of a browser on this machine, as `http://127.0.0.1:9222`. There is no default and no scan. */
  endpoint: string;
  /** Which page to watch where several are open: its identifier, or an address that matches one page only. */
  page?: string;
}

/** Resolves the promise of why the page that is watched has ended. */
export type Resolved = (why: string) => void;

/** What the engine says of the browser once it watches its page. */
export interface Watched { build: string | null; flags: string[]; viewport: Viewport; }

export interface AttachedFacts {
  stream: EventStream;
  /** Where the predictions come from with the browser that `watched` tells of, and what is limited with it. */
  provenance: (watched: Watched) => Provenance;
}

/** An attached session whose page is not yet listened on. */
export interface Attaching { session: LiveSession; ready: Readiness; }

/** Who the engine of an attached session tells. */
export interface EngineHears { browser: AttachedBrowser; stream: EventStream; onRecord: EngineOptions["onRecord"]; }
