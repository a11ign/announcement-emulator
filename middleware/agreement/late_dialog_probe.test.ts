/** A11-742: the pure parts of the late-dialog probe. The browser part is run by hand and its counts are committed (results/late-dialog-a11-742). */
import assert from "node:assert/strict";
import { test } from "node:test";

// @ts-expect-error the probe is a plain module with no types
import { readFrame, scopeOf, siteOf, summarise, triggerOf } from "./late_dialog_probe.mjs";
import type { SampleAt } from "./late_dialog_probe.types.ts";

const dialog = (over = {}) => ({ role: "dialog", modal: true, ariaModal: "true", focusInside: true, focusables: 9, ...over });
const sample = (at: SampleAt, dialogs: object[] = [], over = {}) => ({ ...at, dialogs, focusInFrame: false, ...over });
const at = (tMs: number, step: number, scope: string) => ({ tMs, step, scope });

test("a site is the registrable part of a host", () => {
  assert.equal(siteOf("www.allbirds.com"), "allbirds.com");
  assert.equal(siteOf("creatives.attn.tv"), "attn.tv");
  assert.equal(siteOf("news.bbc.co.uk"), "bbc.co.uk");
  assert.equal(siteOf("localhost"), "localhost");
});

test("a frame on another site is cross-site, and one on the page's own is not", () => {
  assert.equal(scopeOf("https://creatives.attn.tv/x", "https://www.allbirds.com/"), "cross-site-frame");
  assert.equal(scopeOf("https://shop.allbirds.com/x", "https://www.allbirds.com/"), "same-site-frame");
  assert.equal(scopeOf("http://localhost:4173/f", "http://127.0.0.1:4173/"), "cross-site-frame");
});

test("the first sample that holds a dialog is kept for each scope, with its role, aria-modal and focus", () => {
  const out = summarise([sample(at(1000, 0, "top")), sample(at(5800, 4, "cross-site-frame"), [dialog()], { host: "creatives.attn.tv" }), sample(at(5900, 5, "cross-site-frame"), [dialog()]), sample(at(5900, 5, "top"), [], { focusInFrame: true })]);
  assert.deepEqual(out.first, { "cross-site-frame": { tMs: 5800, step: 4, role: "dialog", modal: true, ariaModal: "true", focusInside: true, focusables: 9, host: "creatives.attn.tv", dialogs: 1 } });
  assert.deepEqual(out.focusMoved, { tMs: 5900, step: 5 });
});

test("a page with no dialog says none, and a modal is preferred to a non-modal one beside it", () => {
  assert.deepEqual(summarise([sample(at(1, 1, "top"))]).first, {});
  assert.equal(summarise([sample(at(1, 1, "top"), [dialog({ modal: false, role: "alertdialog" }), dialog()])]).first.top.role, "dialog");
});

test("samples where the focus was inside a modal are counted", () => {
  assert.equal(summarise([sample(at(1, 1, "top"), [dialog()]), sample(at(2, 2, "top"), [dialog({ focusInside: false })]), sample(at(3, 3, "top"), [dialog()])]).samplesWithFocusInsideAModal, 2);
});

test("a dialog seen with no key and no scroll is the time's, one only after a scroll is the scroll's, one only in a walk is the walk's", () => {
  const seen = (tMs: number) => ({ first: { top: { tMs } } });
  assert.equal(triggerOf({ idle: seen(5800), scroll: seen(900), walk: seen(5800) }).trigger, "time");
  assert.equal(triggerOf({ idle: { first: {} }, scroll: seen(900) }).trigger, "scroll");
  assert.equal(triggerOf({ idle: { first: {} }, scroll: { first: {} }, walk: seen(4000) }).trigger, "walk");
  assert.equal(triggerOf({ idle: { first: {} } }).trigger, "none");
});

test("a frame that cannot be read is told as unread, and is not a sample with no dialog", async () => {
  const at = { tMs: 5, step: 2, scope: "cross-site-frame", host: "creatives.attn.tv" };
  assert.deepEqual(await readFrame({ evaluate: async () => { throw new Error("Frame was detached"); } }, at), { unread: "cross-site-frame" });
  assert.deepEqual(await readFrame({ evaluate: async () => ({ dialogs: [], focusInFrame: false }) }, at), { sample: { ...at, dialogs: [], focusInFrame: false } });
});
