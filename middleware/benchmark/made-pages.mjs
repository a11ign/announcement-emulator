/**
 * The pages the benchmark's inputs are recorded from, and what is done to each. All of it is made here, so that nothing in the inputs is anyone else's.
 */

const PAGE_FIELDS = 14;
const SCRIPT = `<script>
let said = 0, added = 0;
more.addEventListener("change", () => { extra.innerHTML = more.checked ? '<label for="note">Note</label> <textarea id="note"></textarea>' : ""; });
add.addEventListener("click", () => { added += 1; extra.insertAdjacentHTML("beforeend", "<p><label>Line " + added + " <input></label></p>"); });
say.addEventListener("click", () => { let left = 3; const tell = () => { said += 1; document.getElementById("status").textContent = "Checked " + said + " times"; if (--left) setTimeout(tell, 150); }; tell(); });
</script>`;

/** A case: the `name` of its inputs, the `page` it is of, and `steps`, the actions done to the page one at a time. */
export const CASES = [
  { name: "form-100", page: formPage(), steps: onTheForm },
  { name: "mixed-1000", page: mixedPage(118), steps: onTheMixedPage },
  { name: "mixed-2000", page: mixedPage(285), steps: onTheMixedPage },
];

/** The cases too large to commit: recorded on the day of a `--full` comparison. */
export const HEAVY_CASES = [
  { name: "nodes-10000", page: mixedPage(1250), steps: onTheMixedPage },
  { name: "nodes-100000", page: mixedPage(12_500), steps: onTheMixedPage },
];

export const SECOND_PAGE = documentOf("Second page", `<main><h1>Second page</h1>${field("code", "Code")}<button type="button">Done</button></main>`);

/** A form of about 100 accessibility nodes. */
function formPage() {
  const fields = Array.from({ length: PAGE_FIELDS }, (_, n) => field(`f${n}`, `Field ${n + 1}`)).join("");
  return documentOf("Made form", `<main><h1>Made form</h1><form>${fields}<fieldset><legend>Delivery</legend><label><input type="radio" name="d"> Post</label><label><input type="radio" name="d"> Collect</label></fieldset>
<p><label><input type="checkbox" id="more"> More</label></p><button type="button">Send</button></form></main>`);
}

/** A whole document with the `title` and `body` given. */
export function documentOf(title, body) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>${title}</title></head><body>${body}</body></html>`;
}

/** A labelled input: `id` ties the two, `label` is what it is called, `type` is the input's. */
function field(id, label, type = "text") {
  return `<p><label for="${id}">${label}</label> <input id="${id}" type="${type}"></p>`;
}

/** A form that changes, a live region, a frame, a link to another page and a table of `rows` rows, which makes the page as large as asked. */
export function mixedPage(rows) {
  const listed = Array.from({ length: rows }, (_, n) => `<tr><td>Item ${n + 1}</td><td><a href="#item-${n + 1}">Open</a></td></tr>`).join("");
  return documentOf("Made mixed page", `<header><nav aria-label="Site"><a href="/second">Next page</a> <a href="#main">Skip</a></nav></header>
<main id="main"><h1>Made mixed page</h1><form>${person("Sender")}${person("Receiver")}
<p><label><input type="checkbox" id="more"> Add a note</label></p><div id="extra"></div>
<button type="button" id="add">Add a line</button> <button type="button" id="say">Check</button></form>
<div role="status" id="status"></div>
<iframe title="Help" srcdoc="<h2>Help</h2><button>Ask</button> <a href='#'>Read more</a>"></iframe>
<table><caption>Items</caption><thead><tr><th>Item</th><th>Action</th></tr></thead><tbody>${listed}</tbody></table></main>${SCRIPT}`);
}

/** The fields of one person, `who`: two of them on a page give its labels twice. */
function person(who) {
  return `<fieldset><legend>${who}</legend>${field(`${who}-name`, "Name")}${field(`${who}-mail`, "Email", "email")}</fieldset>`;
}

async function onTheForm(page, step) {
  await tabs(page, step, 8);
  await step(() => page.keyboard.type("made"));
  await tabs(page, step, 6);
}

/** Tab on `page`, `times` times, each a `step` of its own. */
async function tabs(page, step, times) {
  for (let n = 0; n < times; n += 1) await step(() => page.keyboard.press("Tab"));
}

async function onTheMixedPage(page, step) {
  await tabs(page, step, 7);
  await step(() => page.locator("#more").check());
  await step(() => page.locator("#add").click());
  await step(() => page.locator("#say").click());
  await tabs(page, step, 5);
  await step(() => page.getByRole("link", { name: "Next page" }).click());
  await tabs(page, step, 3);
}
