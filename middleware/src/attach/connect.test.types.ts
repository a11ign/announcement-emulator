import type { Behaviour } from "../session/stand-ins.types.ts";
import type { ConnectOptions } from "./connect.types.ts";

/** What a stand-in engine says and does, and what `connect` is asked for beside the endpoint and the bundle. */
export interface Script { lines?: object[]; behaviour?: Behaviour; options?: Partial<ConnectOptions>; }
