// What a round-2 page is made of, read from its DOM only (A11-584, results/agreement-round-2/rule.md). It records what the spread of pages is chosen by, and nothing an accessibility tree or a screen reader says:
//   node dom_features.mjs <address> <chrome executable>        prints {"address", "features", "consent"} as JSON
// features: `tables` (a table with a header cell), `forms` (three or more visible form fields), `long lists` (a list of 50 or more items), `dialogs` (a dialog in the DOM) and `live regions`, each 2.5 s after `load`.
// `consent`: a visible block that names cookies or consent and holds a button. It is recorded as a cross-check of the banner state the readings record, and no page is selected on it.
import { chromium } from "@playwright/test";

const [address, executablePath] = process.argv.slice(2);
const browser = await chromium.launch({ executablePath, headless: true, args: ["--no-sandbox"] });
try {
  const page = await (await browser.newContext({ viewport: { width: 1008, height: 729 } })).newPage();
  await page.goto(address, { waitUntil: "load", timeout: 60_000 });
  await page.waitForTimeout(2500);
  const read = await page.evaluate(() => {
    const visible = (element) => { const r = element.getBoundingClientRect(); const s = getComputedStyle(element); return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none"; };
    const all = (selector) => [...document.querySelectorAll(selector)];
    const fields = all('input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]):not([type="image"]), select, textarea').filter((element) => !element.disabled && visible(element));
    const items = (list) => [...list.children].filter((child) => child.matches('li, [role="listitem"]')).length;
    const has = {
      tables: all("table").some((table) => table.querySelector('th, [role="columnheader"], [role="rowheader"]')),
      forms: fields.length >= 3,
      "long lists": all('ul, ol, [role="list"]').some((list) => items(list) >= 50),
      dialogs: all('dialog, [role="dialog"], [role="alertdialog"]').length > 0,
      "live regions": all('[aria-live], [role="status"], [role="alert"], [role="log"]').length > 0,
    };
    // The nearest blocks around a button, short enough to be a notice and not the page: a footer's "Cookies" link does not make the page a consent banner.
    const names = /cookie|consent/i;
    const notice = (button) => {
      for (let element = button, depth = 0; element && element !== document.body && depth < 6; element = element.parentElement, depth += 1) if (names.test(element.textContent ?? "") && (element.textContent ?? "").length <= 1500 && visible(element)) return true;
      return false;
    };
    const consent = all('button, [role="button"], input[type="button"], input[type="submit"]').filter(visible).some(notice);
    return { features: Object.keys(has).filter((name) => has[name]), consent };
  });
  console.log(JSON.stringify({ address, ...read }));
} finally { await browser.close(); }
