// A11-1178: press the sides' keys on a saved page in plain Chromium, with no screen reader, and write where the focus is after each. keys.py builds what it reads and serves the page.
//
//   node press_keys.mjs <asked.json> <answered.json>
//
// `asked` is {url, runs: [{name, startMs, actions: [{atMs, control, key}]}]}: each run loads the page in a context of its own, and each action is a bare Control where `control`, then `key` where it is not null,
// at `startMs + atMs` after the load. `answered` is {browser, runs: [{name, steps: [{action, key, focus}]}]}.
/* global document */      // inside page.evaluate
import { readFileSync, writeFileSync } from "node:fs";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";

import { chromium } from "@playwright/test";

import { holdToServer, VIEWPORT } from "../frozen_record.mjs";

const LOAD_TIMEOUT_MS = 30_000;
const ANSWER_MS = 150;      // for a handler that moves the focus a moment after its key

// The focused element, through open shadow roots and frames of the page's own origin. No place in the tree: a page that adds one element above it between two loads shifts every place.
const focused = () => {
  let element = document.activeElement;
  while (element) {
    let inner = element.shadowRoot?.activeElement;
    try { inner ||= element.contentDocument?.activeElement; } catch { /* a frame of another origin */ }
    if (!inner) break;
    element = inner;
  }
  if (!element || element === element.ownerDocument.body || element === element.ownerDocument.documentElement) return null;
  return { tag: element.tagName.toLowerCase(), id: element.id || null, role: element.getAttribute("role"), name: (element.getAttribute("aria-label") || element.textContent || "").trim().replace(/\s+/g, " ").slice(0, 60), href: element.getAttribute("href") };
};

async function read(page) {
  try { return await page.evaluate(focused); } catch {      // the key sent the page somewhere else: read where it arrived
    await page.waitForLoadState("load", { timeout: LOAD_TIMEOUT_MS });
    return page.evaluate(focused);
  }
}

// One action's keys, and where the focus was after each.
async function act(page, action, { control, key }) {
  const steps = [];
  for (const pressedKey of [control ? "Control" : null, key].filter(Boolean)) {
    await page.keyboard.press(pressedKey);
    await sleep(ANSWER_MS);
    steps.push({ action, key: pressedKey, focus: await read(page) });
  }
  return steps;
}

async function pressed(browser, url, { startMs, actions }) {
  const context = await browser.newContext({ viewport: VIEWPORT, serviceWorkers: "block" });
  try {
    const page = await context.newPage();
    page.on("dialog", (dialog) => { (dialog.type() === "beforeunload" ? dialog.accept() : dialog.dismiss()).catch(() => {}); });
    await holdToServer(context, page, url);
    await page.goto(url, { waitUntil: "load", timeout: LOAD_TIMEOUT_MS });
    const loaded = Date.now();
    const steps = [];
    for (const [action, asked] of actions.entries()) {
      await sleep(Math.max(0, loaded + startMs + asked.atMs - Date.now()));
      steps.push(...await act(page, action, asked));
    }
    return steps;
  } finally {
    await context.close();
  }
}

const [askedPath, answeredPath] = process.argv.slice(2);
const { url, runs } = JSON.parse(readFileSync(askedPath, "utf8"));
const browser = await chromium.launch();
try {
  // side by side, each in its own context: each run is mostly its wait for the page's age
  const answered = await Promise.all(runs.map(async (run) => ({ name: run.name, steps: await pressed(browser, url, run) })));
  writeFileSync(answeredPath, JSON.stringify({ browser: browser.version(), runs: answered }));
} finally {
  await browser.close();
}
