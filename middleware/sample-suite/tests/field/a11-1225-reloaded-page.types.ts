/** What a load of the made page noted: its own time, in ms, by where its script was. */
export type Times = Record<string, number>;
export type NotingPage = { times: Times };
/** What is done while other processes are busy. */
/** What is done while what it prints is kept. */
export type Printing = () => Promise<unknown>;
export type Work = () => Promise<void>;
