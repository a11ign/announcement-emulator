// A11-627: the browser's proof for `unexplained_split.py`. On each saved page of the job, what is shown when the page loads, then what is shown after pressing each control the fleet's probes pressed: the names that
// only the pressing shows are written as the proof, {port: [name, ...]}.
//
//     FROZEN_BIND=<address> node unexplained_split.mjs <a dev-loop project's package.json> <serve.json> <job.json> <proof.json>
/* global document -- in what is handed to the page */
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";

const [project, serveFile, jobFile, proofFile] = process.argv.slice(2);
const { chromium } = createRequire(project)("@playwright/test");
const paths = Object.fromEntries(JSON.parse(readFileSync(serveFile, "utf8")).pages.map((page) => [page.port, page.path]));

const shownNames = (page) => page.evaluate(() => [...document.querySelectorAll("a,button,input,select,textarea,summary,[tabindex],[role=button],[role=link],[role=checkbox],[role=menuitem],[role=option]")]
  .filter((element) => element.checkVisibility({ visibilityProperty: true }) && element.getClientRects().length)
  .map((element) => element.getAttribute("aria-label") || [...(element.labels || [])].map((label) => label.textContent).join(" ") || element.innerText || element.value || element.title || element.placeholder || ""));

const key = (text) => (text || "").toLowerCase().replace(/[^a-z0-9]/g, "");
// A name the fleet cut short, or said with more after it, is the start of the page's or a part of it.
const among = (shown, name) => shown.some((text) => { const each = key(text); return each && (each.startsWith(name.slice(0, 16)) || each.includes(name)); });

async function press(page, name) {
  for (const role of ["button", "link"]) {
    const control = page.getByRole(role, { name, exact: false }).filter({ visible: true }).first();
    if (await control.count()) return control.click({ timeout: 3000, noWaitAfter: true }).then(() => true, () => false);
  }
  return page.evaluate((wanted) => {      // a control the browser gives another role, or names by more than the fleet said
    const plain = (text) => (text || "").toLowerCase().replace(/[^a-z0-9]/g, "");
    const control = [...document.querySelectorAll("button,summary,[aria-expanded],[role=button]")].find((element) => element.checkVisibility() && plain(element.getAttribute("aria-label") || element.textContent).startsWith(plain(wanted)));
    control?.click();
    return Boolean(control);
  }, name).catch(() => false);
}

/** Which of `names` are shown on the page only once one of `controls` has been pressed, and how many of those could be. */
async function shownOnPressing(page, controls, names) {
  const atLoad = await shownNames(page);
  const found = new Set();
  let pressed = 0;
  for (const control of controls) {
    if (!(await press(page, control))) continue;
    pressed++;
    await page.waitForTimeout(700);
    const now = await shownNames(page).catch(() => []);
    for (const name of names.filter((each) => !among(atLoad, each) && among(now, each))) found.add(name);
  }
  return { found: [...found], pressed };
}

const browser = await chromium.launch();
const proof = {};
for (const [port, { press: controls, names }] of Object.entries(JSON.parse(readFileSync(jobFile, "utf8")))) {
  const page = await browser.newPage({ viewport: { width: 1008, height: 729 } });      // the fleet's window
  await page.goto(`http://${process.env.FROZEN_BIND}:${port}${paths[port]}`, { waitUntil: "load", timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2500);
  const { found, pressed } = await shownOnPressing(page, controls, names);
  proof[port] = found;
  console.log(`port ${port}: ${names.length} names, ${found.length} shown only after pressing (pressed ${pressed} of ${controls.length})`);
  await page.close();
}
await browser.close();
writeFileSync(proofFile, JSON.stringify(proof, null, 1));
