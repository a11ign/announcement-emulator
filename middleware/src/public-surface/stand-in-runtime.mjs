/**
 * What `public-surface.test.ts` runs in place of the bundle's Python: it notes the arguments it was started with, sends the records of the bundle's `scenario.json` and answers the reporter.
 */
import { readFileSync, writeFileSync, writeSync } from "node:fs";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline";

const bundle = join(dirname(process.argv[1]), "..", "..");
const { records, isExitingEarly, url } = JSON.parse(readFileSync(join(bundle, "scenario.json"), "utf8"));
const say = (message) => writeSync(1, `${JSON.stringify(message)}\n`);
const stats = () => ({ snapshots: 1, speechMs: 1, sweepMs: [1], keys: 1, skippedSweeps: 0, failedSweeps: 0, lostSnapshots: 0, lostEvents: 1, heard: [{ page: 1, t: Date.now(), url, keys: 0, focusMoves: 0 }] });

writeFileSync(join(bundle, "argv.json"), JSON.stringify(process.argv.slice(2)));
say({ type: "ready", protocol: 1, bootMs: 5 });
const now = Date.now();
for (const rec of records) say({ type: "record", rec: { ...rec, t: now, ...(rec.kind === "focus-left" && { stopAt: now }) } });
const commands = createInterface({ input: process.stdin }).on("line", (line) => {
  const { cmd, id } = JSON.parse(line);
  if (cmd === "quit") end();
  else say({ type: "drained", id, stats: stats() });
});
if (isExitingEarly) endEarly();

/** Ends as a runtime that fails does: its output closes and its exit code is not 0. */
function endEarly() {
  process.exitCode = 1;
  end();
}

/** Closes what holds the process open. */
function end() {
  commands.close();
  process.stdin.destroy();
}
