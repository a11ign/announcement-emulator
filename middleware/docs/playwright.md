# Foresay in Playwright tests

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

**Everything Foresay reports is a prediction. It is advisory and never evidence** of what NVDA says.

`@a11ign/foresay-playwright` is Foresay's add-on for Playwright. It adds to each test's report the speech predicted while the test ran. `@a11ign/foresay` itself asks for no Playwright: install both. The [README](../README.md#quick-start-your-playwright-tests) has the quick start, and the requirements.

*Not on npm yet: the first preview is not published, so the first line below does not work as written. First see [Try a build before the first release](https://github.com/a11ign/foresay/blob/main/middleware/docs/maintainers.md#try-a-build-before-the-first-release).*

```sh
npm i -D @playwright/test @a11ign/foresay@preview @a11ign/foresay-playwright@preview
npx playwright install chromium          # on Linux add --with-deps
npx foresay install                      # the prediction runtime
npx foresay-playwright doctor            # what your tests will run in
```

```ts
// playwright.config.ts
import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "@a11ign/foresay-playwright";

export default withAnnouncements(defineConfig({ testDir: "./tests" }));
```

- `npx foresay-playwright test` (or `npx foresay test`) runs your tests the same way without changing a file.
- One runtime is started for each Playwright worker, and none for a test.
- Options, what the reports hold, environment variables and CI are in the [usage guide](usage.md).
- A project that imports `withAnnouncements` from `@a11ign/foresay`: see [Moving to the add-on](migration.md).

## Window size

What NVDA says depends on the window the page is laid out in: what it calls `off screen`, and what a responsive layout shows or hides. So Foresay takes the window size, the viewport, as an input.

The default is **1920 x 1009**, the viewport of the maximised 1920x1080 window the agreement figures [in the README](../README.md#how-far-to-trust-it) are measured against. A Chromium project that sets no `viewport` of its own is given it, in place of Playwright's 1280 x 720.

```ts
export default defineConfig(withAnnouncements(config, { viewport: { width: 1280, height: 720 } }));
```

```sh
npx foresay test --viewport 1280x720
```

- `viewport: null`, or `--viewport none`, leaves Playwright's own default alone.
- A viewport you wrote down is never changed: a project's own `use.viewport`, the one in your top-level `use`, and the one of a `devices[...]` descriptor all win over the default and over the option. To read such a project at another size, change that project.
- Firefox and WebKit projects, and projects Foresay is not attached to, are left as they were.
- A test that reads a page at another size gets a prediction that is less like what NVDA said, because NVDA read the pages in the default window.
- The agreement figures were measured with NVDA reading in a maximised 1920 x 1080 window, and each page was predicted at the viewport recorded with its NVDA reading.

## Lists read as NVDA scrolls the page

NVDA scrolls the page as its quick-navigation keys go through it: it says an element, scrolls it into view, and looks for the next one in the page as that left it. A page that loads, adds, removes or disables things as it is scrolled is heard that way. Foresay's lists are otherwise made from the page where it stands, and it scrolls nothing.

```ts
// playwright.config.ts
export default defineConfig(withAnnouncements(config, { scrollAsNvda: true }));

// in a test, where the page is ready to be read
import { readListsAsNvda } from "@a11ign/foresay-playwright";
await readListsAsNvda(page);
```

What the call does to your page:

* It scrolls the window and the page's own scrolling boxes to each heading, link, field, graphic, landmark, list and frame that is not in view.
* Your page's scroll handlers run, so the page may load, add, remove or disable things.
* The page is put back where it stood when the call ends. Only the scroll is put back: what the page changed by itself stays. NVDA puts nothing back: with `readListsAsNvda(page, { leaveScrolled: true })` a carousel or a frame stays where the reading left it, for a test that goes on by keyboard from there. The window itself is still put back.
* The test does nothing else while the call is awaited. It first scrolls the page to each line of the page, as NVDA's reading of it does, and then each element it moves to costs a scroll and a read of the page, so a long page takes minutes: raise the test's timeout for it (`test.setTimeout`). On saved copies of two heavy pages, one call took about 7 minutes (some 1,270 elements to move to, 260 of them needing a scroll) and about 13 minutes (some 1,420 and 260, on a much larger tree), with three copies reading at once on a 16-core host.

The lists it reads are one more entry of `sweeps[]`, with the trigger `asked`; the other entries are as they are without the option. With the option off the call returns at once and touches nothing. It works on a Chromium page with `sweeps` on. Where the walk cannot be finished (the page navigates or closes, one walk takes over 15 minutes, or the call hears nothing from Foresay for 4 minutes: `the test stopped waiting for the runtime`), an entry of `sweepsNotMade[]` says why and your test goes on. A call that waits while Foresay is busy with another page's lists is not given up. The agreement figure in the report's header is for lists read without the option.
