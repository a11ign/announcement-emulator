import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { expect, test, type Browser } from "@playwright/test";
import { DRAWN_BY_THE_WALK, drawnPage, during, gotoHeld, letGo, now } from "../corpus/page-clock.ts";

// A page read with its clock in the walk's hand (tests/corpus/page-clock.ts) is the same page however long the computer and the network take (A11-228). It counts its timers and its drawn frames, notes
// which of its files ran first, and asks for one more a while after it has loaded.
const PAGE = `<!doctype html><title>clock</title><body style="height:4000px"><main></main>
<script>
  window.ran = []; window.ticks = 0; window.frames = 0;
  setInterval(() => { window.ticks += 1; }, 20);
  requestAnimationFrame(function frame() { window.frames += 1; requestAnimationFrame(frame); });
  addEventListener("load", () => setTimeout(() => { const late = document.createElement("script"); late.src = "late.js"; document.body.append(late); }, 200));
</script>
<script async src="first.js"></script><script async src="second.js"></script><script async src="moved.js"></script></body>`;

type Delays = Record<string, number>;
async function serve(delays: Delays): Promise<Server> {
  const server = createServer((request, response) => {
    const name = request.url!.slice(1);
    setTimeout(() => {
      if (name === "moved.js") return response.writeHead(302, { location: "/third.js" }).end();
      const isScript = name.endsWith(".js");
      response.writeHead(200, { "content-type": isScript ? "text/javascript" : "text/html" }).end(isScript ? `window.ran.push([${JSON.stringify(name)}, Math.round(performance.now())])` : PAGE);
    }, delays[name] ?? 0);
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  return server;
}

/** What the page is after the same waits, with its files answered after `delays` and the walk itself held up for `heldUpMs` between two waits. */
async function read(browser: Browser, delays: Delays, heldUpMs: number) {
  const server = await serve(delays);
  const context = await browser.newContext();
  try {
    const page = await drawnPage(context);
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    expect((now(page) - (await page.evaluate(() => performance.now()))) % 1000, "the clock starts on a whole second").toBeCloseTo(0, 0);
    const seen: unknown[] = [];
    for (let i = 0; i < 3; i += 1) {
      await page.waitForTimeout(300);
      await new Promise((resolve) => setTimeout(resolve, heldUpMs));
      seen.push(await page.evaluate(() => { const { ran, ticks, frames } = window as unknown as Record<string, unknown>; return { ran: JSON.stringify(ran), ticks, frames, at: Math.round(performance.now()) }; }));
    }
    return seen as { ran: string; ticks: number; frames: number; at: number }[];
  } finally {
    await letGo(context);
    await context.close();
    server.close();
  }
}

test.skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS");
test("a page is the same whichever of its files is slow and however long the walk is held up", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  try {
    const quiet = await read(browser, {}, 0);
    const last = quiet.at(-1)!;
    expect((JSON.parse(last.ran) as [string][]).map(([name]) => name)).toEqual(["first.js", "second.js", "third.js", "late.js"]);
    expect(last.at - quiet[0]!.at).toBe(600);
    expect(last.ticks - quiet[0]!.ticks).toBe(30);
    expect(last.frames - quiet[0]!.frames).toBe(12);
    expect(await read(browser, { "first.js": 400, "moved.js": 200, "late.js": 300 }, 150)).toEqual(quiet);
    // two at once, each with its own clock, as earlier_probes.mjs reads them
    expect(await Promise.all([read(browser, { "": 300, "second.js": 250 }, 0), read(browser, { "first.js": 200 }, 100)])).toEqual([quiet, quiet]);
  } finally {
    await browser.close();
  }
});

test("work that waits for the page has its time go on, and what fails in it fails the walk", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  const server = await serve({});
  const context = await browser.newContext();
  try {
    const page = await drawnPage(context);
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    const at = () => page.evaluate(() => Math.round(performance.now()));
    const began = await at();
    await during(page, (async () => {
      await page.evaluate(() => new Promise((resolve) => setTimeout(resolve, 400)));      // the page's own wait
      await page.waitForTimeout(400);      // and the walk's
    })());
    const took = (await at()) - began;
    expect(took).toBeGreaterThanOrEqual(800);
    expect(took).toBeLessThanOrEqual(1000);
    await expect(during(page, page.evaluate(() => { throw new Error("the page's own"); }))).rejects.toThrow("the page's own");
    await expect(during(page, page.evaluate(() => new Promise(() => {})), 500)).rejects.toThrow("500 ms of its own time");
    await page.waitForTimeout(100);
    expect(await at()).toBeGreaterThan(began + took);
  } finally {
    await letGo(context);
    await browser.close();
    server.close();
  }
});
