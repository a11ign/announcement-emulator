import { existsSync, readFileSync } from "node:fs";

import { expect, test } from "@playwright/test";

import type { Told } from "./a11-991-of-kind.types.ts";

/** The runtime's page script says, with each focus, how many elements of the focused element's kind the page shows (runtime/page_script.py `LISTENER`, A11-991). */
const PAGE_SCRIPT = new URL("../../../runtime/page_script.py", import.meta.url);
const listener = () => /\nLISTENER = r"""([\s\S]*?)"""/.exec(readFileSync(PAGE_SCRIPT, "utf8"))![1]!;

const PAGE = `<!doctype html><title>Kinds</title>
  <ul><li><a id="link" href="#a">a link</a></li><li id="item" tabindex="0">two</li><li style="display: none">hidden</li><li aria-hidden="true">not said</li><li role="presentation">no item</li></ul>
  <div role="feed"><article id="card" tabindex="0">one</article><article tabindex="0">two</article></div>
  <x:item id="prefixed" role="option" tabindex="0">a</x:item><my-item.v2 id="dotted" role="option" tabindex="0">b</my-item.v2>
  <script>document.getElementById("card").addEventListener("focus", () => document.querySelector("[role=feed]").append(document.createElement("article")), { once: true });</script>`;

// A copy of the suite (CI's `demo` job) has no runtime source beside it, and there the middleware holds the `__ae` binding this test takes.
test.skip(!existsSync(PAGE_SCRIPT), "reads the page script from the repository");

test("a focus on an element of a set is told with how many of its kind the page shows, after its own focus handlers", async ({ page }) => {
  const told: Told[] = [];
  await page.exposeFunction("__ae", (said: string) => { told.push(JSON.parse(said)); });
  await page.addInitScript(listener());
  await page.route("**/kinds.html", (route) => route.fulfill({ contentType: "text/html", body: PAGE }));
  await page.goto("/kinds.html");
  for (const id of ["link", "item", "card", "prefixed", "dotted"]) await page.locator(`#${id}`).focus();
  await expect.poll(() => told.filter((said) => said.e === "focusin").map((said) => [said.id, said.ofKind])).toEqual([["link", undefined], ["item", 2], ["card", 3], ["prefixed", 1], ["dotted", 1]]);
});
