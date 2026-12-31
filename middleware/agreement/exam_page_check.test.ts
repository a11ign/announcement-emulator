/** A11-798: the pure parts of the exam's page check. The browser part is run by hand against the candidates and its verdicts are committed. */
import assert from "node:assert/strict";
import { test } from "node:test";

// @ts-expect-error the check is a plain module with no types
import { challengeFrames, consentWall, isChallengeTitle, reasonsFor } from "./exam_page_check.mjs";

const full = { width: 1920, height: 1009 };

test("a layer over half the window that locks scrolling is a wall", () => {
  assert.equal(consentWall({ layer: full, locksScroll: true, stopsOutside: 80 }), true);
});

test("a layer over half the window that leaves fewer than ten tab stops outside it is a wall, with scrolling free", () => {
  assert.equal(consentWall({ layer: full, locksScroll: false, stopsOutside: 9 }), true);
  assert.equal(consentWall({ layer: full, locksScroll: false, stopsOutside: 10 }), false);
});

test("a banner that leaves the page usable is not a wall, however it is named", () => {
  assert.equal(consentWall({ layer: { width: 1920, height: 150 }, locksScroll: true, stopsOutside: 2 }), false);
  assert.equal(consentWall({ layer: { width: 1920, height: 400 }, locksScroll: false, stopsOutside: 60 }), false);
});

test("a layer exactly half the window counts, and no layer is no wall", () => {
  assert.equal(consentWall({ layer: { width: 1920, height: 504.5 }, locksScroll: true, stopsOutside: 0 }), true);
  assert.equal(consentWall({ layer: null, locksScroll: true, stopsOutside: 0 }), false);
});

test("a challenge title is a bot check and an ordinary title is not", () => {
  for (const title of ["Just a moment...", "Attention Required! | Cloudflare", "Access Denied", "Pardon Our Interruption", "Verifying you are human"]) assert.equal(isChallengeTitle(title), true, title);
  for (const title of ["Access to justice | Courts", "City of Austin", "", null]) assert.equal(isChallengeTitle(title), false, String(title));
});

test("a challenge frame is a bot check and an analytics frame is not", () => {
  assert.deepEqual(challengeFrames(["https://challenges.cloudflare.com/cdn-cgi/challenge-platform/h/b/turnstile", "https://www.googletagmanager.com/ns.html"]), ["https://challenges.cloudflare.com/cdn-cgi/challenge-platform/h/b/turnstile"]);
});

test("a page that passes has no reasons, and each rule gives its own", () => {
  assert.deepEqual(reasonsFor({ status: 200, title: "Home", frames: [], consent: { layer: null, locksScroll: false, stopsOutside: 40 } }), []);
  assert.match(reasonsFor({ status: 403, title: "Home" })[0], /answers 403/);
  assert.match(reasonsFor({ status: 200, title: "Just a moment..." })[0], /bot check: the title/);
  assert.match(reasonsFor({ status: 200, title: "Home", frames: ["https://hcaptcha.com/captcha/v1/x"] })[0], /challenge frame/);
  assert.deepEqual(reasonsFor({ status: 200, title: "Home", frames: ["https://challenges.cloudflare.com/turnstile/x"], consent: { layer: null, locksScroll: false, stopsOutside: 52 } }), []);
  assert.match(reasonsFor({ status: 200, title: "Home", frames: ["https://challenges.cloudflare.com/turnstile/x"], consent: { layer: null, locksScroll: false, stopsOutside: 3 } })[0], /challenge frame/);
  assert.match(reasonsFor({ status: 200, title: "Home", consent: { layer: full, locksScroll: true, stopsOutside: 50 } })[0], /consent wall/);
});
