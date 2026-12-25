// A11-963: does the data.census.gov frame of the saved page draw its search field? Loads the served page in a plain Chromium; no name but the server's resolves.
//   node search_field.mjs <url of the served page>      exit 0 when the frame's script is 200 and the field is in the frame's accessibility tree
import { createRequire } from "node:module";

const { chromium } = createRequire(new URL("../../../package.json", import.meta.url))("@playwright/test");
const SCRIPT = "/assets/index-f7c57a57.js";
const FIELD = "This is a type in text search bar";
const WAIT_MS = 20_000;
const url = process.argv[2];
const browser = await chromium.launch({ args: [`--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE ${new URL(url).hostname}`] });
let scriptStatus = null;
let fields = 0;
try {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on("dialog", (dialog) => dialog.dismiss().catch(() => {}));
  page.on("response", (response) => { if (new URL(response.url()).pathname === SCRIPT) scriptStatus = response.status(); });
  await page.goto(url, { waitUntil: "load", timeout: 45_000 });
  const field = page.frameLocator('iframe[title="data.census.gov Search"]').getByRole("textbox", { name: FIELD });
  await field.first().waitFor({ state: "attached", timeout: WAIT_MS }).catch(() => {});
  fields = await field.count();
} finally {
  await browser.close();
}
console.log(JSON.stringify({ scriptStatus, fields }));
process.exitCode = scriptStatus === 200 && fields > 0 ? 0 : 1;
