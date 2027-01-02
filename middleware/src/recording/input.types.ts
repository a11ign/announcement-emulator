/** Writes one row; false where it does not. */
export type TakeRow = (row: Record<string, unknown>) => boolean;

export interface Copied { rows: number; isWhole: boolean; }
