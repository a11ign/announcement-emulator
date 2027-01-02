import { execFile } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { createRequire } from "node:module";
import type { AddressInfo } from "node:net";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import { expect, type Page, test, type TestInfo } from "@playwright/test";

import { noteLoad, Pace, START_MARGIN } from "../corpus/moments.ts";
import type { Serving, Told } from "./a11-1234-asked.types.ts";

/**
 * A11-1234: a paced walk tells the reading of each stop the age at which the box asked NVDA+Tab of it, matched to the box's press by where the walk lands, and waits for that reading. The words that come of it are
 * held by runtime/test_a11_1234_asked.py.
 */
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

const digest = (name: string) => createHash("sha1").update(name).digest("hex").slice(0, 12);
const STARTS = [digest("one"), digest("two")];
/** The second ask is over two seconds after its press, past what the walk waits for a reading that was told nothing. */
const ASKS = [9500, 12_500, null];
const MOMENTS = { lists: 6000, tabs: [8000, 9000, 10_000], tabGap: 50, asks: ASKS, starts: STARTS, escape: 30_000, typing: 31_000 };
const NEAR_MS = 100;

/** A page whose focus the walk finds on each of `names` in turn. */
const focusedOn = (names: string[]) => ({ context: () => ({}), evaluate: () => Promise.resolve(names.shift() ?? "") }) as unknown as Page;

/** The walk's ages after it has made a press onto each of `names`, by `moments` that are not waited for, whose `starts` are given. */
async function agesOfWalkOnto(names: string[], starts = STARTS) {
  const pace = new Pace({ tabs: [1000, 2000], starts }, false);
  const page = focusedOn([...names]);
  noteLoad(page);
  for (const press of names.keys()) {
    await pace.reach(page, { press });
    await pace.landed(page, press);
  }
  return pace.ages.map(({ press, box = press }) => [press, box]);
}

test("the walk's press from which it lands where the box's first presses did is the box's press 0", async () => {
  expect(await agesOfWalkOnto(["before", "one", "two"])).toEqual([[0, -1], [1, 0], [2, 1]]);
  expect(await agesOfWalkOnto(["one", "two"]), "the walks start alike").toEqual([[0, 0], [1, 1]]);
  expect(await agesOfWalkOnto(["before", "one"]), "the first of the box's two presses alone is no match").toEqual([[0, 0], [1, 1]]);
  expect(await agesOfWalkOnto(["a", "b"]), "nothing matches").toEqual([[0, 0], [1, 1]]);
  expect(await agesOfWalkOnto(["A", "A", "BUTTON"], [digest("A"), digest("BUTTON")]), "links that are named alike").toEqual([[0, -1], [1, 0], [2, 1]]);
  const late = [...Array.from({ length: START_MARGIN }, () => "x"), "one"];
  const ages = await agesOfWalkOnto(late);
  expect(ages.at(-1), "past the margin").toEqual([START_MARGIN, START_MARGIN]);
});

test("a paced walk tells each stop when the box asked of it, and presses no Tab before that", async ({}, info) => {
  test.info().skip(!existsSync(join(suite, "..", "agreement", "production_exam.sh")), "tests how the repository measures Foresay, so it runs in the repository alone");
  test.info().skip(process.platform !== "linux", "Chromium lets nobody else draw its frames on macOS");
  test.setTimeout(600_000);
  const { origin, told, server } = await servePage();
  await closingAfter(server, walkMadePage(info, origin));
  expect(told.map((note) => note.step), "not a stop before the walk is known to be at the box's, nor one it asked nothing of, and no Tab while a reading was under way").toEqual(["two"]);
  for (const note of told) expect(Math.abs(note.age - (ASKS[1] ?? 0)), `${note.step} asked at ${note.age} ms`).toBeLessThanOrEqual(NEAR_MS);
});

async function closingAfter(server: Server, work: Promise<void>): Promise<void> {
  try {
    await work;
  } finally {
    server.close();
  }
}

/** The corpus project over the made page at `origin`, with its ages and with no Foresay attached, into the output folder of `info`. */
async function walkMadePage(info: TestInfo, origin: string): Promise<void> {
  const listed = info.outputPath("pages.json");
  writeFileSync(listed, JSON.stringify([{ address: `${origin}/walked.html`, moments: MOMENTS }]));
  const outer = Object.entries(process.env).filter(([key]) => !key.startsWith("ANNOUNCEMENT_EMULATOR"));
  const environment = { ...Object.fromEntries(outer), AE_PAGE_CLOCK: "1", ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: listed, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--reporter=line", `--output=${info.outputPath("walk")}`];
  await promisify(execFile)(process.execPath, commandLine, { cwd: suite, env: environment, maxBuffer: 1 << 26 });
}

/** Serves the made page, and keeps what it tells. */
async function servePage(): Promise<Serving> {
  const told: Told[] = [];
  const server = createServer((request, response) => {
    const { pathname, searchParams } = new URL(request.url ?? "/", "http://made");
    if (pathname === "/note") told.push({ step: searchParams.get("step") ?? "", age: Number(searchParams.get("age")) });
    const body = pathname === "/walked.html" ? readFileSync(join(suite, "pages", "a11-1234", "walked.html")) : "";
    response.writeHead(200, { "content-type": "text/html", "cache-control": "no-store" }).end(body);
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address() as AddressInfo;
  return { server, told, origin: `http://127.0.0.1:${port}` };
}
