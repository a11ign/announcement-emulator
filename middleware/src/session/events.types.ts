import type { RuntimeRecord } from "../runtime.types.ts";
import type { EventDetails } from "./session.types.ts";

export type DetailsOf = (record: RuntimeRecord) => EventDetails;

/** The address of the page numbered `page`, where it is known. */
export type UrlOf = (page: number) => string | null;

export type Fields = Record<string, unknown>;
