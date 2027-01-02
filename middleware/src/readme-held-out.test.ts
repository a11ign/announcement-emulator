/** The README's last held-out reading is the newest exam's, and its figures are the exam's committed ones (A11-1237). */
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { Rates } from "./disputed-words.types.ts";
import type { Coverage } from "./readme-held-out.types.ts";
import { percent } from "./supported.ts";

const MIDDLEWARE = fileURLToPath(new URL("..", import.meta.url));
const README = readFileSync(join(MIDDLEWARE, "README.md"), "utf8");
const RESULTS = join(MIDDLEWARE, "results");
const EXAM_PREFIX = "production-exam-";

const read = (...path: string[]) => JSON.parse(readFileSync(join(RESULTS, ...path), "utf8")) as unknown;
const ratesFile = (exam: string, build: string) => join(exam, "held-out", build, "devtools-linux", "rates.json");
const buildsOf = (exam: string) => {
  const held = join(RESULTS, exam, "held-out");
  return existsSync(held) ? readdirSync(held).filter((build) => existsSync(join(RESULTS, ratesFile(exam, build)))) : [];
};
const examNumbers = readdirSync(RESULTS).filter((name) => /^production-exam-\d+$/.test(name) && buildsOf(name).length > 0).map((name) => Number(name.slice(EXAM_PREFIX.length)));

/** What the README's line has to say of the build `build` of the exam in the folder `exam`. */
function figuresOf(exam: string, build: string): string[] {
  const { headline } = read(ratesFile(exam, build)) as Required<Rates>;
  const { inFigure, all } = (read(exam, "coverage.json") as Coverage).readings[build] ?? { inFigure: 0, all: 0 };
  return [percent(headline.agreed / headline.units), inFigure.toLocaleString("en-US"), all.toLocaleString("en-US"), percent(inFigure / all), percent(headline.agreed / all)];
}

test("the README's last held-out reading names the newest exam, with each build's figure and its coverage", () => {
  const newest = Math.max(...examNumbers), exam = `${EXAM_PREFIX}${newest}`;
  const line = README.split("\n").find((text) => text.includes("the last held-out reading"));
  assert.ok(line, "no line names the last held-out reading");
  assert.ok(line.includes(`exam ${newest}:`), `the line does not name exam ${newest}`);
  assert.ok(line.includes(`results/${exam}/README.md`), "no link to the exam");
  const expected = buildsOf(exam).flatMap((build) => figuresOf(exam, build));
  for (const said of expected) assert.ok(line.includes(said), said);
});

/** The rate of exam 3, whose figures are the README's table, of one `build` and tree `source` with disputed words counted, as a whole number of percent. */
function countedPercent(build: string, source: string): number {
  const { headlineWithFleetDiffers: counted } = read("production-exam-3", "held-out", build, source, "rates.json") as Required<Rates>;
  return Math.round((100 * counted.agreed) / counted.units);
}

test("the range the README gives with disputed words counted is the table's exam's", () => {
  const rates = ["160.0.8195.19", "159.0.8154.6"].flatMap((build) => ["devtools-linux", "devtools-macos"].map((source) => countedPercent(build, source)));
  assert.ok(README.includes(`the 1.65 and 1.66 figures are ${Math.min(...rates)}% to ${Math.max(...rates)}%.`));
});
