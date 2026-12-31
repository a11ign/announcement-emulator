import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { expect, test, type Browser } from "@playwright/test";
import { withOneBlinkSettings } from "../corpus/blink-settings.ts";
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
    const start = now(page) - (await page.evaluate(() => performance.now()));
    expect(start - Math.round(start / 1000) * 1000, "the clock starts on a whole second").toBeCloseTo(0, 0);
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

// Scripts of a worker and of a sandboxed frame, one script that several frames share, a frame that goes on to another document before its first is answered, one that is removed before that, and a beacon that never is answered: the page's own session is not told of the end of most of these.
const ELSEWHERE = `<!doctype html><title>elsewhere</title><body>
<script>
  window.ran = [];
  new Worker("worker.js").onmessage = () => window.ran.push("worker");
  addEventListener("message", ({ data }) => window.ran.push(data));
  navigator.sendBeacon("beacon");
  addEventListener("DOMContentLoaded", () => { document.querySelector("[src=never]").src = "frame-3"; document.querySelector("[src=removed]").remove(); });
</script>
<iframe sandbox="allow-scripts" src="frame-1"></iframe><iframe sandbox="allow-scripts" src="frame-2"></iframe><iframe src="never"></iframe><iframe src="removed"></iframe>
<script async src="after.js"></script></body>`;
// Frames that are removed while their documents are held, more of them than the browser has connections for a server, and a file asked for after that.
const LEFT_BEHIND = `<!doctype html><title>left behind</title><body>
<script>
  window.ran = [];
  const frames = Array.from({ length: 8 }, (_, n) => document.body.appendChild(Object.assign(document.createElement("iframe"), { src: "blank?" + n })));
  addEventListener("load", () => {
    for (const frame of frames) frame.src = "blank?again";
    setTimeout(() => { for (const frame of frames) frame.remove(); }, 1);
    setTimeout(() => { document.body.append(Object.assign(document.createElement("script"), { src: "after.js" })); }, 100);
  });
</script></body>`;
const ANSWERS: Record<string, [string, string]> = {
  "left-behind": ["text/html", LEFT_BEHIND],
  blank: ["text/html", "<p>frame</p>"],
  "": ["text/html", ELSEWHERE],
  "worker.js": ["text/javascript", "postMessage(1)"],
  "shared.js": ["text/javascript", "parent.postMessage('frame', '*')"],
  "after.js": ["text/javascript", "window.ran.push('after')"],
  ...Object.fromEntries([1, 2, 3].map((n) => [`frame-${n}`, ["text/html", "<script src='shared.js'></script>"]])),
};

for (const [path, ran] of [["", ["after", "frame", "frame", "frame", "worker"]], ["left-behind", ["after"]]] as const) test(`a file whose end the page is never told of does not hold up the files after it (${path || "elsewhere"})`, async ({ playwright }) => {
  const server = createServer((request, response) => {
    const answer = ANSWERS[request.url!.slice(1).split("?")[0]!];
    if (answer) response.writeHead(200, { "content-type": answer[0] }).end(answer[1]);
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  const context = await browser.newContext();
  try {
    const page = await drawnPage(context);
    const began = Date.now();
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/${path}`);
    await page.waitForTimeout(1000);
    expect(await page.evaluate(() => (window as unknown as { ran: string[] }).ran.sort())).toEqual(ran);
    expect(Date.now() - began, "no step waited until the clock gave a file up").toBeLessThan(25_000);
  } finally {
    await letGo(context);
    await browser.close();
    server.closeAllConnections();
    server.close();
  }
});

test("a script that looks at the clock until some time has passed ends, after as many looks each time, and the time never goes back", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  const server = createServer((_, response) => { response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>waits</title>"); });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const seen: unknown[] = [];
    for (let i = 0; i < 2; i += 1) {
      const context = await browser.newContext();
      const page = await drawnPage(context);
      await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
      seen.push(await page.evaluate(() => [() => performance.now(), () => Date.now(), () => new Date().getTime(), () => +new Date()].map((look) => {
        const began = look();
        let looks = 0;
        while (look() - began < 100) looks += 1;
        return looks;
      })));
      const before = await page.evaluate(() => [performance.now(), Date.now()]);
      await page.waitForTimeout(100);      // less than was added
      const after = await page.evaluate(() => [performance.now(), Date.now()]);
      expect(after[0]).toBeGreaterThanOrEqual(before[0]!);
      expect(after[1]).toBeGreaterThanOrEqual(before[1]!);
      await page.waitForTimeout(1000);
      expect(await page.evaluate(() => performance.now()), "what was added is taken off again").toBeCloseTo(now(page) - (await page.evaluate(() => performance.timeOrigin)), -1);
      expect(await page.evaluate(() => [new Date(0).getTime(), new Date(2026, 0).getFullYear(), new Date() instanceof Date, typeof Date()])).toEqual([0, 2026, true, "string"]);
      await letGo(context);
      await context.close();
    }
    expect((seen[0] as number[])[0]).toBeGreaterThan(9000);
    expect(seen[1]).toEqual(seen[0]);
  } finally {
    await browser.close();
    server.close();
  }
});

test("a frame is dated on the page's own time, as a script reads it", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  const server = createServer((_, response) => { response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>frames</title><p>frames</p>"); });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const context = await browser.newContext();
    const page = await drawnPage(context);
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    await page.evaluate(() => {
      const seen: number[][] = [];
      Object.assign(window, { seen });
      const draw = (at: number) => { seen.push([at, performance.now()]); if (seen.length < 10) requestAnimationFrame(draw); };
      requestAnimationFrame(draw);
    });
    await page.waitForTimeout(1000);
    const seen = await page.evaluate(() => (window as unknown as { seen: number[][] }).seen);
    expect(seen.length).toBe(10);
    for (const [frame, script] of seen) expect(Math.abs(frame! - script!), JSON.stringify(seen)).toBeLessThanOrEqual(1);
    for (const [i, [frame]] of seen.entries()) if (i) expect(frame! - seen[i - 1]![0]!).toBeCloseTo(50, 0);
    await letGo(context);
  } finally {
    await browser.close();
    server.close();
  }
});

test("a font that a field asks for as it takes the focus, and that is not there, holds the page's time up for a step and no longer", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  const server = createServer((request, response) => {
    if (request.url === "/") response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>font</title><style>@font-face { font-family: gone; src: url(/gone.woff2); } input:focus { font-family: gone; }</style><input value='words'>");
    else response.writeHead(404).end();
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const context = await browser.newContext();
    const page = await drawnPage(context);
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    await page.waitForTimeout(500);
    const asked = page.waitForRequest(/gone/);
    await page.evaluate(() => { document.querySelector("input")!.focus(); document.body.getBoundingClientRect(); });
    const from = Date.now();
    await page.waitForTimeout(1000);
    await asked;
    expect(Date.now() - from).toBeLessThan(20_000);
    const pageNow = await page.evaluate(() => performance.timeOrigin + performance.now());
    expect(Math.abs(pageNow - now(page))).toBeLessThan(1);      // the page and the walk go by one time after it
    await letGo(context);
  } finally {
    await browser.close();
    server.close();
  }
});

const NO_MOUSE = "--blink-settings=primaryHoverType=1,availableHoverTypes=1,primaryPointerType=1,availablePointerTypes=1";      // as base.config.ts gives it to a reading
test("an animated image stands still, as the frame asked for while its next picture is drawn may never be answered", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: withOneBlinkSettings([...DRAWN_BY_THE_WALK, NO_MOUSE]) });
  // two pictures of one pixel, a black and a white one, each shown for 100 ms, for ever
  const picture = (index: number) => [0x21, 0xf9, 4, 0, 10, 0, 0, 0, 0x2c, 0, 0, 0, 0, 1, 0, 1, 0, 0, 2, 2, index ? 0x4c : 0x44, 1, 0];
  const gif = Buffer.from([...Buffer.from("GIF89a"), 1, 0, 1, 0, 0x80, 0, 0, 0, 0, 0, 255, 255, 255, 0x21, 0xff, 11, ...Buffer.from("NETSCAPE2.0"), 3, 1, 0, 0, 0, ...picture(0), ...picture(1), 0x3b]);
  const server = createServer((request, response) => {
    if (request.url === "/two.gif") response.writeHead(200, { "content-type": "image/gif" }).end(gif);
    else response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>image</title><img src=/two.gif width=200 height=200 alt=two>");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const context = await browser.newContext();
    const page = await drawnPage(context);
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    const cdp = await context.newCDPSession(page);
    const seen = new Set<string>();
    for (let at = 0; at < 8; at += 1) {
      const shot = cdp.send("Page.captureScreenshot", { format: "png" });      // answered by a frame, which the walk alone draws
      await page.waitForTimeout(150);
      seen.add((await shot).data);
    }
    expect(seen.size).toBe(1);
    expect(await page.evaluate(() => matchMedia("(hover: none) and (pointer: none)").matches)).toBe(true);      // the setting given beside it holds too
    await letGo(context);
  } finally {
    await browser.close();
    server.close();
  }
});

test("a script that asks for the same thing again as soon as it has it gets one answer a step, the same number each time, and the page's time goes on", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  let asked = 0;
  const server = createServer((request, response) => {
    if (request.url?.startsWith("/basket.js")) { asked += 1; response.writeHead(200, { "content-type": "application/json" }).end("{}"); }
    else response.writeHead(200, { "content-type": "text/html" }).end("<!doctype html><title>basket</title><script>let n = 0; const ask = () => fetch('/basket.js?n=' + (n += 1)).then((r) => r.text()).then(ask); ask()</script>");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const counts: number[] = [];
    for (let time = 0; time < 3; time += 1) {
      const context = await browser.newContext();
      const page = await drawnPage(context);
      await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
      const before = asked;
      const from = await page.evaluate(() => performance.now());
      await page.waitForTimeout(1000);      // 20 steps
      expect(await page.evaluate(() => performance.now()) - from).toBeCloseTo(1000, 0);
      counts.push(asked - before);
      await letGo(context);
      await context.close();
    }
    expect(counts).toEqual([20, 20, 20]);
  } finally {
    await browser.close();
    server.close();
  }
});

test("a script that waits where it stands for a thing it has asked for before is given it at once, also behind one that is held up", async ({ playwright }) => {
  const browser = await playwright.chromium.launch({ args: DRAWN_BY_THE_WALK });
  const script = `const ask = (n, isAsync) => { const asked = new XMLHttpRequest(); asked.open("GET", "/thing?n=" + n, isAsync); asked.send(); return asked; };
    setTimeout(() => { ask(1, true); ask(2, true); ask(3, false); document.title = ask(4, false).responseText; }, 500);`;
  const server = createServer((request, response) => {
    if (request.url === "/") response.writeHead(200, { "content-type": "text/html" }).end(`<!doctype html><title>waits</title><script>${script}</script>`);
    else response.writeHead(200, { "content-type": "text/plain" }).end("given");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    const context = await browser.newContext();
    const page = await drawnPage(context);
    await gotoHeld(page, `http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    const from = now(page);
    await page.waitForTimeout(1000);
    expect(await page.title()).toBe("given");
    expect(await page.evaluate(() => performance.timeOrigin + performance.now()) - from).toBeCloseTo(1000, 0);
    await letGo(context);
  } finally {
    await browser.close();
    server.close();
  }
});
