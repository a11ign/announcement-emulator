/** The command line of `foresay open`. */
import { parseArgs } from "node:util";

import { parseViewport } from "../viewport.ts";
import type { OpenArguments, Parsed } from "./open.types.ts";

export const OPEN_OPTIONS = {
  browser: { type: "string" },
  headless: { type: "boolean" },
  viewport: { type: "string" },
  "no-sandbox": { type: "boolean" },
  "no-sweeps": { type: "boolean" },
  lists: { type: "boolean" },
  jsonl: { type: "boolean" },
} as const;

const SCHEMES = new Set(["http:", "https:", "file:"]);

/** What `commandLine` asks for, or what is wrong with it. */
export function argumentsOf(commandLine: string[]): Parsed {
  try {
    return { asked: read(commandLine), problem: null };
  } catch (error) {
    return { asked: null, problem: (error as Error).message.replace(/^foresay: /, "") };
  }
}

function read(commandLine: string[]): OpenArguments {
  const { values, positionals } = parseArgs({ args: commandLine, options: OPEN_OPTIONS, allowPositionals: true, strict: true });
  const url = addressIn(positionals);
  const { browser, headless = false, lists = false, jsonl = false, viewport } = values;
  const browsing = { headless, sandbox: !values["no-sandbox"], sweeps: !values["no-sweeps"], ...(viewport !== undefined && { viewport: parseViewport(viewport) }) };
  return { url, browser, lists, jsonl, browsing };
}

/** The one address of `given`. No scheme is guessed: that could send a request the person did not mean. */
function addressIn(given: string[]): string {
  const [address, ...more] = given;
  if (!address || more.length > 0) throw new Error("open takes one address, such as https://example.com");
  if (URL.canParse(address) && SCHEMES.has(new URL(address).protocol)) return address;
  throw new Error(`"${address}" is not an http:, https: or file: address. Write it in full, such as https://example.com or http://localhost:3000`);
}
