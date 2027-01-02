/** The README's last held-out reading is the newest exam's, and its figures are the exam's committed ones (A11-1237). */
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { Rates } from "./disputed-words.types.ts";
import type { Coverage, LinuxFigures, MacosRates } from "./readme-held-out.types.ts";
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

/** The sentences are whole: one percent stands in more than one of them, so a figure alone would be found in the wrong one (A11-1260). */
function exam7Sentences(): string[] {
  const exam = "production-exam-7";
  const newer = figuresOf(exam, "160.0.8195.19"), older = figuresOf(exam, "159.0.8154.6");
  const newerMacos = macosOf(exam, "160.0.8195.19"), olderMacos = macosOf(exam, "159.0.8154.6");
  const intervals = /^\| 95% interval[^|]*\| (?<newer>[^|]+?) \| (?<older>[^|]+?) \|$/m.exec(readFileSync(join(RESULTS, exam, "README.md"), "utf8"))?.groups;
  assert.ok(intervals, "the exam's Linux intervals");
  return [
    `**${newer.figure} for Chromium 160 and ${older.figure} for Chromium 159** (95% intervals ${intervals.newer} and ${intervals.older})`,
    `${newer.inFigure} of the ${newer.all} things NVDA said were compared (${newer.coverage})`,
    `counted as missed, the figures are ${newer.leftOutMissed} and ${older.leftOutMissed}`,
    `${newerMacos.figure} for Chromium 160 on ${newerMacos.pages} pages and ${olderMacos.figure} for Chromium 159 on ${olderMacos.pages} pages`,
    `with ${newerMacos.covered} and ${olderMacos.covered} of what NVDA said compared`,
  ];
}

/** What the README's line has to say of the build `build` of the exam in the folder `exam`. */
function figuresOf(exam: string, build: string): LinuxFigures {
  const { headline } = read(ratesFile(exam, build)) as Required<Rates>;
  const { inFigure, all } = (read(exam, "coverage.json") as Coverage).readings[build] ?? { inFigure: 0, all: 0 };
  return { figure: percent(headline.agreed / headline.units), inFigure: inFigure.toLocaleString("en-US"), all: all.toLocaleString("en-US"), coverage: percent(inFigure / all), leftOutMissed: percent(headline.agreed / all) };
}

/** The macOS reading of the build `build` of the exam in the folder `exam`. Its share is of all the units NVDA said, as on Linux: `coverage-macos.json`'s own `all` holds only the pages that were compared. */
function macosOf(exam: string, build: string) {
  const { headline, pages } = read(exam, "held-out", build, "devtools-macos", "rates.json") as MacosRates;
  const { all } = (read(exam, "coverage.json") as Coverage).readings[build] ?? { all: 0 };
  return { figure: percent(headline.agreed / headline.units), pages, covered: percent(headline.units / all) };
}

/** `line` says every figure of every build of the exam in the folder `exam`. */
function assertSaysFigures(line: string, exam: string): void {
  const expected = buildsOf(exam).flatMap((build) => Object.values(figuresOf(exam, build)));
  for (const said of expected) assert.ok(line.includes(said), said);
}

test("the README's last held-out reading names the newest exam, with each build's figure and its coverage", () => {
  const newest = Math.max(...examNumbers), exam = `${EXAM_PREFIX}${newest}`;
  const line = README.split("\n").find((text) => text.includes("the last held-out reading"));
  assert.ok(line, "no line names the last held-out reading");
  assert.ok(line.includes(`exam ${newest}:`), `the line does not name exam ${newest}`);
  assert.ok(line.includes(`results/${exam}/README.md`), "no link to the exam");
  assertSaysFigures(line, exam);
});

test("the README gives exam 7's Linux and macOS figures and what each covers", () => {
  const line = README.split("\n").find((text) => text.includes("results/production-exam-7/README.md"));
  assert.ok(line, "no line links to exam 7");
  assert.deepEqual(buildsOf("production-exam-7").toSorted((a, b) => a.localeCompare(b, "en")), ["159.0.8154.6", "160.0.8195.19"], "the sentences below name these builds and no other");
  assertSaysFigures(line, "production-exam-7");
  for (const said of exam7Sentences()) assert.ok(line.includes(said), said);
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
