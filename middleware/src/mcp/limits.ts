/** The bounds of every answer and every session. */
export const LIMITS = {
  /** Events in one answer. */
  events: 100,
  /** Bytes of the JSON of one answer. */
  bytes: 64 * 1024,
  /** Characters of one text a page wrote. */
  characters: 4000,
  /** Flags kept for one session. */
  flags: 200,
  /** The longest a call may ask to be waited for speech. */
  waitMs: 10_000,
  /** How long the lists are waited for, where none has been read. */
  firstListMs: 10_000,
  /** One open, over all its stages: an MCP client gives up on a call after about 60 s. */
  openMs: 45_000,
  /** The part of an open that is kept back for the answer. */
  loadMarginMs: 500,
  /** Past the 30 s a browser waits for a server to answer: one that never does fails the open, and is not said to be loading. */
  loadMs: 35_000,
  drainMs: 30_000,
  /** For each process of a session to end at a close. */
  closeMs: 1000,
  /** All the sessions of a client that has gone: a client kills its server after about 4 s. */
  shutdownMs: 3000,
  sessions: 3,
  idleMinutes: 15,
  lifeMinutes: 120,
} as const;
