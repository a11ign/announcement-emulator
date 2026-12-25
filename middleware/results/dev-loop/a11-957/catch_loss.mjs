// A11-957: loads the saved 18116 with the runtime's page script, its renewal of a replaced frame held back and kept callable, and looks for the loss: a frame that tells no key and no focus move. No screen reader, no runtime.
// Where one is caught: are the frame's listeners gone or there and not reached, and does the real renewal restore them? Prints counts only, never the page's speech (ADR 0047).
// The corpus walk's own warnings name the page's address, so the output is not committed.
//
//   node catch_loss.mjs <folder whose node_modules hold @playwright/test> <address of 18116> [--loads 40] [--jobs 1] [--early-read] [--shipped] [--control]
//
// The loss is only of a document that took the window over after the script ran, which this page's frame does in some loads and not in others (`replacedDocument`). --early-read makes every load one: it reads each `srcdoc` frame's
// `contentDocument` as the frame is put in the page, which is how the script gets into the first document.
// --shipped leaves the script as it is, its renewal automatic: what a reading runs. `replacedDocument` cannot be told there, since the renewal has put the `load` listener on the new document.
// --control takes the frame's keydown and focusin listeners off before the Tabs, to show that the probe reports a loss and that the renewal is what restores it.
import { execFileSync } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const MIDDLEWARE = fileURLToPath(new URL("../../../", import.meta.url));
const corpus = (name) => import(new URL(`../../../sample-suite/tests/corpus/${name}.ts`, import.meta.url));
const { openPage } = await corpus("open");
const { asCaptured } = await corpus("as-captured");
const { scrollThrough } = await corpus("settle");
const { readThrough } = await corpus("read-through");
const { waitForTurning, watchTimers } = await corpus("turning");
const { startAtDocumentStart } = await corpus("start");
const { TAB_PACE_MS } = await corpus("walk");

const FRAME = "#responsive-iframe4";      // the games frame: the walk's stops on it are `IFRAME#responsive-iframe4`
const TABS = 3;
const LOSSES_WANTED = 2;
const VIEWPORT = { width: 1904, height: 1041 };      // the size its fleet records say it was captured in
const BOXES_EDGE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0";      // sample-suite/base.config.ts
const HELD = "window.__aeRenew = () => {";

const { values, positionals } = parseArgs({ allowPositionals: true, options: { loads: { type: "string", default: "40" }, jobs: { type: "string", default: "1" }, control: { type: "boolean", default: false }, "early-read": { type: "boolean", default: false }, shipped: { type: "boolean", default: false } } });
const [project, address] = positionals;
if (!address) throw new Error("usage: node catch_loss.mjs <playwright project> <address> [--loads n] [--jobs n] [--early-read] [--shipped] [--control]");
const { chromium } = createRequire(`${project}/package.json`)("@playwright/test");

const script = execFileSync("python3", ["-c", "import cdp; print(cdp.LISTENER)"], { cwd: `${MIDDLEWARE}runtime`, encoding: "utf8" });
if (script.split(HELD).length !== 2) throw new Error("the page script's renewal is not where this probe holds it back");
const listener = script.replace(HELD, "window.__aeRenew = () => {}; window.__aeRenewHeld = () => {");

const EARLY_READ = `if (window === top) new MutationObserver(() => document.querySelectorAll('iframe[srcdoc]').forEach((frame) => frame.contentDocument)).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ['srcdoc'] });`;

// The frame's own main world. A browser lists a window's listeners only to the context that window is in: asked from the page above, the frame's window has none.
async function frameContext(session, contexts) {
  for (const { id, auxData } of contexts) {
    if (!auxData?.isDefault) continue;
    const answer = await session.send("Runtime.evaluate", { contextId: id, expression: `window.frameElement?.matches('${FRAME}') === true`, returnByValue: true }).catch(() => null);      // a context that has gone cannot be asked
    if (answer?.result.value) return id;
  }
  throw new Error("the frame has no script context");
}

async function listenersOf(session, contextId, expression) {
  const { result } = await session.send("Runtime.evaluate", { contextId, expression, objectGroup: "probe" });      // a listener's handler is given only for an object in a group
  return (await session.send("DOMDebugger.getEventListeners", { objectId: result.objectId })).listeners.map((found) => ({ ...found, target: result.objectId }));
}

async function countListeners(session, contextId) {
  const counted = {};
  for (const name of ["window", "document"]) {
    counted[name] = {};
    for (const { type } of await listenersOf(session, contextId, name)) counted[name][type] = (counted[name][type] ?? 0) + 1;
  }
  return counted;
}

async function takeOff(session, contextId) {
  for (const { type, useCapture, handler, target } of await listenersOf(session, contextId, "window")) {
    if (type !== "keydown" && type !== "focusin") continue;
    await session.send("Runtime.callFunctionOn", { objectId: target, functionDeclaration: "function (type, heard, capture) { this.removeEventListener(type, heard, capture); }", arguments: [{ value: type }, { objectId: handler.objectId }, { value: useCapture }] });
  }
}

async function walkUpToTheFirstTab(context, first) {
  const { page } = await openPage(first, address);
  await asCaptured(page);
  await scrollThrough(page);
  await readThrough(page);
  await waitForTurning(page);
  await page.waitForTimeout(2500);
  await startAtDocumentStart(page);
  if (page !== first) throw new Error("the page crashed on its load, and the script was not on the one opened after it");
  await page.keyboard.press("Tab");
  return page;
}

// The focus goes to the last element before the frame that takes it, and Tab goes on until the frame has it.
async function tabIntoFrame(page) {
  await page.evaluate((selector) => {
    const frame = document.querySelector(selector);
    const before = [...document.querySelectorAll("a[href], button, input, select, textarea, [tabindex]:not([tabindex='-1'])")]
      .filter((el) => el.compareDocumentPosition(frame) === Node.DOCUMENT_POSITION_FOLLOWING && el.checkVisibility({ visibilityProperty: true }) && !el.disabled);
    before.at(-1).focus();
  }, FRAME);
  for (let tries = 0; tries < 5; tries++) {
    await page.keyboard.press("Tab");
    await page.waitForTimeout(TAB_PACE_MS);
    if (await page.evaluate((selector) => document.activeElement === document.querySelector(selector), FRAME)) return;
  }
  throw new Error("no Tab reached the frame");
}

// TABS more Tabs with nothing done to the frame, and a breakpoint on each of its two listeners: does the loss stay until the renewal, and is a listener that tells nothing called at all? (The script's `send` swallows its errors.)
async function tabAndCountCalls(page, told, session, contextId) {
  const calls = {};
  const breakpoints = new Map();
  const paused = ({ hitBreakpoints = [] }) => {
    for (const id of hitBreakpoints) if (breakpoints.has(id)) calls[breakpoints.get(id)] += 1;
    session.send("Debugger.resume").catch(() => {});      // a pause that ended with the frame
  };
  session.on("Debugger.paused", paused);
  await session.send("Debugger.enable");
  for (const { type, handler } of await listenersOf(session, contextId, "window")) {
    if (type !== "keydown" && type !== "focusin") continue;
    calls[type] = 0;
    breakpoints.set((await session.send("Debugger.setBreakpointOnFunctionCall", { objectId: handler.objectId })).breakpointId, type);
  }
  const tabs = await tabInFrame(page, told);
  await session.send("Debugger.disable");
  session.off("Debugger.paused", paused);
  return { tabs, calls };
}

/** Presses TABS Tabs in the frame: what the frame told of them, and how many times its focus moved. */
async function tabInFrame(page, told) {
  const before = told.length;
  let moved = 0;
  for (let i = 0; i < TABS; i++) {
    await page.evaluate((selector) => { window.__was = document.querySelector(selector).contentDocument.activeElement; }, FRAME);
    await page.keyboard.press("Tab");
    await page.waitForTimeout(TAB_PACE_MS);
    moved += await page.evaluate((selector) => window.__was !== document.querySelector(selector).contentDocument.activeElement, FRAME);
  }
  const heard = told.slice(before).filter((event) => event.url === "about:srcdoc");
  const count = (kind) => heard.filter((event) => event.e === kind).length;
  return { moved, keydown: count("keydown"), focusin: count("focusin"), other: heard.length - count("keydown") - count("focusin") };
}

/** Puts the script, and the early read where asked, into a page's documents: gives what the script tells and the script contexts there are. */
async function attach(context, page) {
  const session = await context.newCDPSession(page);
  const told = [], contexts = [];
  session.on("Runtime.bindingCalled", (event) => { if (event.name === "__ae") told.push(JSON.parse(event.payload)); });
  session.on("Runtime.executionContextCreated", (event) => contexts.push(event.context));
  await session.send("Runtime.enable");
  await session.send("Runtime.addBinding", { name: "__ae" });
  await session.send("Page.enable");
  await session.send("Page.addScriptToEvaluateOnNewDocument", { source: values.shipped ? script : listener });
  if (values["early-read"]) await session.send("Page.addScriptToEvaluateOnNewDocument", { source: EARLY_READ });
  return { session, told, contexts };
}

// What a silent frame is asked: are its listeners there, are they called, and (where the renewal is held) does it restore them? The shipped script has renewed the frame by itself, and there is nothing left to call.
async function examine(page, { session, told }, inside) {
  const listeners = await countListeners(session, inside);
  const again = await tabAndCountCalls(page, told, session, inside);
  if (values.shipped) return { listeners, again };
  await page.evaluate((selector) => document.querySelector(selector).contentWindow.__aeRenewHeld(), FRAME);
  const afterRenewal = { ...(await tabAndCountCalls(page, told, session, inside)), listeners: await countListeners(session, inside) };
  return { listeners, again, afterRenewal };
}

async function load() {
  const browser = await chromium.launch({ args: ["--disable-blink-features=AutomationControlled"] });
  try {
    const context = await browser.newContext({ viewport: VIEWPORT, userAgent: BOXES_EDGE, reducedMotion: "reduce" });
    await watchTimers(context);
    const first = await context.newPage();
    const attached = await attach(context, first);
    const { session, told, contexts } = attached;
    const page = await walkUpToTheFirstTab(context, first);
    const runsTheScript = await page.evaluate((selector) => { const frame = document.querySelector(selector); return frame.hasAttribute("srcdoc") && typeof frame.contentWindow.__aeRenew === "function"; }, FRAME);
    if (!runsTheScript) throw new Error("the frame is not a srcdoc frame that runs the script");
    const inside = await frameContext(session, contexts);
    // The script's `load` listener is on the document it was run in. A document with none took the window over after the script ran, which is the only case the renewal acts on.
    const replacedDocument = values.shipped ? null : !(await countListeners(session, inside)).document.load;
    if (values.control) await takeOff(session, inside);
    await tabIntoFrame(page);
    const seen = { build: browser.version(), replacedDocument, tabs: await tabInFrame(page, told) };
    if (seen.tabs.moved === 0) throw new Error("no Tab moved the focus in the frame");
    if (seen.tabs.keydown || seen.tabs.focusin) return { ...seen, lost: false };
    return { ...seen, ...(await examine(page, attached, inside)), lost: true };
  } finally {
    await browser.close();
  }
}

let started = 0, ended = 0, losses = 0, failed = 0, replaced = 0;
async function worker() {
  while (started < Number(values.loads) && losses < LOSSES_WANTED) {
    const number = ++started;
    try {
      const seen = await load();
      losses += seen.lost;
      replaced += seen.replacedDocument;
      console.log(`load ${number}: ${JSON.stringify(seen)}`);
    } catch (error) {
      failed++;
      console.log(`load ${number}: not judged: ${String(error).split("\n")[0].replaceAll(new URL(address).hostname, "capture-host")}`);
    }
    ended++;
  }
}
await Promise.all(Array.from({ length: Number(values.jobs) }, worker));
console.log(`${ended} loads, ${ended - failed} judged, ${values.shipped ? "the script as shipped" : `${replaced} with a replaced document`}, ${losses} caught losses${values.control ? " (control: listeners taken off)" : ""}`);
