import { readFileSync } from "node:fs";
import { test, expect } from "@playwright/test";

// The runtime's page script says, with each focus, how many elements of the focused element's kind the page shows (runtime/cdp.py `LISTENER`, A11-991).
const LISTENER = /\nLISTENER = r"""([\s\S]*?)"""/.exec(readFileSync(new URL("../../../runtime/cdp.py", import.meta.url), "utf8"))![1]!;

const PAGE = `<!doctype html><title>Kinds</title>
  <ul><li><a id="link" href="#a">a link</a></li><li id="item" tabindex="0">two</li><li style="display: none">hidden</li><li aria-hidden="true">not said</li><li role="presentation">no item</li></ul>
  <div role="feed"><article id="card" tabindex="0">one</article><article tabindex="0">two</article></div>
  <x:item id="prefixed" role="option" tabindex="0">a</x:item><my-item.v2 id="dotted" role="option" tabindex="0">b</my-item.v2>
  <script>document.getElementById("card").addEventListener("focus", () => document.querySelector("[role=feed]").append(document.createElement("article")), { once: true });</script>`;

test("a focus on an element of a set is told with how many of its kind the page shows, after its own focus handlers", async ({ page }) => {
  const told: { e: string; id: string; ofKind?: number }[] = [];
  await page.exposeFunction("__ae", (said: string) => { told.push(JSON.parse(said)); });
  await page.addInitScript(LISTENER);
  await page.route("**/kinds.html", (route) => route.fulfill({ contentType: "text/html", body: PAGE }));
  await page.goto("/kinds.html");
  for (const id of ["link", "item", "card", "prefixed", "dotted"]) await page.locator(`#${id}`).focus();
  await expect.poll(() => told.filter((said) => said.e === "focusin").map((said) => [said.id, said.ofKind])).toEqual([["link", undefined], ["item", 2], ["card", 3], ["prefixed", 1], ["dotted", 1]]);
});
