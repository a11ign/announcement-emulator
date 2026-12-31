// A11-742: does a page open a dialog AFTER it loaded, partway through a keyboard walk, and what takes the focus? The probe opens each address in Playwright's Chromium, walks it as sample-suite/tests/corpus/walk.ts does
// (load, 2.5 s, Tab at 100 ms), and after each step reads the dialogs of the top document, of every frame on the same site and of every frame on another site, by the rule of the fleet's own watch (screenreader-worker
// dialog-watch.ts): [role=dialog], [role=alertdialog], [aria-modal=true] and an open <dialog> that are visible and not under aria-hidden. Only counts and roles are kept (ADR 0047): no name, no text, no tree.
//
//     node agreement/late_dialog_probe.mjs [--mode walk|pace|idle|scroll] [--steps <n>] [--out <file.json>] <address>...
//     node agreement/late_dialog_probe.mjs --pages <pages.json> ...      (a list of addresses, or objects with `live`, `address` or `url`)
//
// walk: Tab at 100 ms. pace: Tab at 1040 ms (the fleet's pace). idle: no key and no scroll, a sample every 250 ms. scroll: the page scrolled by a screen each 250 ms, no key. The answer says, for each address, when a dialog
// was first seen (ms from the navigation, and after which Tab), in which scope, what its role and aria-modal were, and where the focus was then: which says what triggered it (time, scroll, a focus move).
import { readFileSync, writeFileSync } from "node:fs";

import { chromium } from "@playwright/test";

export const MODES = { walk: { key: 100 }, pace: { key: 1040 }, idle: { sample: 250 }, scroll: { sample: 250, scroll: true } };
export const SETTLE_MS = 2500;      // the walk's own wait after the load (corpus/walk.ts, corpus.spec.ts)

/** The page-side sampler, as an expression: the dialogs the fleet's watch would find, and where the focus is. Counts and roles only. */
export const SAMPLE_EXPRESSION = `(() => {
  const found = [...document.querySelectorAll("[role='dialog'], [role='alertdialog'], [aria-modal='true'], dialog[open]")]
    .filter((el) => el.isConnected && !el.closest("[aria-hidden='true']") && (typeof el.checkVisibility !== "function" || el.checkVisibility()));
  const active = document.activeElement;
  const inside = (el) => !!active && el.contains(active);
  const modal = (el) => { if (el.getAttribute("aria-modal") === "true") return true; try { return el.matches(":modal"); } catch (x) { return false; } };
  return {
    dialogs: found.map((el) => ({ role: el.getAttribute("role") === "alertdialog" ? "alertdialog" : "dialog", modal: modal(el), ariaModal: el.getAttribute("aria-modal"), focusInside: inside(el), focusables: el.querySelectorAll("a[href], button, input, select, textarea, [tabindex]").length })),
    focusTag: active ? active.tagName.toLowerCase() : null,
    focusInFrame: !!active && (active.tagName === "IFRAME" || active.tagName === "FRAME"),
    viewport: { w: innerWidth, h: innerHeight },
  };
})()`;

export const hostOf = (address) => { try { return new URL(address).host; } catch { return ""; } };

/** The scope of a frame against the page that holds it. */
export const scopeOf = (frameAddress, pageAddress) => siteOf(hostOf(frameAddress)) === siteOf(hostOf(pageAddress)) ? "same-site-frame" : "cross-site-frame";

/** The registrable part of a host, roughly: the last two labels (three for a two-letter country code under a short second label). Same-site means these are equal. */
export function siteOf(host) {
  const labels = String(host).toLowerCase().split(".").filter(Boolean);
  if (labels.length <= 2) return labels.join(".");
  const [sld, tld] = labels.slice(-2);
  return (tld.length === 2 && sld.length <= 3 ? labels.slice(-3) : labels.slice(-2)).join(".");
}

const flag = (commandLine, name) => { const at = commandLine.indexOf(name); return at === -1 ? null : commandLine.splice(at, 2)[1]; };

async function main(commandLine) {
  const out = flag(commandLine, "--out"), pagesFile = flag(commandLine, "--pages"), modes = (flag(commandLine, "--mode") ?? "walk,pace,idle,scroll").split(","), steps = Number(flag(commandLine, "--steps") ?? 60);
  const fromFile = pagesFile ? JSON.parse(readFileSync(pagesFile, "utf8")) : [];
  const addresses = [...fromFile.map((p) => (typeof p === "string" ? p : p.live ?? p.address ?? p.url)), ...commandLine].filter(Boolean);
  const browser = await chromium.launch();
  const results = [];
  for (const address of addresses) {
    const byMode = {};
    for (const mode of modes) byMode[mode] = await probeOne(browser, address, mode, mode === "idle" || mode === "scroll" ? Math.round(steps * 1.7) : steps);
    results.push({ address, byMode, ...triggerOf(byMode) });
    console.error(`${address}: ${results.at(-1).trigger}`);
  }
  const version = browser.version();
  await browser.close();
  const body = JSON.stringify({ browser: version, steps, results }, null, 1);
  if (out) writeFileSync(out, `${body}\n`); else console.log(body);
}

/** One address in one mode. `steps` is how many Tab presses (or samples) to take. */
export async function probeOne(browser, address, mode, steps) {
  const context = await browser.newContext({ viewport: { width: 1920, height: 1009 } });
  const page = await context.newPage();
  page.on("dialog", (d) => { void d.dismiss().catch(() => {}); });
  const samples = [], unread = {};
  const t0 = Date.now();
  let failure = null;
  try {
    await page.goto(address, { waitUntil: "load", timeout: 45_000 });
    await page.waitForTimeout(SETTLE_MS);
    const m = MODES[mode];
    for (let i = 1; i <= steps; i++) {
      await takeStep(page, m);
      const got = await sampleAll(page, address, m.key ? i : 0, t0);
      samples.push(...got.samples);
      for (const scope of got.unread) unread[scope] = (unread[scope] ?? 0) + 1;
    }
  } catch (error) { failure = String(error.message ?? error).split("\n", 1)[0].slice(0, 120); }
  await context.close();
  return { mode, ...summarise(samples), ...((Object.keys(unread).length > 0) && { framesUnread: unread }), ...(failure && { error: failure }) };
}

/**
 * What a run of samples says. A sample is `{ tMs, step, scope, host?, dialogs, focusInFrame, frameHasFocus? }`, one for each scope read after a step. `first` is the first sample that holds a dialog, for each scope
 * (`top`, `same-site-frame`, `cross-site-frame`), with its role, aria-modal, whether the focus was inside it and how many controls it holds; `focusMoved` is the first sample at which the focus was in a frame.
 */
export function summarise(samples) {
  const first = {};
  for (const s of samples) {
    if (s.dialogs.length === 0 || first[s.scope]) continue;
    const d = s.dialogs.find((x) => x.modal) ?? s.dialogs[0];
    first[s.scope] = { tMs: s.tMs, step: s.step, role: d.role, modal: d.modal, ariaModal: d.ariaModal, focusInside: d.focusInside, focusables: d.focusables, ...(s.host && { host: s.host }), dialogs: s.dialogs.length };
  }
  const moved = samples.find((s) => s.scope === "top" && s.focusInFrame);
  const trapped = samples.filter((s) => s.dialogs.some((d) => d.modal && d.focusInside)).length;
  return { first, focusMoved: moved ? { tMs: moved.tMs, step: moved.step } : null, samplesWithFocusInsideAModal: trapped, samples: new Set(samples.map((s) => s.tMs)).size };
}

async function sampleAll(page, pageAddress, step, t0) {
  const tMs = Date.now() - t0, samples = [], unread = [];
  const read = async (frame, scope, host) => {
    const got = await readFrame(frame, { tMs, step, scope, ...(host && { host }) });
    if (got.sample) samples.push(got.sample); else unread.push(got.unread);
  };
  await read(page.mainFrame(), "top");
  for (const frame of page.frames()) if (frame !== page.mainFrame() && frame.url() && !frame.url().startsWith("about:")) await read(frame, scopeOf(frame.url(), pageAddress), hostOf(frame.url()));
  return { samples, unread };
}

/** One frame's sample: `{ sample }`, or `{ unread: scope }` when the frame could not be read (it detached, or it would not answer): the answer says so, and no dialog is claimed absent for it. */
export async function readFrame(frame, at) {
  try { return { sample: { ...at, ...(await frame.evaluate(SAMPLE_EXPRESSION)) } }; } catch { return { unread: at.scope }; }
}

/** One step of a mode: a Tab and its pace, or a wait with a scroll before it. */
async function takeStep(page, mode) {
  if (mode.key) await page.keyboard.press("Tab");
  else if (mode.scroll) await page.mouse.wheel(0, 900);
  await page.waitForTimeout(mode.key ?? mode.sample);
}

/** What a first sighting says of the trigger, as far as the mode can: no key and no scroll (`idle`) shows it is time, a scroll that shows it nothing earlier is the scroll, a walk alone does not tell a key from a timer. */
export function triggerOf(byMode) {
  const when = (mode) => Object.values(byMode[mode]?.first ?? {}).map((f) => f.tMs).sort((a, b) => a - b)[0];
  const idle = when("idle"), scroll = when("scroll");
  if (idle !== undefined) return { trigger: "time", evidence: `with no key and no scroll, a dialog was in a sample at ${idle} ms` };
  if (scroll !== undefined) return { trigger: "scroll", evidence: `after a scroll, at ${scroll} ms, and none with no key and no scroll` };
  const walk = when("walk") ?? when("pace");
  return walk === undefined ? { trigger: "none", evidence: "no dialog in any mode" } : { trigger: "walk", evidence: `only while a key was pressed, at ${walk} ms` };
}

if (import.meta.url === `file://${process.argv[1]}`) await main(process.argv.slice(2));
