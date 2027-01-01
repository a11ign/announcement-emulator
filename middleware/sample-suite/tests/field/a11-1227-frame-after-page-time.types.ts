/** What the made page noted: its last read of its own time, how far at most a frame was dated before one, and how many frames and files it has had. */
export type NotingPage = { noted: { read: number; early: number; frames: number; files: number } };

/** How far the page's own time and the walk's count of it went, in ms. */
export type Noted = { page: number; walk: number };

/** Told that a step was let run to its end first. */
export type Told = () => void;

export type Ended = () => number;

export type Send = (method: string, parameters?: Record<string, unknown>) => Promise<unknown>;
