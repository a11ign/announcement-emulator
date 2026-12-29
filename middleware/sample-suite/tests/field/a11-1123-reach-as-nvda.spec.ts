import { execFile } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { test, expect, type Page } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";
import { reachField, walkField } from "../corpus/field.ts";

// A11-1123: the walk's test reaches its field as NVDA does: the field NVDA's buffer holds, scrolled to as NVDA's `scrollIntoView` scrolls, then focused, and in an agreement run returned once its reading has ended.
// npx playwright test --config playwright.plain.config.ts --project=field a11-1123
// The words NVDA's code says of these pages are in middleware/runtime/test_a11_1123_reach_as_nvda.py. The window is 1008 x 729.
test.beforeEach(async ({ page }) => {
  await page.route("**/a11-1123/*.html", (route) => route.fulfill({ path: fileURLToPath(new URL(`../../pages${new URL(route.request().url()).pathname}`, import.meta.url)) }));
});

const INPUT = "<style>body { margin: 0 } input { display: block; width: 200px; height: 20px; margin: 0; padding: 0; border: 0 }</style>";
const tall = (height: number) => `<div style="height: ${height}px"></div>`;

async function show(page: Page, html: string): Promise<void> {
  await page.setContent(`<!doctype html>${INPUT}${html}`);
}

/** Reaches the walk's field, as the corpus walk does outside an agreement run. */
async function reach(page: Page, { waitForReading = false } = {}) {
  const field = await walkField(page);
  return { field, ...(await reachField(field, { waitForReading })) };
}

/** Where `selector` is in its window, to the pixel. */
const topOf = (page: Page, selector: string) => page.locator(selector).evaluate((element) => Math.round(element.getBoundingClientRect().top));
const scrolled = (page: Page, selector = "html") => page.locator(selector).evaluate((element) => [Math.round(element.scrollLeft), Math.round(element.scrollTop)]);
const CENTRED = Math.floor((729 - 20) / 2);      // the scroll is a whole number of pixels

/** A stand-in for the runtime's reading (`__aeReading`): still to come until the page says `event`. */
async function readingUntil(page: Page, event: "scrollend" | "transitionend", box?: string): Promise<void> {
  await page.evaluate(([ending, of]) => {
    let ended = false;
    (of ? document.querySelector(of)! : document).addEventListener(ending!, () => { ended = true; }, { once: true });
    (window as unknown as { __aeReading: () => boolean }).__aeReading = () => !ended;
  }, [event, box ?? ""]);
}

test("a field below the window is at rest, on the screen, once it is reached", async ({ page }) => {
  await page.goto("/a11-1123/below.html");
  await readingUntil(page, "transitionend");

  await reach(page, { waitForReading: true });

  expect(await page.locator("#field").evaluate((element) => Math.round(element.getBoundingClientRect().left))).toBe(0);
});

test("where no reading is waited for, the field is returned as it is focused", async ({ page }) => {
  await page.goto("/a11-1123/below.html");
  await page.evaluate(() => { (window as unknown as { __aeReading: () => boolean }).__aeReading = () => true; });
  const started = Date.now();

  expect((await reach(page)).reached).toBe("focused");

  expect(Date.now() - started).toBeLessThan(1500);      // the reading's guard is 2 s
});

test("a field partly inside a scrolling box is brought to the box's centre", async ({ page }) => {
  await page.goto("/a11-1123/box.html");

  await reach(page);

  expect(await scrolled(page, "#box")).toEqual([0, 100]);      // 190 + 20 / 2 - 200 / 2; `focus()` alone stops at 10
});

test("the browser's smooth page scrolls smoothly, and the field is on the screen once it is reached", async ({ page }) => {
  await page.goto("/a11-1123/smooth.html");
  expect(await page.evaluate(() => { scrollTo({ top: 2000 }); return scrollY; }), "a smooth page has not arrived as it is asked to").toBeLessThan(2000);
  await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
  await readingUntil(page, "scrollend");

  await reach(page, { waitForReading: true });

  expect(await topOf(page, "#field")).toBe(CENTRED);
});

test("a field of no width that NVDA's buffer holds is the walk's field", async ({ page }) => {
  await page.goto("/a11-1123/no-width.html");

  const { field } = await reach(page);

  await expect(field).toHaveAttribute("id", "none");
  await expect(page.locator("#none")).toBeFocused();
});

for (const [name, html] of [
  ["one not displayed", '<input style="display: none">'],
  ["an invisible one", '<input style="visibility: hidden">'],
  ["one in closed details", "<details><summary>More</summary><input></details>"],
] as const) {
  test(`a field before the walk's is still passed over: ${name}`, async ({ page }) => {
    await show(page, `${html}<input id="mine">`);

    await expect((await reach(page)).field).toHaveAttribute("id", "mine");
  });
}

test("a field with no box of its own counts for what is in it, and one in a shadow root is found", async ({ page }) => {
  await show(page, '<div contenteditable style="display: contents"><p id="words">Words</p></div><input>');
  await expect((await reach(page)).field).toHaveText("Words");

  await show(page, '<div id="host"></div><input><script>host.attachShadow({ mode: "open" }).innerHTML = `<div id="inner"></div>`; host.shadowRoot.getElementById("inner").attachShadow({ mode: "open" }).innerHTML = `<input id="deep">`;</script>');
  await expect((await reach(page)).field).toHaveAttribute("id", "deep");
});

test("a field already in view does not move, in a scrolling box or out of one", async ({ page }) => {
  await show(page, `${tall(100)}<div id="box" style="height: 200px; overflow: auto">${tall(150)}<input>${tall(600)}</div>${tall(3000)}`);
  await page.locator("#box").evaluate((box) => { box.scrollTop = 30; });
  await page.evaluate(() => scrollTo(0, 40));

  await reach(page);

  expect(await scrolled(page, "#box")).toEqual([0, 30]);
  expect(await scrolled(page)).toEqual([0, 40]);
});

test("a field that is wider than what shows it is not moved sideways", async ({ page }) => {
  await show(page, '<div id="box" style="width: 300px; overflow: auto"><div style="width: 900px"><div role="textbox" tabindex="0" style="width: 600px; height: 20px"></div></div></div>');
  await page.locator("#box").evaluate((box) => { box.scrollLeft = 100; });

  await reach(page);

  expect(await scrolled(page, "#box")).toEqual([100, 0]);
});

test("a field partly past the side is brought to the centre of that axis", async ({ page }) => {
  await show(page, '<div id="box" style="width: 400px; overflow: auto"><div style="width: 2000px"><input style="margin-left: 300px"></div></div>');

  await reach(page);

  expect(await scrolled(page, "#box")).toEqual([200, 0]);      // 300 + 200 / 2 - 400 / 2; `focus()` alone does not move sideways
});

test("each box is judged by itself, from the inner one out, and so is the window", async ({ page }) => {
  await show(page, `${tall(1000)}<div id="outer" style="height: 300px; overflow: auto">${tall(400)}<div id="inner" style="height: 200px; overflow: auto">${tall(500)}<input>${tall(600)}</div>${tall(900)}</div>${tall(2000)}`);

  await reach(page);

  expect(await scrolled(page, "#inner")).toEqual([0, 410]);      // 500 + 10 - 100
  expect(await scrolled(page, "#outer")).toEqual([0, 350]);      // the field is at 400 + 90 in it, its centre 500; less 150
  expect(await topOf(page, "input")).toBe(CENTRED);
});

test("a smooth box's own end is used to judge the boxes around it", async ({ page }) => {
  await show(page, `${tall(1000)}<div id="box" style="height: 200px; overflow: auto; scroll-behavior: smooth">${tall(5000)}<input>${tall(600)}</div>${tall(2000)}`);
  await readingUntil(page, "scrollend", "#box");

  await reach(page, { waitForReading: true });

  expect(await scrolled(page, "#box")).toEqual([0, 4910]);
  expect(await scrolled(page)).toEqual([0, 736]);      // the box is at 1000, its centre at 1100, the window's 364.5
});

test("a box scrolls no further than its end, and what is around it shows where that leaves the field", async ({ page }) => {
  await show(page, `${tall(1000)}<div style="height: 400px; overflow: auto">${tall(1000)}<input></div>${tall(2000)}`);

  await reach(page);

  expect(await topOf(page, "input")).toBe(CENTRED);      // at the box's foot, not its centre
});

test("a box that hides its overflow is scrolled, and one that only clips is not", async ({ page }) => {
  await show(page, `<div id="hidden" style="height: 200px; overflow: hidden">${tall(500)}<input>${tall(500)}</div>`);
  await reach(page);
  expect(await scrolled(page, "#hidden")).toEqual([0, 410]);

  await show(page, `<div id="clip" style="height: 200px; overflow: clip">${tall(100)}<input></div>`);
  await reach(page);
  expect(await scrolled(page, "#clip")).toEqual([0, 0]);
});

test("the scroll padding and the margin of the box that holds the field move the centre", async ({ page }) => {
  await show(page, `<style>html { scroll-padding-top: 100px; scroll-padding-bottom: 10% }</style>${tall(2000)}<input>${tall(2000)}`);
  await reach(page);
  expect(await topOf(page, "input")).toBe(Math.round((100 + 729 - 72.9 - 20) / 2));

  await show(page, `${tall(2000)}<div style="scroll-margin: 60px 0 0"><input></div>${tall(2000)}`);
  await page.evaluate(() => scrollTo(0, 0));
  await reach(page);
  expect(await topOf(page, "input")).toBe(CENTRED + 30);
});

test("a box that runs backwards is scrolled to what is before its start", async ({ page }) => {
  await show(page, `<div id="column" style="height: 200px; overflow: auto; display: flex; flex-direction: column-reverse"><div style="flex: none; height: 500px"></div><input style="flex: none"><div style="flex: none; height: 500px"></div></div>`);
  await reach(page);
  expect(await scrolled(page, "#column")).toEqual([0, -410]);

  await show(page, '<div id="rtl" dir="rtl" style="width: 400px; overflow: auto"><div style="width: 2000px"><input style="margin-right: 700px"></div></div>');
  await reach(page);
  expect(await scrolled(page, "#rtl")).toEqual([-600, 0]);      // 700 + 100 - 200
});

test("an absolute field is held by its containing block, not by a box it has left", async ({ page }) => {
  await show(page, `${tall(2000)}<div id="left" style="height: 100px; overflow: auto">${tall(300)}<input style="position: absolute; top: 3000px"></div>${tall(2000)}`);

  await reach(page);

  expect(await scrolled(page, "#left")).toEqual([0, 0]);
  expect(await topOf(page, "input")).toBe(CENTRED);
});

test("a fixed field past the window scrolls nothing", async ({ page }) => {
  await show(page, `<input style="position: fixed; top: 2000px">${tall(5000)}`);

  await reach(page);

  expect(await scrolled(page)).toEqual([0, 0]);
});

for (const [where, src] of [["the same site", ""], ["another site", "http://other.test"]] as const) {
  test(`a frame of ${where} is scrolled to by what is in it`, async ({ page }) => {
    const inside = `<!doctype html>${INPUT}${tall(2000)}<input>${tall(2000)}`;
    await page.route("**/inside.html", (route) => route.fulfill({ contentType: "text/html", body: inside }));
    await page.route("**/outside.html", (route) => route.fulfill({ contentType: "text/html", body: `<!doctype html>${INPUT}${tall(3000)}<iframe src="${src}/inside.html" style="height: 1500px; border: 0; padding: 10px 0 0"></iframe>${tall(3000)}` }));
    await page.goto("/outside.html");

    await reach(page);

    // the field's centre is 2010 in the frame's document, at 750 in the frame's window, which starts 10 px inside the frame
    expect(await topOf(page, "iframe")).toBe(-396);      // 729 / 2 - 760, the scroll being a whole number of pixels
  });
}

const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

// A reading runs the corpus project as an agreement run, where the walk has read the page between its Tabs before it asks for its field, which the tests above do not: the project is run itself, so, on a local page.
// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none, since the walk is a run of its own
test("the corpus walk itself reaches the walk's field and types into it", async ({}, info) => {
  test.setTimeout(240_000);
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify([{ address: "/a11-1123/no-width.html" }]));
  // a run of its own: a server on a port of its own (base.config.ts), and its results kept out of this run's
  const env = { ...process.env, ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const args = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=json", `--output=${info.outputPath("corpus")}`];
  const { stdout } = await promisify(execFile)(process.execPath, args, { cwd: suite, env, maxBuffer: 1 << 26 }).catch((error: { stdout: string }) => error);
  const [walk] = (JSON.parse(stdout) as JSONReport).suites.flatMap((s) => s.specs.flatMap((spec) => spec.tests.map((t) => t.results.at(-1)!)));

  expect(walk!.errors.map((error) => error.message)).toEqual([]);
  const reached = walk!.attachments.find((attachment) => attachment.name === "test-field.json")!;
  expect(JSON.parse(Buffer.from(reached.body!, "base64").toString())).toEqual({ reached: "focused" });
});

test("the fields keep the CSS selector's order around a slot: one hidden from NVDA is not taken for the one beside it", async ({ page }) => {
  await show(page, '<div id="host"><input id="light"></div><script>host.attachShadow({ mode: "open" }).innerHTML = `<input aria-hidden="true"><slot></slot>`;</script>');

  await expect((await reach(page)).field).toHaveAttribute("id", "light");
});

test("an editor with no box of its own counts for its words", async ({ page }) => {
  await show(page, '<div contenteditable id="editor" style="display: contents">Words</div><input>');

  await expect((await reach(page)).field).toHaveAttribute("id", "editor");
});

test("a page that was already read, and has changed the DOM's methods, gives the same field", async ({ page }) => {
  await show(page, '<input style="display: none"><input id="mine"><script>Element.prototype.checkVisibility = () => false;</script>');
  await page.locator("#mine").evaluate((element) => element.id);

  await expect((await reach(page)).field).toHaveAttribute("id", "mine");
});

/** Runs `what` in the page as the walk scrolls, before the scroll: the page's own handlers of a scroll come a frame later, at no fixed point of the walk. */
const asItScrolls = (what: string) => `<script>const by = Element.prototype.scrollBy; Element.prototype.scrollBy = function (to) { ${what}; by.call(this, to); };</script>`;

test("the field scrolled to is the one focused, though the scroll shows one before it", async ({ page }) => {
  await show(page, `<input id="early" style="display: none">${tall(3000)}<input id="late">${tall(3000)}${asItScrolls('early.style.display = "block"')}`);

  await reach(page);

  await expect(page.locator("#late")).toBeFocused();
});

test("a field the page draws again as it is scrolled to is still reached", async ({ page }) => {
  await show(page, `${tall(3000)}<input id="mine">${tall(3000)}${asItScrolls("mine.replaceWith(mine.cloneNode())")}`);

  expect((await reach(page)).reached).toBe("focused");

  await expect(page.locator("#mine")).toBeFocused();
});

for (const [how, style] of [["zoomed", "zoom: 2"], ["scaled down", "transform: scale(0.5); transform-origin: 0 0"]] as const) {
  test(`a ${how} box is scrolled by its own lengths`, async ({ page }) => {
    // the field is partly shown, so that the box scrolls it to its centre: 190 + 10 - 100, in the box's own pixels
    await show(page, `<div id="box" style="height: 200px; overflow: auto; ${style}">${tall(190)}<div role="textbox" tabindex="0" style="height: 20px"></div>${tall(600)}</div>`);

    await reach(page);

    expect(await scrolled(page, "#box")).toEqual([0, 100]);
  });
}

test("a modal dialog's field is not held by the scroller the dialog is written in", async ({ page }) => {
  await show(page, `<div id="box" style="height: 100px; overflow: auto; transform: scale(1)">${tall(300)}<dialog id="dialog"><input></dialog>${tall(300)}</div><script>dialog.showModal();</script>`);

  await reach(page);

  expect(await scrolled(page, "#box")).toEqual([0, 0]);
});

for (const property of ["translate: 0 0", "will-change: transform"]) {
  test(`a box with ${property} holds the fixed field in it, and is scrolled for it`, async ({ page }) => {
    await show(page, `<div id="box" style="height: 200px; overflow: auto; ${property}"><div role="textbox" tabindex="0" style="position: absolute; top: 500px; height: 20px; width: 100px"></div>${tall(1000)}</div>`);

    await reach(page);

    expect(await scrolled(page, "#box")).toEqual([0, 410]);
  });
}

test("a window that runs right to left by its body is scrolled leftwards", async ({ page }) => {
  await show(page, '<body dir="rtl"><div style="width: 3000px"><div role="textbox" tabindex="0" style="width: 200px; height: 20px; margin-right: 900px"></div></div>');

  await reach(page);

  expect((await scrolled(page))[0]).toBe(-496);      // 900 + 100 - 1008 / 2
});
