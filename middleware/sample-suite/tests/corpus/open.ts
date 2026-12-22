import type { Page, Response } from "@playwright/test";
import { sentElements } from "./settle.ts";

// Chromium stops itself on a failed check of its own while it loads one saved page (18527), in about one open of five to one of two, with no Foresay attached (A11-868: results/dev-loop/a11-868/page-18527.md).
// So the corpus walk opens a crashed page again. Only the first open, before any key is pressed, and only for that crash: every other failure is the test's.
export const MAX_OPENS = 3;
const CRASHED = /page\.goto: Page crashed/;

/** Opens `address` in `page`, and where the browser crashed, in a new page of the same context, `MAX_OPENS` times at most. Gives the page that holds it and how many opens that took. */
export async function openPage(page: Page, address: string): Promise<{ page: Page; opens: number }> {
  const context = page.context();
  const viewport = page.viewportSize();      // of the test (a page of its own size, corpus.spec.ts): a new page has the project's
  let current = page;
  for (let opens = 1; ; opens++) {
    try {
      const response = await current.goto(address, { waitUntil: "load" });
      await countSent(current, response);
      return { page: current, opens };
    } catch (error) {
      if (opens === MAX_OPENS || !CRASHED.test(String(error))) throw error;
    }
    await current.close();
    current = await context.newPage();
    if (viewport) await current.setViewportSize(viewport);
  }
}

/** Leaves for `scrollThrough` how many elements the page's own HTML was sent with, read by a parser that runs no script. Where that cannot be told (no response, a body that cannot be read, a page that
 * refuses the parser), there is no number and nothing is waited for, and that is said in the run's output: a walk that misses a late redraw is then not silent about why. */
async function countSent(page: Page, response: Response | null | undefined): Promise<void> {
  sentElements.delete(page);
  if (!response) return notCounted(page, "there is no response");
  try {
    const sent = await page.evaluate((html) => {
      const parsed = new DOMParser().parseFromString(html, "text/html");
      // with no script, what a `noscript` holds is elements; in the page it is text
      return parsed.getElementsByTagName("*").length - parsed.querySelectorAll("noscript *").length;
    }, await response.text());
    sentElements.set(page, sent);
  } catch (error) {
    notCounted(page, String(error));
  }
}

function notCounted(page: Page, why: string): void {
  console.warn(`openPage: the elements ${page.url()} was sent with could not be counted, so a redraw of it is not waited for: ${why}`);
}
