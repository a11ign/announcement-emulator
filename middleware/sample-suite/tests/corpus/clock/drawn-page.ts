import type { Browser, BrowserContext, CDPSession, Page } from "@playwright/test";

import type { Look } from "./drawn-page.types.ts";

const READS_IN_A_ROW = 10_000;

/** A page of `context` whose frames are drawn when they are asked for: only a target made for it can be, and Playwright makes none. */
export async function drawnPage(context: BrowserContext): Promise<Page> {
  const browser = await (context.browser() as Browser).newBrowserCDPSession();
  const browserContextId = await idOf(context, browser);
  const made = context.waitForEvent("page");
  await browser.send("Target.createTarget", { url: "about:blank", browserContextId, enableBeginFrameControl: true });
  const page = await made;
  await browser.detach();
  await page.addInitScript({ content: `(${String(patchTheClock)})((${String(countedLooks)})(${READS_IN_A_ROW}));` });
  return page;
}

/** The browser's own name for `context`. Playwright does not tell it: with others open in `browser`, a page of it is asked. */
async function idOf(context: BrowserContext, browser: CDPSession): Promise<string> {
  const { browserContextIds } = await browser.send("Target.getBrowserContexts");
  const [only, other] = browserContextIds;
  if (only !== undefined && other === undefined) return only;
  const page = await context.newPage();
  const session = await context.newCDPSession(page);
  const { targetInfo } = await session.send("Target.getTargetInfo");
  await page.close();
  return targetInfo.browserContextId as string;
}

/**
 * In the page: has its time go on, by what `look` says was added to it. The browser moves the time between two tasks and never within one, so a script that looks at the clock until some time has passed would not end.
 * What was added is taken off as the browser's own time goes on, so that it never goes back. Both parts of a `Date.now` are whole, and what is taken off is not.
 */
export function patchTheClock(look: Look): void {
  const page = performance.now.bind(performance);
  const date = Date.now.bind(Date);
  let told = 0;
  performance.now = () => page() + look();
  Date.now = () => (told = Math.max(told, date() + Math.floor(look())));
  Reflect.set(globalThis, "Date", new Proxy(Date, { construct: (target, given, asked) => Reflect.construct(target, given.length > 0 ? given : [Date.now()], asked) as object }));
}

/** In the page: a millisecond for each further look at the clock, where a script has looked `readsInARow` times and found it standing. Counted in looks, it is the same in every reading. */
function countedLooks(readsInARow: number): Look {
  const real = performance.now.bind(performance);
  const seen = { at: 0, times: 0, ahead: 0 };
  return () => {
    const at = real();
    if (at !== seen.at) Object.assign(seen, { at, times: 0, ahead: Math.max(0, seen.ahead - (at - seen.at)) });
    seen.times += 1;
    if (seen.times > readsInARow) seen.ahead += 1;
    return seen.ahead;
  };
}
