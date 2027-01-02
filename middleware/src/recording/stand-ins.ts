/** For the tests of recordings: the stand-in engine and browser of the session's tests, in a bundle that says it can mask, and files written by hand. */
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { gzipSync } from "node:zlib";

import type { Behaviours, Invocation, StandIns } from "../session/stand-ins.types.ts";
import type { Lines } from "./stand-ins.types.ts";

const SESSION_FOLDER = new URL("../session/", import.meta.url);

export const PAGE = "http://user:hunter22@site/shop?token=SECRETTOKEN&page=2#SECRETPART";

export const speech = (words: string, url = PAGE) => ({ type: "record", rec: { kind: "speech", t: Date.now() + 60_000, page: 0, url, cause: "focus", text: words, utterances: [words] } });

export const temporary = (): string => mkdtempSync(join(tmpdir(), "ae-recording-test-"));

/** A bundle whose Python is the stand-in engine, and the stand-in browser, behaving as `engine` and `browser` tell them. */
export function standIns({ engine = {}, browser = {} }: Behaviours = {}): StandIns {
  const bundle = standInBundle(engine), folder = temporary();
  writeFileSync(join(folder, "behaviour.json"), JSON.stringify(browser));
  const browserAt = executable(join(folder, "chromium"), "stand-in-browser.mjs");
  const read = (path: string): unknown => JSON.parse(readFileSync(path, "utf8"));
  return {
    options: { bundle, executablePath: browserAt, headless: true },
    engine: () => read(join(bundle, "engine.json")) as Invocation,
    browser: () => read(join(folder, "browser.json")) as Invocation,
    asked: () => [],
  };
}

function standInBundle(engine: object): string {
  const bundle = temporary();
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  mkdirSync(join(bundle, "middleware", "runtime"), { recursive: true });
  writeFileSync(join(bundle, "middleware", "runtime", "typed_mask.py"), "");
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ commit: "c0ffee", nvda: { release: "release-1", commit: "n" } }));
  writeFileSync(join(bundle, "behaviour.json"), JSON.stringify(engine));
  executable(join(bundle, "python", "bin", "python3"), "stand-in-engine.mjs");
  return bundle;
}

/** Writes at `path` an executable that runs the stand-in `script` of the session's tests. */
function executable(path: string, script: string): string {
  writeFileSync(path, `#!${process.execPath}\nimport(${JSON.stringify(new URL(script, SESSION_FOLDER).href)});\n`);
  chmodSync(path, 0o755);
  return path;
}

/** The arguments of `sh` that run `command` where a file takes no more than 64 blocks. A path reaches `command` as a quoted variable of the environment, so that no shell reads it as code. */
export const onFullDisk = (command: string): string[] => ["-c", `trap '' XFSZ; ulimit -f 64; exec ${command}`];

export const HEADER = {
  format: "foresay-recording", v: 1, eventSchema: 1, package: "0.0.0", engine: "c0ffee", nvda: "release-1", browserBuild: "161.0.1.2", viewport: null,
  options: { sweeps: true, headless: true }, level: "events", inputVersion: null, typedTextMasked: true, label: "advisory",
};

export const EVENT = { v: 1, session: "s", seq: 1, t: 1000, clock: "page", page: { id: 0, url: "http://site/" }, prediction: "predicted", browser: null, kind: "speech", text: "Buy, button", utterances: ["Buy, button"], cause: "focus" };

export const END = { events: 1, input: 0, complete: true, incomplete: [], ended: "closed", fullyMasked: true };

export const GOOD: Lines = [HEADER, { row: "event", event: EVENT }, { row: "end", end: END }];

/** A file that holds `lines`, each as JSON unless it is text, packed as a recording is. */
export function recordingOf(lines: Lines): string {
  return fileOf(gzipSync(lines.map((line) => `${typeof line === "string" ? line : JSON.stringify(line)}\n`).join("")));
}

export function fileOf(bytes: Buffer | string): string {
  const path = join(temporary(), "made.foresay");
  writeFileSync(path, bytes);
  return path;
}
