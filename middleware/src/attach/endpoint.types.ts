/** A page that can be chosen: the identifier the browser gives it, and its address. */
export interface PageChoice { id: string; url: string; }

/** An endpoint as it was given: its host as written, its port, and the path of a browser where it names one. */
export interface Endpoint { host: string; port: number; path: string | null; }

/** Where a question is sent: a literal loopback address and a port. */
export interface At { host: string; port: number; }

/** How long each question may take, and what cancels it. */
export interface QuestionBound { ms: number; signal?: AbortSignal; }

/** One address a name stands for. */
export interface NamedAddress { address: string; }

/** Every address a name stands for (`node:dns` `lookup`, all of them). */
export type Lookup = (name: string) => Promise<NamedAddress[]>;

/** What is wanted at an endpoint: the page, where one is named, the bound of each question, and what answers for `localhost`. */
export interface Wanted extends QuestionBound { page?: string; resolve?: Lookup; }

/** One browser and one page of it: the browser's exact WebSocket address, and the page. */
export interface Chosen { address: string; page: PageChoice; }

/** What `/json/version` answers, as far as it is read. */
export interface Version { webSocketDebuggerUrl?: unknown; }

/** One entry of `/json/list`, whose fields may be anything. */
export type ListEntry = Partial<Record<string, unknown>>;
