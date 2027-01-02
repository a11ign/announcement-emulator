import type { RecordingEnd, RecordingHeader } from "../recording/recording.types.ts";

/** One announcement, list item or flag of a page, as two recordings are compared by it. */
export interface Line {
  /** Lines are aligned and moved only within their own sequence: the speech of a page, its flags, or one list as one cause read it. */
  sequence: string;
  /** What led to it and, for speech, the element it was said of. */
  action: string;
  /** Its cause, or `list` or `flag`. */
  cause: string;
  text: string;
}

/** What one page of a recording predicted, from when it was shown until the next one was. */
export interface PredictedPage {
  /** The page's number and path, by which a later line of it is put with it. */
  key: string;
  /** What two recordings of the page have in common: its path, as a local site gets another port each time. */
  path: string;
  /** Its address in this recording. */
  url: string;
  lines: Line[];
}

/** A line that is not the same in both: `omitted` is only in the first, `added` only in the second, and `moved` is in both at another place. */
export interface Difference { change: "added" | "omitted" | "moved"; cause: string; text: string; }

export interface ComparedPage {
  path: string;
  /** Whether both recordings have this load of the page, at the same place among the pages or at another, or one alone. */
  in: "both" | "moved" | "before" | "after";
  differences: Difference[];
}

/** What two recordings must have in common to be compared: what it is called, and what says it of a recording. */
export type Trait = [string, (header: RecordingHeader) => string];

/** What made one side of a comparison, and how whole it is. */
export interface ComparedSide { header: RecordingHeader; end: RecordingEnd; sites: string[]; lines: number; }

export interface Comparison {
  /** That all in it is predicted, and never evidence. */
  label: string;
  before: ComparedSide;
  after: ComparedSide;
  /** The pages that differ, in their order. */
  pages: ComparedPage[];
  added: number;
  omitted: number;
  moved: number;
}

/** A step of an alignment: the index in each sequence, or null where that one has nothing. */
export type Aligned = [number, null] | [null, number] | [number, number];

/** The same sequence of a page in two recordings. */
export interface Sequences { before: Line[]; after: Line[]; /** The page is at another place, so what is in both is moved too. */ isMoved: boolean; }

/** One load of a page in each recording, or in one alone. */
export interface Loads { before?: PredictedPage; after?: PredictedPage; isMoved?: boolean; }

/** A place in each of two sequences. */
export type Place = [number, number];

/** What an engine's record says of the element speech was said of. */
export interface Element { role?: unknown; name?: unknown; }

/** The two sequences being aligned, as keys. */
export interface Pair { before: string[]; after: string[]; }
