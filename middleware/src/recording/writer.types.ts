export interface Room { bytes: number; rows: number; }

export type Failed = (error: Error) => void;

/** Why a row is not written. */
export type Refusal = "limit-reached" | "event-refused";
