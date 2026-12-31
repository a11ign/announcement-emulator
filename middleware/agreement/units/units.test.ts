/** A11-645: the Parquet the table is queried as, and each saved query of queries.sql, on rows made up for the purpose. */
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

const here = import.meta.dirname;
const stop = { round: "r", build: "b", reading: "devtools-linux", address: "http://capture-host:18101/", channel: "stops", verdict: "miss", class: "unexplained, stops", whose: "foresay" };
/** a stop below a 700-high window at the press, in it after a scroll of 700: smooth scrolling, and the fleet said `off screen` */
const scrolled = {
  ...stop, i: 1, same_control: true, scroll_behavior_html: "smooth", fleet_text_1: "Fees, link, off screen", fleet_says_off_screen: true, fleet_agrees: true,
  before_left: 10, before_top: 900, before_width: 80, before_height: 20, before_scroll_x: 0, before_scroll_y: 0, viewport_width: 1000, viewport_height: 700,
  after_left: 10, after_top: 900, after_width: 80, after_height: 20, after_scroll_x: 0, after_scroll_y: 700,
};
/** a stop whose own box moved into the window, which did not move */
const revealed = { ...scrolled, scroll_behavior_html: "auto", before_top: -50, after_top: 100, after_scroll_y: 0 };
const rows = [
  scrolled,
  { ...scrolled, i: 2, scroll_behavior_html: "auto", fleet_text_1: "News, link", fleet_says_off_screen: false, after_scroll_y: 800 },
  { ...scrolled, i: 3, after_scroll_y: 0 }, // never brought into the window
  { ...scrolled, i: 4, same_control: false, after_scroll_y: 710 }, // Foresay's element is not the fleet's
  { ...scrolled, i: 5, fleet_text_2: "Fees, link", fleet_agrees: false, after_scroll_y: 720 }, // the two captures differ on `off screen`
  { ...stop, i: 6, verdict: "agree", class: "agree", whose: null },
  { ...scrolled, i: 7 }, // the same move of the window as stop 1: its tree was older than that scroll, and it was in view at its press
  { ...revealed, i: 8 },
  { ...revealed, i: 9 },
];

const units = (...commandLine: string[]) => spawnSync(process.execPath, [join(here, "units.mjs"), ...commandLine], { encoding: "utf8" });

const table = (made: Record<string, unknown>[] = rows) => {
  const out = mkdtempSync(join(tmpdir(), "ae-units-"));
  mkdirSync(join(out, "units"));
  writeFileSync(join(out, "units", "units.jsonl"), made.map((row) => `${JSON.stringify(row)}\n`).join(""));
  const built = units("build", out);
  assert.equal(built.status, 0, built.stderr);
  return out;
};

/** the printed table's rows, each as its cells */
const asked = (out: string, ...query: string[]) => {
  const ran = units("query", out, ...query);
  assert.equal(ran.status, 0, ran.stderr);
  return ran.stdout.trim().split("\n").slice(2, -1).map((line) => line.split("|").map((cell) => cell.trim()));
};

const queryNames = [...readFileSync(join(here, "queries.sql"), "utf8").matchAll(/^-- name: (.+)$/gm)].map((found) => found[1]);

test("every saved query runs, and the README names the same ones", () => {
  const out = table();
  try {
    for (const name of queryNames) asked(out, name, "--a", "verdict", "--b", "fleet_agrees");
    const [, section] = /^## Saved queries\n([\s\S]*?)^## /m.exec(readFileSync(join(here, "README.md"), "utf8")) ?? [];
    const named = [...(section ?? "").matchAll(/^\| `([a-z0-9-]+)` \|/gm)].map((found) => found[1]);
    assert.deepEqual(named, queryNames);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("the saved queries answer from the rows", () => {
  const out = table();
  try {
    assert.deepEqual(asked(out, "misses-by-class"), [["r", "b", "devtools-linux", "unexplained, stops", "http://capture-host:18101/", "8"]]);
    assert.deepEqual(asked(out, "two-by-two", "--a", "verdict", "--b", "fleet_agrees"), [["agree", "0", "1", "0"], ["miss", "1", "0", "7"]]);
    assert.deepEqual(asked(out, "fleet-disagrees").map((row) => row.slice(3)), [["5", "Fees, link, off screen", "Fees, link"]]);
    assert.deepEqual(asked(out, "smooth-scroll"), [["r", "b", "devtools-linux", "true", "1", "0"], ["r", "b", "devtools-linux", "false", "2", "1"]]);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("dialog-drift counts the stops inside a modal dialog by the side that saw it", () => {
  const drift = "page drift: dialog";
  const out = table([
    { ...stop, i: 0, dialog: "both" }, { ...stop, i: 1, dialog: "both", verdict: "agree", class: "agree", whose: null },
    { ...stop, i: 2, dialog: "fleet only", whose: drift }, { ...stop, i: 3, dialog: "fleet only", whose: drift }, { ...stop, i: 4, dialog: "foresay only", whose: drift },
    { ...stop, i: 5, dialog: null }, { ...stop, i: 6, channel: "links", dialog: "both" },
  ]);
  try {
    assert.deepEqual(asked(out, "dialog-drift"), [
      ["r", "b", "devtools-linux", "both", "agree", "null", "1"], ["r", "b", "devtools-linux", "both", "miss", "foresay", "1"],
      ["r", "b", "devtools-linux", "fleet only", "miss", drift, "2"], ["r", "b", "devtools-linux", "foresay only", "miss", drift, "1"],
    ]);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("a column no row fills keeps its type, and a query names only a column of the table", () => {
  const out = table();
  try {
    assert.deepEqual(asked(out, "SELECT typeof(consent_vendor), typeof(after_top), count(consent_vendor) FROM units GROUP BY ALL"), [["VARCHAR", "INTEGER", "0"]]);
    const refused = units("query", out, "two-by-two", "--a", "verdict", "--b", "1; drop view units");
    assert.equal(refused.status, 1);
    assert.match(refused.stderr, /--b names a column of the table/);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("a page's control characters do not reach the terminal", () => {
  const out = table();
  try {
    assert.deepEqual(asked(out, "SELECT 'a' || chr(27) || '[2J' || chr(13) || 'b' AS said"), [["a [2J b"]]);
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
});

test("a query before the table is built says what is missing", () => {
  const ran = units("query", join(tmpdir(), "ae-units-none"), "smooth-scroll");
  assert.equal(ran.status, 1);
  assert.match(ran.stderr, /cannot read .*units\.parquet/);
});
