import { execFile } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { type AddressInfo, createServer as createSocket } from "node:net";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import { expect, test, type TestInfo } from "@playwright/test";

/**
 * A11-1267: where a paced walk moved a strip ahead of the lists, the reading of the live page is of the page loaded once more, its strips as a load leaves them, at the age at which the box began its read-through.
 * The corpus project walks made pages (../../pages/a11-1267) that answer the reading themselves, with no Foresay attached.
 */
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");
const isInRepository = existsSync(join(suite, "..", "agreement", "production_exam.sh"));
test.beforeEach(() => {
  test.info().skip(!isInRepository, "tests how the repository measures Foresay, so it runs in the repository alone");
  test.info().skip(process.platform !== "linux", "Chromium lets nobody else draw its frames on macOS");
});

/** the box's read-through began long after the page here is loaded and scrolled through, so that the wait for it is seen */
const MOMENTS = { reads: 20_000, lists: 24_000 };
const NEAR_MS = 100;

for (const [name, { page, clock, isOptionOn, loads, asked }] of Object.entries({
  "a page whose strip was moved is loaded again, and read with the strip unmoved at the box's age of its read-through": { page: "strip", clock: "1", isOptionOn: true, loads: 2, asked: { strip: "0", age: MOMENTS.reads } },
  "a page with no strip moved is read on the load it has, at the age of its lists": { page: "at-rest", clock: "1", isOptionOn: true, loads: 1, asked: { strip: "0", age: MOMENTS.lists } },
  "with the option off a page is loaded as often as before": { page: "strip", clock: "1", isOptionOn: false, loads: 1, asked: undefined },
  "by the real clock a page is loaded as often as before": { page: "strip", clock: "", isOptionOn: true, loads: 1, asked: { strip: "300", age: undefined } },
})) {
  test(name, async ({}, info) => {
    test.setTimeout(300_000);
    const walked = await walk(info, { page, clock, isOptionOn });
    expect(walked.loads).toBe(loads);
    expect(walked.asked.map(({ strip }) => strip)).toEqual(asked ? [asked.strip] : []);
    if (asked?.age !== undefined) expect(Math.abs((walked.asked[0]?.age ?? 0) - asked.age)).toBeLessThanOrEqual(NEAR_MS);
  });
}

/** The corpus project over one made page: how often it was loaded, and what it told when its lists were asked for. */
async function walk(info: TestInfo, { page, clock, isOptionOn }: { page: string; clock: string; isOptionOn: boolean; }) {
  const told = { loads: 0, asked: [] as { strip: string; age: number; }[] };
  const server = createServer((request, response) => {
    const { pathname, searchParams } = new URL(request.url ?? "/", "http://made");
    if (pathname === "/note") told.asked.push({ strip: searchParams.get("shown") ?? "", age: Number(searchParams.get("age")) });
    const isPage = pathname.endsWith(".html");
    if (isPage) told.loads += 1;
    response.writeHead(200, { "content-type": "text/html", "cache-control": "no-store" }).end(isPage ? readFileSync(join(suite, "pages", "a11-1267", pathname.slice(1))) : "");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const listed = info.outputPath("pages.json");
  writeFileSync(listed, JSON.stringify([{ address: `http://127.0.0.1:${(server.address() as AddressInfo).port}/${page}.html`, moments: MOMENTS }]));
  const outer = Object.entries(process.env).filter(([key]) => !key.startsWith("ANNOUNCEMENT_EMULATOR"));
  // the run's word of the option, with a stand-in for the runtime's clock, which hears each time of the page's and answers at once
  const mark = `a11-1267-${process.pid}-${info.parallelIndex}`;
  const pageClock = createSocket((socket) => socket.on("data", (data) => socket.write("\n".repeat(data.toString().split("\n").length - 1))));
  await new Promise<void>((resolve) => pageClock.listen(`/tmp/ae-clock-${mark}.sock`, resolve));
  const option = isOptionOn && { ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA: "1", ANNOUNCEMENT_EMULATOR_RUN: JSON.stringify({ scrollAsNvda: true, marks: [mark] }) };
  const environment = { ...Object.fromEntries(outer), ...option, AE_PAGE_CLOCK: clock, ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: listed, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=line", `--output=${info.outputPath("walk")}`];
  try {
    await promisify(execFile)(process.execPath, commandLine, { cwd: suite, env: environment, maxBuffer: 1 << 26 });
  } finally {
    server.close();
    pageClock.close();
  }
  return told;
}
