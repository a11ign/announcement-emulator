import type { EventOf } from "../session/session.types.ts";

export interface ListRead {
  event: EventOf<"list">;
  /** A later list of the page was skipped or failed. */
  isMissedSince: boolean;
}

export interface NewestList { event: EventOf<"list">; isStale: boolean; }

export interface KeptFlags { flags: EventOf<"flag">[]; isCut: boolean; }
