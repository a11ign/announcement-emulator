import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync, symlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { LABEL } from "../label.ts";
import type { Changes } from "./commands.test.types.ts";
import { END, EVENT, GOOD, HEADER, recordingOf, temporary } from "./stand-ins.ts";

const CLI = fileURLToPath(new URL("../cli.ts", import.meta.url));

const foresay = (...given: string[]) => spawnSync(process.execPath, [CLI, ...given], { encoding: "utf8" });

const ESCAPE = String.fromCodePoint(0x1B);

const saying = (words: string, { end = {}, header = {} }: Changes = {}) => recordingOf([{ ...HEADER, ...header }, { row: "event", event: { ...EVENT, text: words } }, { row: "end", end: { ...END, ...end } }]);

test("diff prints the label, both files, each difference and the counts, and exits 1", () => {
  const ran = foresay("diff", saying("Buy, button"), saying(`Pay${ESCAPE}[2J, button`));
  const lines = ran.stdout.trim().split("\n", Number.MAX_SAFE_INTEGER);
  assert.equal(ran.status, 1, ran.stderr);
  assert.equal(lines[0], LABEL);
  assert.match(lines[1] ?? "", /^first: {2}.*made\.foresay \(NVDA release-1, engine c0ffee, browser 161\.0\.1\.2, http:\/\/site\)$/);
  assert.deepEqual(lines.slice(3), ["page /", "  - focus   Buy, button", "  + focus   Pay\\u001b[2J, button", "1 added, 1 left out, 0 moved"]);
  assert.ok(!ran.stdout.includes(ESCAPE));
});

test("diff exits 0 for no difference", () => {
  const ran = foresay("diff", saying("Buy"), saying("Buy"));
  assert.equal(ran.status, 0, ran.stderr);
  assert.match(ran.stdout, /\nno difference in what is predicted\n$/);
});

test("diff says unknown for what a recording does not name", () => {
  const unnamed = saying("Buy", { header: { engine: null, nvda: null, browserBuild: null } });
  assert.match(foresay("diff", unnamed, unnamed).stdout, /\(NVDA unknown, engine unknown, browser unknown, http:\/\/site\)/);
});

test("diff warns first of a side that is incomplete, and does not call the two the same", () => {
  const cut = saying("Buy", { end: { complete: false, incomplete: ["timeout"] } });
  const ran = foresay("diff", saying("Buy"), cut);
  assert.match(foresay("diff", cut, saying("Buy")).stdout, /^! the first: [\s\S]*not all is in them\n$/);
  assert.equal(ran.status, 0, ran.stderr);
  assert.match(ran.stdout, /^! the second: this recording is incomplete: .*\n/);
  assert.match(ran.stdout, /\nno difference in what the two hold, and not all is in them\n$/);
});

const empty = () => recordingOf([HEADER, { row: "end", end: { ...END, events: 0 } }]);

test("diff of two recordings with nothing predicted says that this proves nothing", () => {
  const ran = foresay("diff", empty(), empty());
  assert.equal(ran.status, 0, ran.stderr);
  assert.match(ran.stdout, /nothing was predicted in either recording\. That is not proof/);
});

test("diff exits 2 with one sentence for a damaged file, for two that cannot be compared and for a wrong command line", () => {
  const damaged = foresay("diff", saying("Buy"), recordingOf([HEADER]));
  assert.deepEqual([damaged.status, damaged.stdout, damaged.stderr.trim().split("\n", Number.MAX_SAFE_INTEGER).length], [2, "", 1]);
  assert.match(damaged.stderr, /is refused: it was cut short/);
  const other = foresay("diff", saying("Buy"), saying("Buy", { header: { options: { sweeps: false, headless: true } } }));
  assert.deepEqual([other.status, other.stdout], [2, ""]);
  assert.match(other.stderr, /cannot be compared: lists is read in the first and not read/);
  const path = saying("Buy");
  for (const line of [[], ["a"], [path, path, path], ["a", "b", "--fast"]]) assert.match(foresay("diff", ...line).stderr, /takes two recordings/, line.join(" "));
});

test("report writes the page beside the recording, readable by its owner alone, and prints its path", () => {
  const path = recordingOf(GOOD);
  const ran = foresay("report", path, "--format", "html");
  assert.deepEqual([ran.status, ran.stdout], [0, `${path}.html\n`], ran.stderr);
  assert.ok(ran.stderr.includes(LABEL));
  assert.equal(statSync(`${path}.html`).mode & 0o777, 0o600);
  assert.match(readFileSync(`${path}.html`, "utf8"), /Buy, button[\s\S]*<\/html>\n$/);
});

test("report keeps a file that is there unless --force, which replaces a link and writes nothing through it", () => {
  const path = recordingOf(GOOD), elsewhere = join(temporary(), "kept");
  writeFileSync(elsewhere, "kept");
  symlinkSync(elsewhere, `${path}.html`);
  const refused = foresay("report", path);
  assert.equal(refused.status, 1);
  assert.match(refused.stderr, /is there already.*--force/);
  assert.equal(foresay("report", path, "--force").status, 0);
  assert.equal(readFileSync(elsewhere, "utf8"), "kept");
  assert.match(readFileSync(`${path}.html`, "utf8"), /^<!doctype html>/);
});

test("report refuses a damaged file with 1 and writes nothing, and a wrong command line with 2", () => {
  const path = recordingOf([HEADER]);
  assert.equal(foresay("report", path).status, 1);
  assert.equal(existsSync(`${path}.html`), false);
  for (const line of [[], ["a", "b"], ["a", "--format", "pdf"], ["a", "--open"]]) assert.equal(foresay("report", ...line).status, 2, line.join(" "));
});
