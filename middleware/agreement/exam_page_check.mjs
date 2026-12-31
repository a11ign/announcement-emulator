// A11-798: the exam's page check. A candidate page is dropped when its document does not answer 200, when it is a bot check, or when it is a consent wall: a consent layer covers at least half the window and either
// locks scrolling or leaves fewer than ten tab stops outside it. A banner that leaves the page usable is not a wall. The rule is production-exam-5/rule.md; the lists are here.
//
//     node agreement/exam_page_check.mjs <chrome> <address>...                (the live pages, or the served copies: the same check on each)
//     node agreement/exam_page_check.mjs --pages <pages.json> <chrome> [--field live|address] [--answers <file>]
//
// Pages run side by side, 8 where memory allows (page_answers.mjs). With --answers, each answer is written to that file as its page ends, and a stopped run does not load the pages the file holds again. The file is removed when the run ends.
//
// Prints {address: {status, title, reasons: [...], ...}}. A page with no reasons passes. Only counts, a title and a verdict are written: no page text is kept (ADR 0047).
import { readFileSync, rmSync } from "node:fs";

import { pooled } from "./frozen_record.mjs";
import { pagesAtOnce, saveAnswers, savedAnswers } from "./page_answers.mjs";

export const WINDOW = { width: 1920, height: 1009 };
export const WALL_COVER = 0.5;       // the share of the window a consent layer covers
export const MIN_STOPS_OUTSIDE = 10;      // fewer tab stops than this outside the layer leaves nothing to walk

/** Titles of the pages a challenge shows in place of the page. */
export const CHALLENGE_TITLES = [/^just a moment\.{0,3}$/i, /^attention required!?( \| cloudflare)?$/i, /^access denied$/i, /^you have been blocked$/i, /^are you a (robot|human)\??$/i, /^(please )?verify (you are|that you('| a)re) (a )?human/i, /^human verification/i, /^security check/i, /^checking your browser/i, /^one more step$/i, /^pardon our interruption/i, /^robot or human\??$/i, /^request blocked$/i, /^captcha/i, /^bot verification/i, /^ddos-guard/i, /^verifying you are human/i];
/** Addresses of the frames a challenge puts on the page. */
export const CHALLENGE_FRAMES = [/challenges\.cloudflare\.com/i, /\/cdn-cgi\/challenge-platform\//i, /google\.com\/recaptcha\/(api2|enterprise)\/anchor/i, /hcaptcha\.com\/captcha/i, /captcha-delivery\.com/i, /px-cdn\.net|perimeterx\.net\/.*captcha/i, /geo\.captcha-delivery/i, /arkoselabs\.com/i, /funcaptcha\.com/i];

export const isChallengeTitle = (title) => CHALLENGE_TITLES.some((re) => re.test(String(title ?? "").trim()));
export const challengeFrames = (frameAddresses) => frameAddresses.filter((a) => CHALLENGE_FRAMES.some((re) => re.test(a)));

/** In the page: the largest consent-like layer in the window, whether scrolling is locked, and the tab stops outside the layer. Counts only. */
export const PAGE_EXPRESSION = `(() => {
  const named = /consent|cookie|gdpr|cmp|privacy|onetrust|didomi|trustarc|cookiebot|usercentrics|sp_message|truste|osano|quantcast|iubenda/i;
  const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && +s.opacity > 0; };
  const layers = [...document.querySelectorAll("body *")].filter((el) => {
    if (!visible(el)) return false;
    const s = getComputedStyle(el);
    if (s.position !== "fixed" && s.position !== "sticky" && s.position !== "absolute") return false;
    const label = [el.id, el.className && el.className.baseVal === undefined ? el.className : "", el.getAttribute("aria-label"), el.getAttribute("role"), el.getAttribute("data-testid")].join(" ");
    return named.test(label) || (el.getAttribute("role") === "dialog" && named.test(el.textContent.slice(0, 400)));
  }).map((el) => { const r = el.getBoundingClientRect(); return { el, width: Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)), height: Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)) }; })
    .sort((a, b) => b.width * b.height - a.width * a.height);
  const top = layers[0];
  const locked = [document.documentElement, document.body].some((el) => ["hidden", "clip"].includes(getComputedStyle(el).overflowY));
  const stops = [...document.querySelectorAll("a[href], button, input:not([type=hidden]), select, textarea, [tabindex]:not([tabindex='-1']), summary")].filter((el) => !el.disabled && visible(el));
  return { layer: top ? { width: top.width, height: top.height } : null, locksScroll: locked, stopsOutside: top ? stops.filter((el) => !top.el.contains(el)).length : stops.length };
})()`;

const NOT_LOADED = "the page did not load";

async function main(argv) {
  const { chromium } = await import("@playwright/test");
  let field = "address", file = null, answers = null;
  const rest = [];
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--pages") file = argv[++i];
    else if (argv[i] === "--field") field = argv[++i];
    else if (argv[i] === "--answers") answers = argv[++i];
    else rest.push(argv[i]);
  }
  const [chrome, ...given] = rest;
  const addresses = file ? JSON.parse(readFileSync(file, "utf8")).sample.map((p) => p[field]) : given;
  const browser = await chromium.launch({ executablePath: chrome });
  const found = savedAnswers(answers, file);
  // a page that did not load is loaded again: stopping a run fails the pages then in flight
  await pooled(addresses.filter((address) => !found[address] || found[address].reasons.some((why) => why.startsWith(NOT_LOADED))), pagesAtOnce(), async (address) => {
    found[address] = await checkOne(browser, address);
    saveAnswers(answers, found);
  });
  await browser.close();
  process.stdout.write(JSON.stringify(Object.fromEntries(addresses.map((address) => [address, found[address]])), null, 1) + "\n");
  if (answers) rmSync(answers, { force: true });      // the run is whole: the next one loads every page again
}

async function checkOne(browser, address) {
  const context = await browser.newContext({ viewport: WINDOW });
  const page = await context.newPage();
  const seen = { status: null, frames: [] };
  page.on("framenavigated", (frame) => { if (frame !== page.mainFrame()) seen.frames.push(frame.url()); });
  try {
    const response = await page.goto(address, { waitUntil: "load", timeout: 45_000 });
    seen.status = response ? response.status() : null;
    await page.waitForTimeout(3000);
    const title = await page.title();
    const consent = await page.evaluate(PAGE_EXPRESSION);
    const frames = [...seen.frames, ...page.frames().map((f) => f.url())];
    return { status: seen.status, title, consent, reasons: reasonsFor({ status: seen.status, title, frames, consent }) };
  } catch (error) {
    return { status: seen.status, reasons: [`${NOT_LOADED}: ${String(error.message).split("\n", 1)[0].slice(0, 120)}`] };
  } finally {
    await context.close();
  }
}

/** Why a page is dropped, in the order the rule lists them; empty when it passes. */
export function reasonsFor({ status, title, frames = [], consent }) {
  const reasons = [];
  if (status !== 200) reasons.push(`the document answers ${status ?? "nothing"}, not 200`);
  if (isChallengeTitle(title)) reasons.push(`a bot check: the title is "${title}"`);
  const challenge = challengeFrames(frames);
  // a challenge widget in a form (a captcha or a Turnstile frame) leaves the page usable: it is a bot check only when fewer than ten tab stops are left outside the layer
  const leftUsable = consent && consent.stopsOutside >= MIN_STOPS_OUTSIDE;
  if (challenge.length > 0 && !leftUsable) reasons.push(`a bot check: a challenge frame (${new URL(challenge[0]).host})`);
  if (consent && consentWall(consent)) reasons.push("a consent wall: a layer covers at least half the window and leaves no usable page");
  return reasons;
}

/**
 * Whether a consent layer is a wall. `layer` is `{ width, height }` of the largest consent layer shown in the window (none when there is not one), `locksScroll` whether the page cannot scroll while it is there,
 * `stopsOutside` how many tab stops are outside it.
 */
export function consentWall({ layer, locksScroll, stopsOutside }, window = WINDOW) {
  if (!layer) return false;
  const cover = (Math.min(layer.width, window.width) * Math.min(layer.height, window.height)) / (window.width * window.height);
  return cover >= WALL_COVER && (Boolean(locksScroll) || stopsOutside < MIN_STOPS_OUTSIDE);
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) await main(process.argv.slice(2));
