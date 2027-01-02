/** What a made page is walked with: `clock` is `AE_PAGE_CLOCK`, and `isOptionOn` whether the run has `scrollAsNvda`. */
export type Walked = { page: string; clock: string; isOptionOn: boolean; };

/** What the page told when its lists were asked for: where its strip stood, its age in ms and the Escapes it had been sent. */
export type Asked = { strip: string; age: number; escapes: number; };

/** One walk: what it is walked with, how often the page is then loaded, and what it tells where its lists are asked for. */
export type Case = Walked & { loads: number; asked: Partial<Asked> | undefined; };

/** What a walk of a made page told. */
export type Told = { loaded: string[]; asked: Asked[]; };

/** A server that is closed once the walk is over. */
export type Closable = { close: () => void; };

/** What is done while the servers are open. */
export type Work = () => Promise<void>;

/** The server of the made pages and the run's mark of the stand-in clock. */
export type StandIns = { origin: string; mark: string; };
