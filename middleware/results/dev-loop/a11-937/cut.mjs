// A11-937: one piece of a rendered page, as a static file: scripts and load handlers removed, styles kept, then the elements a spec names taken out. No script of the page runs.
//   node cut.mjs <report.json | piece.html> <out.html> '<spec>'      (run from sample-suite, whose node_modules hold Playwright)
// <spec> is JSON: {"remove": ["<css selector>", ...], "body": "<html that replaces the body's content>"}. Prints what is left: the body's children and the element count.
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
const { chromium } = createRequire(`${process.cwd()}/package.json`)("@playwright/test");
const [from, to, spec] = process.argv.slice(2);
const { remove = [], body } = JSON.parse(spec ?? "{}");

function source() {
  const text = readFileSync(from, "utf8");
  if (!from.endsWith(".json")) return text;
  const { html, htmlAttributes, sheets } = JSON.parse(text).value;
  const attributes = htmlAttributes.map(([name, value]) => ` ${name}="${value.replaceAll("&", "&amp;").replaceAll('"', "&quot;")}"`).join("");
  const extra = sheets.map((sheet) => `<style>${sheet.css}</style>`).join("");
  return `<!DOCTYPE html><html${attributes}>${html.replace("</head>", () => `${extra}</head>`)}</html>`;
}

const browser = await chromium.launch();
const context = await browser.newContext({ javaScriptEnabled: false, offline: true });
const page = await context.newPage();
await page.setContent(source(), { waitUntil: "domcontentloaded" });
const made = await page.evaluate(({ remove, body }) => {
  for (const element of document.querySelectorAll("script, link[as=script], link[rel=modulepreload]")) element.remove();
  for (const element of document.querySelectorAll("*")) { element.removeAttribute("onload"); element.removeAttribute("onerror"); }
  const gone = remove.map((selector) => { const found = document.querySelectorAll(selector); found.forEach((element) => element.remove()); return [selector, found.length]; });
  if (body !== undefined) document.body.innerHTML = body;
  const name = (element) => element.tagName.toLowerCase() + (element.id ? `#${element.id}` : "") + (typeof element.className === "string" && element.className ? `.${element.className.trim().split(/\s+/)[0]}` : "");
  return { gone, elements: document.body.querySelectorAll("*").length, children: [...document.body.children].map(name), html: `<!DOCTYPE html>${document.documentElement.outerHTML}` };
}, { remove, body });
writeFileSync(to, made.html);
console.log(to.split("/").pop(), JSON.stringify(made.gone), made.elements, made.children.join(" "));
await browser.close();
