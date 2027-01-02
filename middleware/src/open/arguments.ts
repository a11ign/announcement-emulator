/** The command line of `foresay open`, and of `foresay record`, which takes the same and where to write. */
import { parseArgs } from "node:util";

import type { RecordingOptions } from "../recording/recording.types.ts";
import { parseViewport } from "../viewport.ts";
import type { CommandName, OpenArguments, Parsed, ParsedLine, RecordValues } from "./open.types.ts";

export const OPEN_OPTIONS = {
  browser: { type: "string" },
  headless: { type: "boolean" },
  viewport: { type: "string" },
  "no-sandbox": { type: "boolean" },
  "no-sweeps": { type: "boolean" },
  lists: { type: "boolean" },
  jsonl: { type: "boolean" },
} as const;

export const RECORD_OPTIONS = {
  ...OPEN_OPTIONS,
  output: { type: "string" },
  "with-input": { type: "boolean" },
  force: { type: "boolean" },
} as const;

const SCHEMES = new Set(["http:", "https:", "file:"]);

/** What `commandLine` of the command `name` asks for, or what is wrong with it. */
export function argumentsOf(commandLine: string[], name: CommandName = "open"): Parsed {
  try {
    return { asked: read(commandLine, name), problem: null };
  } catch (error) {
    return { asked: null, problem: (error as Error).message.replace(/^foresay: /, "") };
  }
}

function read(commandLine: string[], name: CommandName): OpenArguments {
  const options = name === "record" ? RECORD_OPTIONS : OPEN_OPTIONS;
  const { values, positionals } = parseArgs({ args: commandLine, options, allowPositionals: true, strict: true }) as ParsedLine;
  const url = addressIn(positionals, name);
  const { browser, headless = false, lists = false, jsonl = false, viewport } = values;
  const browsing = { headless, sandbox: !values["no-sandbox"], sweeps: !values["no-sweeps"], ...(viewport !== undefined && { viewport: parseViewport(viewport) }) };
  return { url, browser, lists, jsonl, browsing: name === "record" ? { ...browsing, recording: recordingIn(values) } : browsing };
}

/** Where `record` is to write, and what, by the `values` given. */
function recordingIn(values: RecordValues): RecordingOptions {
  const { output, force = false } = values;
  if (!output) throw new Error("record needs --output <file>, such as --output checkout.foresay");
  return { path: output, withInput: values["with-input"] ?? false, overwrite: force };
}

/** The one address of `given`, for the command `name`. No scheme is guessed: that could send a request the person did not mean. */
function addressIn(given: string[], name: CommandName): string {
  const [address, ...more] = given;
  if (!address || more.length > 0) throw new Error(`${name} takes one address, such as https://example.com`);
  if (URL.canParse(address) && SCHEMES.has(new URL(address).protocol)) return address;
  throw new Error(`"${address}" is not an http:, https: or file: address. Write it in full, such as https://example.com or http://localhost:3000`);
}
