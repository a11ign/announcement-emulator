import { expect, type Page, test } from "@playwright/test";

import { openPage } from "../corpus/open.ts";
import { censusShape, scrollThrough, waitForSettle } from "../corpus/settle.ts";
import type { AXNode } from "../corpus/settle.types.ts";

// The scroll pass before the walk (A11-761): a page that draws its lower part on scroll is drawn when the pass is done, and the page is back at the top.
test("the scroll pass draws a page that renders on scroll, and puts it back at the top", async ({ page }) => {
  await page.goto("/lazy-on-scroll.html");
  await expect(page.locator("#third")).toHaveCount(0);
  const steps = await scrollThrough(page);
  await expect(page.locator("#third")).toHaveCount(1);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  expect(steps).toBeGreaterThan(1);
  expect(steps).toBeLessThan(40);
});

/** The wait for a page that is drawn again after it emptied what it was sent with (A11-875). */
const elements = () => document.getElementsByTagName("*").length;

test("the scroll pass waits for a page that emptied itself to be drawn again", async ({ page }) => {
  await openPage(page, "/redrawn-late.html");
  await expect(page.locator("#last")).toHaveCount(0);
  await scrollThrough(page);
  await expect(page.locator("#last")).toHaveCount(1, { timeout: 1 });
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});

test("a page that stays short is waited for up to the cap and no longer", async ({ page }) => {
  await openPage(page, "/redrawn-late.html?never");
  const began = Date.now();
  await scrollThrough(page, { redrawCapMs: 2000 });
  expect(Date.now() - began).toBeGreaterThanOrEqual(2000);
  expect(Date.now() - began).toBeLessThan(10_000);
});

test("a page that holds what it was sent with is not waited for, though a noscript of it was sent with elements", async ({ page }) => {
  await page.route("**/whole.html", (route) => route.fulfill({ contentType: "text/html", body: `<!doctype html><title>Whole</title><body><h1>Whole</h1><noscript>${"<p>no script</p>".repeat(20)}</noscript></body>` }));
  await openPage(page, "/whole.html");
  expect(await page.evaluate(elements)).toBeLessThan(10);
  const began = Date.now();
  await scrollThrough(page);
  expect(Date.now() - began).toBeLessThan(10_000);
});

/** The wait before the page is calmed, the worker's (A11-1129). */
const addingHeadings = (every: number, times: number) => `<!doctype html><title>Adding</title><body><script>let n = 0; const add = setInterval(() => { document.body.insertAdjacentHTML("beforeend", "<h2>more</h2>"); if (++n === ${times}) clearInterval(add); }, ${every});</script>`;
const serve = async (page: Page, html: string) => {
  await page.route("**/settling.html", (route) => route.fulfill({ contentType: "text/html", body: html }));
  await page.goto("/settling.html");
};

test("a page that is still adding headings is waited for until it stops", async ({ page }) => {
  await serve(page, addingHeadings(100, 15));
  expect(await waitForSettle(page)).toBe(true);
  await expect(page.locator("h2")).toHaveCount(15, { timeout: 1 });
});

test("a page that never settles is waited for up to the cap and no longer", async ({ page }) => {
  await serve(page, addingHeadings(100, -1));
  const began = Date.now();
  expect(await waitForSettle(page, { capMs: 2000 })).toBe(false);
  expect(Date.now() - began).toBeLessThan(5000);
});

test("the census counts no ignored node, no generated one and no region without a name", () => {
  const node = (role: string, more: Partial<AXNode> = {}): AXNode => ({ role: { value: role }, backendDOMNodeId: 1, ...more });
  const nodes = [node("heading"), node("link"), node("link", { ignored: true }), node("image"), node("image", { backendDOMNodeId: undefined }), node("img"), node("navigation"), node("search"), node("region"),
    node("region", { name: { value: "News" } }), node("button")];
  expect(censusShape(nodes)).toBe("1/1/2/3");
});

test("a read of the tree that fails is not a reading, so two of them are not two alike", async ({ page }) => {
  await serve(page, "<!doctype html><title>Failing</title><h1>Here</h1>");
  let reads = 0;
  const send = async () => {
    if (++reads < 3) throw new Error("no reply");
    return { nodes: [] };
  };
  page.context().newCDPSession = (async () => ({ send, detach: async () => {} })) as unknown as ReturnType<Page["context"]>["newCDPSession"];
  expect(await waitForSettle(page)).toBe(true);
  expect(reads).toBe(4);
});
