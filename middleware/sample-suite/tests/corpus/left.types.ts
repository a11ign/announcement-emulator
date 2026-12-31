/** What happened to the page, and how long after the watch of it began. No address: one names the server of the reading. */
export type Left = { kind: "closed" | "crashed" | "another-document"; atMs: number; };

export type Stop = () => void;
