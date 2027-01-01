/** What a load of the made page noted: its own time, in ms, by where its script was. */
export type Times = Record<string, number>;
export type NotingPage = { times: Times };
/** What is done while other processes are busy. */
export type Work = () => Promise<void>;
