import type { RuntimeRecord } from "../runtime.types.ts";

/** What `replay.py` writes. */
export interface EngineOutput { records: RuntimeRecord[]; }
