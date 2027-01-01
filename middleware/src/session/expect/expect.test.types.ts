import type { ExpectOptions } from "../session.types.ts";
import type { Behaviour, Invocation } from "../stand-ins.types.ts";

export interface Scripted { lines?: object[]; behaviour?: Behaviour; }

export interface ExpectStandIn {
  options: ExpectOptions;
  engine: () => Invocation;
}
