import type { Viewport } from "@a11ign/foresay/integration";
import type { PlaywrightTestConfig } from "@playwright/test";

export type WithEnvironmentBody<T> = () => T;

export interface Options {
  /** Run the structural sweep at each new state (default true). */
  sweeps?: boolean;
  /** Check every incremental read of a page's accessibility tree against one made from scratch, and say where they differ (the tests turn it on). */
  verify?: boolean;
  /**
   * Move the test's focus to where NVDA's Tab would go (default false). NVDA does not send the browser a Tab it takes over (from the top of a page, after `Control+Home`, or past a focus trap): it focuses the element itself.
   * With this on, such a Tab is held in the page until that element has the focus, so the page's focus handlers run and the test goes on from there. Off, the test's browser is left alone and the report only notes the difference.
   */
  followNvdaFocus?: boolean;
  /**
   * Let Foresay scroll the page to read its lists as NVDA does (default false), where a test calls `readListsAsNvda(page)`. NVDA scrolls each thing its quick-navigation keys land on into view, so a page that adds,
   * enables or disables a control as it scrolls is heard that way. With this on, that call scrolls the page's window and its own scrollers, the page's scroll handlers run, and the scroll is put back before it returns.
   */
  scrollAsNvda?: boolean;
  /**
   * The window a chromium project's pages are laid out in, which changes what NVDA says (what is `off screen`, what a responsive layout shows). The default is the fleet's, 1920 x 1009, the window the agreement is measured at.
   * It is given only to a project that has no `viewport` of its own, a `devices[...]` descriptor's included: a team's own choice is never overridden. `null` leaves Playwright's default (1280 x 720) alone.
   */
  viewport?: Viewport | null;
}

export type Use = NonNullable<PlaywrightTestConfig["use"]>;

export type Launch = NonNullable<Use["launchOptions"]>;

export type UsingProject = { use?: Use; };

export type BrowserChoice = { browserName?: string; defaultBrowserType?: string; };
