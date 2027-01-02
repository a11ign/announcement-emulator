export interface ReplayArguments { path: string; recompute?: boolean; jsonl?: boolean; lists?: boolean; }

export interface ReportArguments { path: string; isForced: boolean; }

export interface Command {
  name: string;
  /** Its lines of the usage text: the synopsis and what it does. */
  usage: string;
  /** Runs it over the arguments after its name, and gives the exit code. */
  run: (arguments_: string[]) => number | Promise<number>;
}

/** What is read of the add-on's `package.json`. */
export type AddOnManifest = { bin: { "foresay-playwright": string; }; };
