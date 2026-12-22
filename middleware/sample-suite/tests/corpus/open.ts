import type { Page } from "@playwright/test";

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
      await current.goto(address, { waitUntil: "load" });
      return { page: current, opens };
    } catch (error) {
      if (opens === MAX_OPENS || !CRASHED.test(String(error))) throw error;
    }
    await current.close();
    current = await context.newPage();
    if (viewport) await current.setViewportSize(viewport);
  }
}
