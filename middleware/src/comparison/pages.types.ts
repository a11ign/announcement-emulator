/** What a page of events has to be told by. */
export interface Keyed { key: string; }

/** What makes the page of a key and an address. */
export type Made<P extends Keyed> = (key: string, url: string) => P;
