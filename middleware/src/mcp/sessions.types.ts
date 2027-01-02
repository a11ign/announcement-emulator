import type { Watched } from "./watched.ts";

export interface Entry {
  watched: Watched;
  /** Calls under way: a session is not idle while there is one. */
  calls: number;
  idle?: NodeJS.Timeout;
  life: NodeJS.Timeout;
}

/** What a call does with one session. */
export type Use<Answer> = (watched: Watched) => Answer | Promise<Answer>;

/** One call on a session that is there, with the session already given. */
export type Call<Answer> = () => Answer | Promise<Answer>;

/** What starts a session, and the answer that goes with it. */
export type Start<Answer> = () => Promise<{ watched: Watched; answer: Answer; }>;
