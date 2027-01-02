/** A stand-in for an installed runtime, for the tests of `connect` and of `attach`: a bundle whose engine says what a test wrote for it. */
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { KEEPS_WHITESPACE_ALT_IMAGES } from "../launch.ts";
import type { Invocation } from "../session/stand-ins.types.ts";
import type { Script } from "./connect.test.types.ts";

export const ALL_FLAGS = ["--force-renderer-accessibility", "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding", KEEPS_WHITESPACE_ALT_IMAGES];
export const scope = (state: string, more: object = {}) => ({ type: "scope", state, ...more });
export const watching = (url = "https://one.example/") => scope("watching", { url, width: 800, height: 600, build: "161.0.1.2", flags: ALL_FLAGS });
export const numbered = (number: number) => ({ type: "page", target: "AA11", page: number });
export const WATCHED = [watching(), numbered(0)];
export const record = (kind: string, more: object = {}) => ({ type: "record", rec: { kind, t: Date.now(), ...more } });

/** A bundle whose Python is the stand-in engine, which says `lines` once it has greeted and otherwise behaves as `behaviour` does. */
export function standIn({ lines = WATCHED, behaviour = {} }: Script = {}) {
  const bundle = mkdtempSync(join(tmpdir(), "ae-connect-bundle-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify({ neverReaches: true, neverListens: true, afterReady: lines.map((line) => JSON.stringify(line)), ...behaviour }));
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\nimport(${JSON.stringify(new URL("../session/stand-in-engine.mjs", import.meta.url).href)});\n`);
  chmodSync(python, 0o755);
  const record = join(bundle, "engine.json");
  return { bundle, isStarted: () => existsSync(record), engine: () => JSON.parse(readFileSync(record, "utf8")) as Invocation };
}
