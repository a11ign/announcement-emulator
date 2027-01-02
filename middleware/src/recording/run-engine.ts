/** The installed engine run over a recording's rows (`replay.py` of the bundle): a process with no browser, ended with what it started after a time limit. */
import { type ChildProcess, spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";

import { layout } from "../bundle.ts";
import type { RuntimeRecord } from "../runtime.types.ts";
import { atProcessEnd } from "../session/at-process-end.ts";
import { ForesayError } from "../session/errors.ts";
import { endWithin, finished, killGroup } from "../session/process.ts";
import type { EngineOutput } from "./run-engine.types.ts";

const RECOMPUTE_MS = 10 * 60_000;

const KEPT_STDERR = 2000;

/** What the engine of `bundle` predicts of the rows in `input`, which it writes to `output`. */
export async function runEngine(bundle: string, input: string, output: string): Promise<RuntimeRecord[]> {
  await ran(bundle, [input, "--out", output]);
  return (JSON.parse(readFileSync(output, "utf8")) as EngineOutput).records;
}

/** Runs `replay.py` of `bundle` with `given`, and refuses an end that is not a good one with the last line it wrote. */
async function ran(bundle: string, given: string[]): Promise<void> {
  const { python, runtime } = layout(bundle);
  const environment = { ...process.env, EMU_DOWNLOADS: bundle, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" };
  const child = spawn(python, ["-I", join(dirname(runtime), "replay.py"), ...given], { env: environment, stdio: ["ignore", "ignore", "pipe"], detached: true });
  let said = "";
  child.stderr.setEncoding("utf8").on("data", (data: string) => { said = (said + data).slice(-KEPT_STDERR); });
  child.on("error", (error) => { said = error.message; });
  const how = await endedWithThis(child);
  mustBeGood(how, said);
}

/** How `child` ended. It leads a group of its own, so a signal that ends this process does not reach it: it is killed with it. */
async function endedWithThis(child: ChildProcess): Promise<string> {
  const forget = atProcessEnd(() => { killGroup(child); });
  try {
    return await endedInTime(child);
  } finally {
    forget();
  }
}

async function endedInTime(child: ChildProcess): Promise<string> {
  const ended = finished(child);
  await endWithin(child, RECOMPUTE_MS);
  return await ended;
}

/** Refuses the end `how` unless it is a good one, with the last line of what was `said`. */
function mustBeGood(how: string, said: string): void {
  if (how === "0") return;
  throw new ForesayError("engine-failed", `the engine could not run the recording again (${how}): ${said.trim().split("\n", Number.MAX_SAFE_INTEGER).at(-1) ?? ""}`);
}
