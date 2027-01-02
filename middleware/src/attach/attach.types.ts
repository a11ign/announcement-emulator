export interface AttachArguments {
  endpoint: string;
  page?: string;
  sweeps: boolean;
  lists: boolean;
  jsonl: boolean;
}

/** The command line of `attach` as `parseArgs` reads it. */
export interface AttachLine { values: { cdp?: string; page?: string; "no-sweeps"?: boolean; lists?: boolean; jsonl?: boolean; }; }

export type ParsedAttach = { asked: AttachArguments; problem: null; } | { asked: null; problem: string; };
