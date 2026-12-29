// What a saved page draws at load and once scrolled, loaded normally and with one of its scripts never answered (A11-1074):
//   node draw_probe.mjs <address> <chrome executable>      prints one JSON line of counts for each moment; exits 1, naming it, when a result differs from the expected one
import { chromium } from "@playwright/test";

const VIEWPORT = { width: 1896, height: 988 };
const STALLED_SCRIPT = /_next\/static\/chunks/; // the first request for one of these is never answered
const LOAD_GUARD_MS = 30_000; // the last guard only: the wait ends on the load event
const STALL_GUARD_MS = 8000;
const UNSCROLLED_MS = 6000;
const SCROLL_STEP_PX = 700;
const SCROLL_STEPS_MOST = 80;
const STEPS_AT_THE_END = 4; // the end is reached when the page has not grown for this many steps at its bottom
const SETTLE_MS = 250;

const [address, executablePath] = process.argv.slice(2);
if (!address || !executablePath) { console.error("usage: node draw_probe.mjs <address> <chrome executable>"); process.exit(2); }

const count = (page) => page.evaluate(() => ({
  readyState: document.readyState,
  headings: document.querySelectorAll("h1,h2,h3,h4,h5,h6,[role=heading]").length,
  links: document.querySelectorAll("a[href]").length,
  scrollY: Math.round(scrollY),
}));

async function scrollToTheEnd(page) {
  let atTheEnd = 0;
  for (let step = 0; step < SCROLL_STEPS_MOST && atTheEnd < STEPS_AT_THE_END; step++) {
    await page.mouse.wheel(0, SCROLL_STEP_PX);
    await page.waitForTimeout(SETTLE_MS);
    const bottom = await page.evaluate(() => scrollY + innerHeight >= document.documentElement.scrollHeight - 1);
    atTheEnd = bottom ? atTheEnd + 1 : 0;
  }
}

async function read(browser, stall) {
  const context = await browser.newContext({ viewport: VIEWPORT }); // a context of its own: nothing cached from the other case
  try {
    const page = await context.newPage();
    let held = null;
    if (stall) await page.route("**/*", (route) => {
      const request = route.request();
      if (!held && request.resourceType() === "script" && STALLED_SCRIPT.test(request.url())) held = request.url();
      else route.continue();
    });
    let loaded = false;
    const load = new Promise((resolve) => page.once("load", () => { loaded = true; resolve(); }));
    await page.goto(address, { waitUntil: "commit" });
    await Promise.race([load, page.waitForTimeout(stall ? STALL_GUARD_MS : LOAD_GUARD_MS)]);
    const moment = async (at) => {
      const reading = { at, loaded, ...await count(page) };
      console.log(JSON.stringify({ stall, held: held && held.split("/").pop(), ...reading }));
      return reading;
    };
    const atLoad = await moment(stall ? "after the stall guard" : "at load");
    await page.waitForTimeout(UNSCROLLED_MS);
    const unscrolled = await moment("unscrolled, later");
    await scrollToTheEnd(page);
    const scrolled = await moment("scrolled to the end");
    return { held, atLoad, unscrolled, scrolled };
  } finally { await context.close(); }
}

function differences(normal, stalled) {
  const found = [];
  const expect = (holds, what) => { if (!holds) found.push(what); };
  expect(normal.atLoad.loaded, "normal load: the load event did not fire");
  expect(normal.unscrolled.headings === normal.atLoad.headings,
    `normal load: unscrolled, the headings went from ${normal.atLoad.headings} to ${normal.unscrolled.headings}`);
  expect(normal.scrolled.headings > 2 * normal.atLoad.headings,
    `normal load: scrolling to the end gave ${normal.scrolled.headings} headings, not more than twice the ${normal.atLoad.headings} at load`);
  expect(stalled.held, "stalled load: the page asked for no script to stall");
  expect(!stalled.scrolled.loaded, "stalled load: the load event fired");
  expect(stalled.scrolled.readyState === "interactive", `stalled load: the document is ${stalled.scrolled.readyState}, not interactive`);
  expect(stalled.atLoad.headings === normal.atLoad.headings,
    `stalled load: ${stalled.atLoad.headings} headings, not the ${normal.atLoad.headings} of the normal load before scrolling`);
  expect(stalled.scrolled.scrollY > 0, "stalled load: the page did not scroll, so scrolling showed nothing");
  expect(stalled.scrolled.headings === stalled.atLoad.headings,
    `stalled load: scrolling changed the headings from ${stalled.atLoad.headings} to ${stalled.scrolled.headings}`);
  return found;
}

const browser = await chromium.launch({ executablePath, headless: true, args: ["--no-sandbox"] });
try {
  const found = differences(await read(browser, false), await read(browser, true));
  for (const difference of found) console.error(`DIFFERS  ${difference}`);
  process.exitCode = found.length ? 1 : 0;
} finally { await browser.close(); }
