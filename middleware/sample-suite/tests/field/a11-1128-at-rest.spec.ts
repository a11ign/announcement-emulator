import { readFileSync } from "node:fs";

import { expect, type Frame, type Page, test } from "@playwright/test";

import { reachField, walkField } from "../corpus/field.ts";
import { noteFocusTimers } from "../corpus/focus-timers.ts";
import { tabThrough } from "../corpus/walk.ts";
import type { ManifestWithRepository, Reading, TabAndReadFrame, WithGot, WithRuns, WithSaid, WithSent } from "./a11-1128-at-rest.types.ts";

/**
 * A11-1128: a stop is read once the work its focus began has ended: a timer set since the key, and a finite animation or transition of the element or around it.
 * npx playwright test --config playwright.plain.config.ts --project=field a11-1128
 * The words NVDA's code says of the pages are in middleware/runtime/test_a11_1128_at_rest.py. The reading is the runtime's own page script, with what it sends kept in the page.
 */
const pageScript = readFileSync(new URL("../../../runtime/page_script.py", import.meta.url), "utf8");
const LISTENER = /LISTENER = r"""(.*?)"""/s.exec(pageScript)![1]!;
/** Each reading is kept with when it was heard, by the page's clock, and when the last noted timer had then run (-Infinity where none had). */
const HEAR = `window.sent = []; window.runs = []; window.__ae ??= (said) => {
  const heard = performance.now(), ranAt = window[Symbol.for("a11yFocusTimers")]?.ask(0).ranAt;
  window.sent.push({ ...JSON.parse(said), heard, ranAt, runs: [...window.runs] });
};`;
const COLLECT = `${HEAR}\n${LISTENER}`;
/** What the runtime's page script waits after a noted timer has run. */
const STILL_MS = 100;

const readingsOf = (frame: Page | Frame) => frame.evaluate(() => (globalThis as unknown as WithSent).sent.filter((said) => said.e === "reading"));

async function readMade(page: Page, html: string): Promise<Reading> {
  await prepare(page, { "made.html": html });
  await page.goto("/a11-1128/made.html");
  await page.waitForTimeout(200);      // past the listener's own notes of the load, or the key's are taken for a chain of them
  return tabAndRead(page);
}

/** The reading of the stop one Tab reaches, waited for with no key pressed. */
async function tabAndRead(page: Page, frame: TabAndReadFrame = () => page): Promise<Reading> {
  const before = (await readingsOf(frame())).length;
  await page.keyboard.press("Tab");
  await expect.poll(async () => (await readingsOf(frame())).length, { timeout: 3000 }).toBeGreaterThan(before);
  return (await readingsOf(frame())).at(-1)!;
}

/** The noting is put in first, so that the listener meets the wrapped `setTimeout` from its start, as the harder order of the two. */
async function prepare(page: Page, made: Record<string, string> = {}): Promise<void> {
  await noteFocusTimers(page);
  await page.addInitScript({ content: COLLECT });
  await page.route("**/a11-1128/made*.html", (route) => route.fulfill({ contentType: "text/html", body: `<!doctype html><body style="margin: 0">${made[new URL(route.request().url()).pathname.split("/").pop()!]}` }));
}

/** Whether the box the reading has of the stop meets the window. */
async function onScreen(page: Page, { elements }: Reading): Promise<boolean> {
  const [x, y, width, height] = elements[0]!.box!;
  const window = page.viewportSize()!;
  return x! + width! > 0 && y! + height! > 0 && x! < window.width && y! < window.height;
}

test("the walk reads each slide of a slider where the slider brings it", async ({ page }) => {
  await prepare(page);
  await page.goto("/a11-1128/slider.html");
  await tabThrough(page, { waitForReading: true, tabs: 3 });
  const readings = await readingsOf(page);
  expect(readings.map((reading) => Math.round(reading.elements[0]!.box![0]!))).toEqual([0, 0, 0]);
  expect(readings.map((reading) => reading.ended)).toEqual(["still", "still", "still"]);
  expect(readings[1]!.waitedFor).toContain("timer");
});

test("a link in a header that a timer slides in is read on the screen", async ({ page }) => {
  await prepare(page);
  await page.goto("/a11-1128/header.html");
  const reading = await tabAndRead(page);
  expect(await onScreen(page, reading)).toBe(true);
  expect(reading.ended).toBe("still");
  expect(reading.waitedFor).toContain("timer");
});

test("a skip link whose transition waits out a delay is read on the screen", async ({ page }) => {
  await prepare(page);
  await page.goto("/a11-1128/skip-link.html");
  const reading = await tabAndRead(page);
  expect(await onScreen(page, reading)).toBe(true);
  expect(reading).toMatchObject({ ended: "still", waitedFor: ["animation"] });
});

function expectReadAfterItsTimer({ heard, ranAt }: Reading): void {
  expect(ranAt, "a noted timer had run when the reading was heard").toBeGreaterThan(0);
  expect(heard - ranAt).toBeGreaterThanOrEqual(STILL_MS);
}

/** What a page does that is no reason to wait: each is read as soon as a still page, by the same bound. */
const AT_ONCE = 300;
const LINK = '<a id="stop" href="#x">A link</a>';
const onFocus = (body: string) => `${LINK}<script>document.getElementById("stop").addEventListener("focus", () => { ${body} });</script>`;
const animated = (style: string) => `<style>@keyframes fade { to { opacity: 0.5 } } a { display: block; ${style} }</style>${LINK}`;
const READ_AT_ONCE: [string, string][] = [
  ["a still page", LINK],
  ["a page whose own changes keep the listener's timers running", `${LINK}<script>let n = 0; const change = () => { document.body.dataset.n = ++n; requestAnimationFrame(change); }; change();</script>`],
  ["a page that polls by an interval", `${LINK}<script>setInterval(() => {}, 30);</script>`],
  ["a page that polls by a chain of timeouts", `${LINK}<script>const poll = () => setTimeout(poll, 30); poll();</script>`],
  ["an endless animation", animated("animation: fade 100ms infinite")],
  ["a paused animation", animated("animation: fade 10s paused")],
  ["an animation that never advances", `${LINK}<script>document.getElementById("stop").animate([{ opacity: 0.5 }], { duration: 10000 }).playbackRate = 0;</script>`],
  ["an animation elsewhere on the page", `<style>@keyframes fade { to { opacity: 0.5 } } p { animation: fade 10s }</style>${LINK}<p>Elsewhere</p>`],
  ["a timer due after the reading's limit", onFocus("setTimeout(() => {}, 1500);")],
  ["a timer that is cleared", onFocus("clearTimeout(setTimeout(() => {}, 800));")],
  ["a timer cleared as an interval", onFocus("clearInterval(setTimeout(() => {}, 800));")],
  ["a timer set before the key", `${LINK}<script>setTimeout(() => {}, 900);</script>`],
  ["a timer given as a string", onFocus("setTimeout('1', 800);")],
];
for (const [what, html] of READ_AT_ONCE) {
  test(`${what} is not waited for`, async ({ page }) => {
    const reading = await readMade(page, html);
    expect(reading.ended).toBe("still");
    expect(reading.waitedMs).toBeLessThan(AT_ONCE);
  });
}

// The listener notes a change of the page by a timer of its own, which no stop is held for.
test("a focus that changes the page is not waited for by the listener's own timer", async ({ page }) => {
  const reading = await readMade(page, onFocus('document.body.dataset.shown = "yes";'));
  expect(reading.ended).toBe("still");
  expect(reading.waitedFor).toBeUndefined();
});

test("a timer is waited for until 100 ms after it ran, though it moved nothing", async ({ page }) => {
  const reading = await readMade(page, onFocus("setTimeout(() => {}, 400);"));
  expect(reading).toMatchObject({ ended: "still", waitedFor: ["timer"] });
  expectReadAfterItsTimer(reading);
});

test("a chain of timeouts that the focus starts is waited for once", async ({ page }) => {
  const reading = await readMade(page, onFocus("const poll = () => { window.runs.push(performance.now()); setTimeout(poll, 200); }; setTimeout(poll, 200);"));
  expect(reading.ended).toBe("still");
  expectReadAfterItsTimer(reading);
  await expect.poll(() => page.evaluate(() => (globalThis as unknown as WithRuns).runs.length)).toBeGreaterThan(1);
  const [, second] = await page.evaluate(() => (globalThis as unknown as WithRuns).runs);
  expect(reading.ranAt, "the timer the reading waited for is not the chain's second").toBeLessThan(second);
});

test("a timer set by a timer's callback with another delay is waited for too", async ({ page }) => {
  const reading = await readMade(page, onFocus("setTimeout(() => setTimeout(() => window.runs.push(performance.now()), 250), 200);"));
  expect(reading.ended).toBe("still");
  expect(reading.runs, "the second timer had run when the reading was heard").toHaveLength(1);
  expectReadAfterItsTimer(reading);
});

test("the page's timers are given what they were given", async ({ page }) => {
  await readMade(page, onFocus("setTimeout(function (a, b) { window.got = [a, b, this === window]; }, 10, 'a', 'b'); setTimeout('window.said = 1', 10);"));
  await expect.poll(() => page.evaluate(() => [(globalThis as WithGot).got, (globalThis as WithSaid).said])).toEqual([["a", "b", true], 1]);
});

test("a finite animation around the stop is waited for", async ({ page }) => {
  const reading = await readMade(page, `<style>@keyframes fade { to { opacity: 0.5 } } div { animation: fade 500ms }</style><div>${LINK}</div><script>addEventListener("keydown", () => { const d = document.querySelector("div"); d.style.animation = "none"; d.offsetWidth; d.style.animation = ""; }, true);</script>`);
  expect(reading).toMatchObject({ ended: "still", waitedFor: ["animation"] });
  expect(reading.waitedMs).toBeGreaterThanOrEqual(450);
});

/** A still page is read where it was when the page moves or drops the focus during the wait, ahead of what is told of the next focus. */
const OTHER = '<a id="other" href="#y">Another</a>';
const LEFT: [string, string][] = [
  ["moves the focus on by a timer", `${onFocus('setTimeout(() => document.getElementById("other").focus(), 300);')}${OTHER}`],
  ["drops the focus by a timer", onFocus("setTimeout(() => document.activeElement.blur(), 300);")],
  ["takes the element away by a timer", onFocus('setTimeout(() => document.getElementById("stop").remove(), 300);')],
  ["moves the focus on while a transition runs", `${onFocus('document.getElementById("stop").animate([{ opacity: 0.5 }], { duration: 800 }); setTimeout(() => document.getElementById("other").focus(), 300);')}${OTHER}`],
  ["drops the focus while a long animation runs", onFocus('document.getElementById("stop").animate([{ opacity: 0.5 }], { duration: 10000 }); setTimeout(() => document.activeElement.blur(), 300);')],
];
for (const [what, html] of LEFT) {
  test(`a stop is still read where the page ${what}`, async ({ page }) => {
    await prepare(page, { "made.html": html });
    await page.goto("/a11-1128/made.html");
    await page.keyboard.press("Tab");
    await page.waitForTimeout(700);      // told as the focus leaves, well before the reading's limit
    const told = await page.evaluate(() => (globalThis as unknown as ManifestWithRepository).sent.filter((said) => said.e === "focusin" || said.e === "reading"));
    expect(told.slice(0, 2).map((said) => said.e)).toEqual(["focusin", "reading"]);
    expect(told[1]!.stop).toBe(told[0]!.stop);
    expect(told[1]).toMatchObject({ ended: "still" });
  });
}

test("a form's control named as the method that lists animations does not stop the reading", async ({ page }) => {
  const errors: Error[] = [];
  page.on("pageerror", (error) => errors.push(error));
  const reading = await readMade(page, `<form><input name="getAnimations" aria-label="One"></form>`);
  expect(reading.ended).toBe("still");
  expect(errors).toEqual([]);
});

test("a page that never rests is read at the limit", async ({ page }) => {
  const reading = await readMade(page, onFocus('document.getElementById("stop").animate([{ opacity: 0.5 }], { duration: 10000 });'));
  expect(reading).toMatchObject({ ended: "limit", waitedFor: ["animation"] });
});

const FRAME = '<iframe src="made-inner.html" style="border: 0; width: 400px; height: 200px"></iframe>';
const inner = (page: Page) => () => page.frames().find((frame) => frame.url().endsWith("made-inner.html"))!;

for (const [what, outer, within] of [
  ["a timer of the frame", FRAME, onFocus('setTimeout(() => { document.getElementById("stop").style.marginLeft = "50px"; }, 300);')],
  ["a transition of the frame's own element", `<style>@keyframes fade { from { opacity: 0.5 } } iframe.shown { animation: fade 400ms }</style>${FRAME}`,
    onFocus('parent.document.querySelector("iframe").classList.add("shown");')],
] as const) {
  test(`a stop in a frame of the same site waits for ${what}`, async ({ page }) => {
    await prepare(page, { "made.html": outer, "made-inner.html": within });
    await page.goto("/a11-1128/made.html");
    await inner(page)().waitForLoadState();
    // the first Tab gives the frame the focus, and the second may be needed to reach the link in it
    let reading: Reading | undefined;
    for (let tabs = 0; !reading && tabs < 3; tabs += 1) {
      await page.keyboard.press("Tab");
      await page.waitForTimeout(1200);
      reading = (await readingsOf(inner(page)())).at(-1);
    }
    expect(reading!.ended).toBe("still");
    expect(reading!.waitedMs).toBeGreaterThanOrEqual(380);
  });
}

test("the field is returned once the timer its focus set has run", async ({ page }) => {
  await prepare(page, { "made.html": '<input type="text" style="position: fixed; top: -200px"><script>const field = document.querySelector("input"); field.addEventListener("focus", () => setTimeout(() => { field.style.top = "10px"; }, 300));</script>' });
  await page.goto("/a11-1128/made.html");
  await reachField(await walkField(page), { waitForReading: true });
  expect(await page.locator("input").evaluate((field) => Math.round(field.getBoundingClientRect().top))).toBe(10);
});
