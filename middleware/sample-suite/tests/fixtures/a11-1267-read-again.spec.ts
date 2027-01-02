import { execFile } from "node:child_process";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:http";
import { createRequire } from "node:module";
import { type AddressInfo, createServer as createSocket, type Server as SocketServer } from "node:net";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import { expect, test, type TestInfo } from "@playwright/test";

import type { Case, Closable, StandIns, Told, Walked, Work } from "./a11-1267-read-again.types.ts";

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

const CASES: Record<string, Case> = {
  "a page whose strip was moved is loaded again, and read with the strip unmoved at the box's age of its read-through": { page: "strip", clock: "1", isOptionOn: true, loads: 2, asked: { strip: "0", age: MOMENTS.reads, escapes: 1 } },
  "a page with no strip moved is read on the load it has, at the age of its lists": { page: "at-rest", clock: "1", isOptionOn: true, loads: 1, asked: { strip: "0", age: MOMENTS.lists, escapes: 1 } },
  "with the option off a page is loaded as often as before": { page: "strip", clock: "1", isOptionOn: false, loads: 1, asked: undefined },
  "by the real clock a page is loaded as often as before": { page: "strip", clock: "", isOptionOn: true, loads: 1, asked: { strip: "300", age: undefined, escapes: 1 } },
};

for (const [name, { loads, asked, ...walked }] of Object.entries(CASES)) {
  test(name, async ({}, info) => {
    test.setTimeout(300_000);
    const told = await walk(info, walked);
    expect(told.loaded).toHaveLength(loads);
    expect(told.asked.map(({ strip, escapes }) => [strip, escapes]), "the strip, and the one Escape that a load is sent as the box's is").toEqual(asked ? [[asked.strip, asked.escapes]] : []);
    if (asked?.age !== undefined) expect(Math.abs((told.asked[0]?.age ?? 0) - asked.age)).toBeLessThanOrEqual(NEAR_MS);
  });
}

/** The corpus project over the made page that `walked` names, whose files go to the output of the test `info`: how often it was loaded, and what it told when its lists were asked for. */
async function walk(info: TestInfo, walked: Walked): Promise<Told> {
  const told: Told = { loaded: [], asked: [] };
  const server = await serving(told);
  const mark = `a11-1267-${process.pid}-${info.parallelIndex}`;
  const pageClock = await standInClock(mark);
  await runThenClose([server, pageClock], () => runTheCorpusProject(info, walked, { origin: originOf(server), mark }));
  return told;
}

/** Runs `work`, and closes `servers` however it ends. */
async function runThenClose(servers: Closable[], work: Work): Promise<void> {
  try {
    await work();
  } finally {
    for (const server of servers) server.close();
  }
}

/** A server of the made pages, which adds each page it serves to `loaded` and what a page says of the asking to `asked`. */
async function serving({ asked, loaded }: Told): Promise<Server> {
  const server = createServer((request, response) => {
    const { pathname, searchParams } = new URL(request.url ?? "/", "http://made");
    if (pathname === "/note") asked.push({ strip: searchParams.get("shown") ?? "", age: Number(searchParams.get("age")), escapes: Number(searchParams.get("escapes")) });
    const isPage = pathname.endsWith(".html");
    if (isPage) loaded.push(pathname);
    const file = join(suite, "pages", "a11-1267", pathname.slice(1));
    response.writeHead(200, { "content-type": "text/html", "cache-control": "no-store" }).end(isPage ? readFileSync(file) : "");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  return server;
}

const originOf = (server: Server) => `http://127.0.0.1:${(server.address() as AddressInfo).port}`;

const answerEachLine = (data: Buffer | string) => "\n".repeat(data.toString().split("\n").length - 1);

/** A stand-in for the runtime's clock of the worker `mark`, which hears each time of the page's and answers at once. */
async function standInClock(mark: string): Promise<SocketServer> {
  const clock = createSocket((socket) => socket.on("data", (data) => socket.write(answerEachLine(data))));
  await new Promise<void>((resolve) => clock.listen(`/tmp/ae-clock-${mark}.sock`, resolve));
  return clock;
}

/**
 * One run of the corpus project over `page` of the server at `origin`, with the page's `clock` as `AE_PAGE_CLOCK`, the run's word of the option where `isOptionOn`, and the stand-in clock's `mark`. Its files go to
 * the output of the test `info`.
 */
async function runTheCorpusProject(info: TestInfo, { page, clock, isOptionOn }: Walked, { origin, mark }: StandIns): Promise<void> {
  const listed = info.outputPath("pages.json");
  writeFileSync(listed, JSON.stringify([{ address: `${origin}/${page}.html`, moments: MOMENTS }]));
  const outer = Object.entries(process.env).filter(([key]) => !key.startsWith("ANNOUNCEMENT_EMULATOR"));
  const option = isOptionOn && { ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA: "1", ANNOUNCEMENT_EMULATOR_RUN: JSON.stringify({ scrollAsNvda: true, marks: [mark] }) };
  const environment = { ...Object.fromEntries(outer), ...option, AE_PAGE_CLOCK: clock, ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: listed, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=line", `--output=${info.outputPath("walk")}`];
  await promisify(execFile)(process.execPath, commandLine, { cwd: suite, env: environment, maxBuffer: 1 << 26 });
}
