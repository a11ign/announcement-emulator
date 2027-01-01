/**
 * The browser half's cases (A11-1202): a made page each, the tests run on it, and how many workers run them. A case has two tests or more, so that a worker's first test (cold) is told from its later ones (warm).
 * `quick` cases are run by `compare.py --long`, and all of them by `--full`. The short form, the default, runs the browser half only on request: one case, or those named with `--case`.
 * `large-then-small` takes the steps of sample-suite/tests/heavy/after-a-large-page.spec.ts: one test on a large page, then short tests on small ones while its tree is still being read.
 */
import { CASES, documentOf, mixedPage } from "../made-pages.mjs";

/** How long the runtime is given after an action, in ms: on a page of thousands of nodes a read takes seconds. */
const SHORT = 300, LONG = 2000;
const made = Object.fromEntries(CASES.map((each) => [each.name, each]));

/** One `action` of a test on `page`, and `ms` for the runtime to read and speak. */
const after = (page, ms) => async (action) => { await action(); await page.waitForTimeout(ms); };

/** The case of the committed inputs named `name`: the same page and the same steps. */
function ofInputs(name) {
  const { page, steps } = made[name];
  return { quick: true, page: () => page, workers: 1, tests: 2, run: async (tab) => { await tab.goto(`/${name}`); await steps(tab, after(tab, SHORT)); } };
}

/** The case `name`: a mixed page of `rows` rows, walked and changed, about eight nodes a row, each test of it given `timeoutMs`. Its presses make enough predictions for a p95, which is given from twenty. */
function large(name, rows, timeoutMs) {
  return {
    page: () => mixedPage(rows), workers: 1, tests: 2, timeoutMs,
    run: async (tab) => {
      const step = after(tab, LONG);
      await step(() => tab.goto(`/${name}`));
      for (let n = 0; n < 24; n += 1) await step(() => tab.keyboard.press("Tab"));
      await step(() => tab.locator("#more").check());
      await step(() => tab.locator("#add").click());
    },
  };
}

/** One test on the large page of `large-then-small`, on `tab`. */
async function onTheLargePage(tab) {
  await tab.goto("/large-then-small");
  for (let n = 0; n < 30; n += 1) await tab.keyboard.press("Tab");
}

/** A short note typed on a small page, on `tab`, which is then held while a large tree may still be read. */
async function onASmallPage(tab) {
  await tab.goto("/large-then-small/small");
  for (let n = 0; n < 3; n += 1) await tab.keyboard.press("Tab");
  await tab.locator("input").first().pressSequentially("note");
  await tab.waitForTimeout(LONG);
}

/** Eight tests on the page of a thousand nodes, by `workers` workers. */
function shared(workers) {
  const { page, steps } = made["mixed-1000"];
  return { page: () => page, workers, tests: 8, run: async (tab) => { await tab.goto(`/workers-${workers}`); await steps(tab, after(tab, SHORT)); } };
}

const buttons = () => documentOf("Made buttons", Array.from({ length: 500 }, (_, n) => `<button type="button">Button ${n + 1}</button>`).join(" "));
const typing = () => documentOf("Made text", `<main><h1>Made text</h1><label for="text">Text</label> <textarea id="text"></textarea></main>`);
const updating = () => documentOf("Made updates", `<main><h1>Made updates</h1><button type="button" id="go">Start</button><div role="status" id="status"></div></main><script>
go.addEventListener("click", () => { let said = 0; const tell = () => { said += 1; document.getElementById("status").textContent = "Update " + said; if (said < 200) setTimeout(tell, 25); }; tell(); });
</script>`);

export const BROWSER_CASES = {
  "form-100": ofInputs("form-100"),
  "mixed-1000": ofInputs("mixed-1000"),
  "nodes-10000": large("nodes-10000", 1250, 180_000),
  "nodes-100000": large("nodes-100000", 12_500, 420_000),
  "focus-500": {
    page: buttons, workers: 1, tests: 2, timeoutMs: 300_000,
    run: async (tab) => { await tab.goto("/focus-500"); for (let n = 0; n < 500; n += 1) { await tab.keyboard.press("Tab"); await tab.waitForTimeout(40); } await tab.waitForTimeout(LONG); },
  },
  "keys-1000": {
    page: typing, workers: 1, tests: 2, timeoutMs: 300_000,
    run: async (tab) => { await tab.goto("/keys-1000"); await tab.locator("#text").focus(); await tab.keyboard.type("made words ".repeat(91).slice(0, 1000), { delay: 10 }); await tab.waitForTimeout(LONG); },
  },
  "live-updates": {
    page: updating, workers: 1, tests: 2,
    run: async (tab) => { await tab.goto("/live-updates"); await tab.locator("#go").click(); await tab.waitForTimeout(8000); },
  },
  "large-then-small": {
    page: () => mixedPage(6000), small: () => made["form-100"].page, workers: 1, tests: 4, timeoutMs: 300_000,
    run: (tab, nth) => (nth === 0 ? onTheLargePage(tab) : onASmallPage(tab)),
  },
  "workers-1": shared(1),
  "workers-2": shared(2),
  "workers-4": shared(4),
};
