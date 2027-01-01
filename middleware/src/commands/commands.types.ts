import type { Viewport } from "../viewport.types.ts";

export interface Command {
  name: string;
  /** Its lines of the usage text: the synopsis and what it does. */
  usage: string;
  /** Runs it over the arguments after its name, and gives the exit code. */
  run: (arguments_: string[]) => number | Promise<number>;
}

/** The window size asked for, as the config takes it (`null` for Playwright's own, left out when none was named), and the arguments left over. */
export type ViewportFromResult = { viewport?: Viewport | "none"; rest: string[]; };

export type Run = () => Promise<number>;

export type ConfigFromResult = { path: string; rest: string[]; };
