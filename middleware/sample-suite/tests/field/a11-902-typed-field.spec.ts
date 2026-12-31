import { execFile } from "node:child_process";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

import { expect, type Page, test } from "@playwright/test";

import { reachField, typeInto, walkField } from "../corpus/field.ts";
import { openPage, REST_MS } from "../corpus/open.ts";
import { sentElements } from "../corpus/settle.ts";
import type { Line, WithName } from "./a11-902-typed-field.types.ts";

/**
 * A11-902: which field the walk types into, what it expects of it, and that neither a walk with no Tab stop nor a page that moves on ends it early.
 * npx playwright test --config playwright.plain.config.ts --project=field a11-902
 */
const TYPED = "123456";

test.beforeEach(async ({ page }) => {
  await page.route("**/a11-902/*.html*", (route) => route.fulfill({ path: fileURLToPath(new URL(`../../pages${new URL(route.request().url()).pathname}`, import.meta.url)) }));
});

/** The walk's last step, as corpus.spec.ts takes it. Gives how the field was reached. */
async function typeAsTheWalk(page: Page, name: string): Promise<string> {
  await page.goto(`/a11-902/${name}.html`);
  const field = await walkField(page);
  const { reached } = await reachField(field);
  if (reached !== "none") await typeInto(field, TYPED);
  return reached;
}

for (const { name, skipped, typedInto } of [
  { name: "inert-first", skipped: "an inert field, in the page or in an inert host's shadow tree", typedInto: "#email" },
  { name: "aria-hidden-first", skipped: "a field hidden from the accessibility tree", typedInto: "#name" },
]) {
  test(`${skipped} is passed over, and the field after it is typed into`, async ({ page }) => {
    expect(await typeAsTheWalk(page, name)).toBe("focused");
    await expect(page.locator(typedInto)).toHaveValue(TYPED);
  });
}

test("a page whose only field is inert has none to type into", async ({ page }) => {
  expect(await typeAsTheWalk(page, "inert-only")).toBe("none");
});

test("a read-only field is the walk's field, and keeps the value it had", async ({ page }) => {
  expect(await typeAsTheWalk(page, "read-only")).toBe("focused");
  await expect(page.locator("#code")).toBeFocused();
  await expect(page.locator("#after")).toHaveValue("");
});

test("characters the page puts between the typed ones are allowed", async ({ page }) => {
  await typeAsTheWalk(page, "comma");
  await expect(page.locator("#amount")).toHaveValue("123,456");
});

test("a field that takes nothing still fails", async ({ page }) => {
  await expect(typeAsTheWalk(page, "refuses")).rejects.toThrow(/toHaveValue/);
});

test("a page that goes elsewhere just after its load is waited for, and counted as the page it went to", async ({ page }) => {
  const { page: opened } = await openPage(page, "/a11-902/goes-elsewhere.html");

  expect(new URL(opened.url()).pathname).toBe("/a11-902/arrived.html");
  // the elements the second page was sent with: html, head, meta, title, body, input and two p
  expect(sentElements.get(opened)).toBe(8);
});

test("a page that goes to one the server is slow to answer is waited for", async ({ page }) => {
  await page.route("**/a11-902/arrived.html", async (route) => {
    await new Promise((done) => setTimeout(done, 3 * REST_MS));
    await route.fulfill({ path: fileURLToPath(new URL("../../pages/a11-902/arrived.html", import.meta.url)) });
  });

  const { page: opened } = await openPage(page, "/a11-902/goes-elsewhere.html");

  expect(new URL(opened.url()).pathname).toBe("/a11-902/arrived.html");
});

for (const [answer, response] of [
  ["no content", { status: 204 }],
  ["a download", { headers: { "content-disposition": "attachment; filename=a.txt" }, contentType: "text/plain", body: "a" }],
] as const) {
  test(`a navigation answered with ${answer} leaves the count of the page that stayed`, async ({ page }) => {
    await page.route("**/a11-902/arrived.html", (route) => route.fulfill(response));

    const { page: opened } = await openPage(page, "/a11-902/goes-elsewhere.html");

    // html, head, meta, title, body, p and script
    expect(sentElements.get(opened)).toBe(7);
  });
}

test("a field that the page hides once it has the focus stays the walk's field", async ({ page }) => {
  expect(await typeAsTheWalk(page, "hides-on-focus")).toBe("focused");
  await expect(page.locator("#search")).toHaveValue(TYPED);
  await expect(page.locator("#other")).toHaveValue("");
});

test("a page that never rests is returned at the bound, and the run says so", async ({ page }) => {
  const said: string[] = [];
  const { warn } = console;
  console.warn = (line: string) => { said.push(line); };
  const started = Date.now();
  try {
    await openPage(page, "/a11-902/never-rests.html", { restCapMs: 2000 });
  } finally {
    console.warn = warn;
  }

  expect(Date.now() - started).toBeGreaterThanOrEqual(2000);
  expect(Date.now() - started).toBeLessThan(6000);
  expect(said).toEqual([expect.stringContaining("did not come to rest in 2000 ms")]);
});

// The body of the walk itself, run as the corpus project runs it: its 160 Tabs take 48 seconds.
test("a walk in which no Tab moves the focus goes on to type, and says so", async () => {
  test.setTimeout(240_000);
  const folder = await mkdtemp(join(tmpdir(), "a11-902-"));
  try {
    const pages = join(folder, "pages.json");
    const address = "/a11-902/nothing-to-tab.html";
    await writeFile(pages, JSON.stringify([{ address }]));
    const suite = fileURLToPath(new URL("../..", import.meta.url));
    // a run of its own, with a server on a port of its own
    const environment = { ...process.env, CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
    const cli = fileURLToPath(import.meta.resolve("@playwright/test/cli"));

    const { stdout } = await promisify(execFile)(process.execPath, [cli, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--reporter=json", `--output=${join(folder, "results")}`], { cwd: suite, env: environment, maxBuffer: 1 << 26 }).catch((error) => { throw new Error(`${error.stdout.slice(-4000)}\n${error.stderr}`); });

    const [result] = JSON.parse(stdout).suites[0].specs[0].tests[0].results;
    const attached = (name: string) => JSON.parse(Buffer.from(result.attachments.find((a: WithName) => a.name === name).body, "base64").toString());
    expect(result.status).toBe("passed");
    expect(attached("test-walk.json")).toMatchObject({ noStop: true });
    expect(attached("test-field.json")).toMatchObject({ reached: "focused" });
    expect(result.stderr.map((line: Line) => line.text).join("")).toContain(`keyboard walk of ${address}: no Tab moved the focus`);
  } finally {
    await rm(folder, { recursive: true, force: true });
  }
});
