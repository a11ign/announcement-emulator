import type { RuntimeRecord } from "../../runtime.types.ts";
import type { Provenance } from "../session.types.ts";
import type { EventStream } from "../stream.ts";

/** Makes the event of a record of the engine's. */
export type Tell = (record: RuntimeRecord) => void;

export interface Settle {
  arrive: () => void;
  fail: (error: Error) => void;
}

export interface ExpectedFacts {
  stream: EventStream;
  /** Where the predictions come from with a browser of `build`. */
  provenance: (build: string | null) => Provenance;
}

export interface Arrival extends Settle {
  done: Promise<void>;
}
