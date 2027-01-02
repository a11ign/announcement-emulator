/** What a test changes of a recording with the engine's rows: of its header, and of what its end says. */
export interface Changes { header?: object; end?: object; }

/** What a command that runs has written to stderr, and what waits for words on its stdout. */
export interface Heard { on: (words: string) => Promise<void>; stderr: () => string; }
