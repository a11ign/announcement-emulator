import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { percent, readSupported } from "./supported.ts";
import type { SupportedBuild } from "./supported.types.ts";
import type { RepositoryLinksResult, WithDescription } from "./user-docs.types.ts";

// A11-629: the pages a developer outside a11ign reads, the npm page (README.md) and every page of docs/ but the maintainers' ones, which nothing here holds to these rules.

const PACKAGE = fileURLToPath(new URL("..", import.meta.url));
/** How the npm page links to the repository: `docs/` and `results/` are not packed, so a relative link there would be broken. */
const REPOSITORY_FILES = "https://github.com/a11ign/foresay/blob/main/";
/** A link into this repository under either name: GitHub redirects the earlier one, so such a link works, but the link check reads only `REPOSITORY_FILES`. */
const LINK_INTO_REPOSITORY = /github(usercontent)?\.com\/a11ign\/(foresay|announcement-emulator)\/(blob|tree|raw|main)\b/;
const MAINTAINERS_PAGES = new Set(["maintainers.md", "release-candidate-0.1.0.md", "rules.md"]);
const USER_PAGES = ["README.md", ...readdirSync(join(PACKAGE, "docs")).filter((name) => name.endsWith(".md") && !MAINTAINERS_PAGES.has(name)).map((name) => `docs/${name}`)];

const read = (path: string): string => readFileSync(join(PACKAGE, path), "utf8");
const withoutCodeBlocks = (text: string): string => text.replaceAll(/^```[\s\S]*?^```$/gm, "");
/** A heading's anchor as GitHub makes it. */
const anchorOf = (heading: string): string => heading.toLowerCase().replaceAll(/[^\p{L}\p{N} _-]/gu, "").replaceAll(' ', "-");
const anchorsIn = (file: string): string[] => [...withoutCodeBlocks(readFileSync(file, "utf8")).matchAll(/^#{1,6} (.+)$/gm)].map((match) => anchorOf(match[1]!));

/** The target of each link: `[text](target "title")`, and `[name]: target` of a reference link. */
const linksIn = (page: string): string[] => [...withoutCodeBlocks(read(page)).matchAll(/\]\(([^)\s]+)[^)]*\)|^\[[^\]]+\]:\s+(\S+)/gm)].map((match) => match[1] ?? match[2]!);

/** Each link of a page that names something in this repository, as the file it names and the heading in it, if any. */
function repositoryLinks(page: string): RepositoryLinksResult[] {
  return linksIn(page).filter((link) => link.startsWith(REPOSITORY_FILES) || !/^[a-z]+:/i.test(link)).map((link) => {
    const [path, anchor] = link.split("#") as [string, string?];
    // No path is a link to a heading of the page itself.
    const file = link.startsWith(REPOSITORY_FILES) ? resolve(PACKAGE, "..", path.slice(REPOSITORY_FILES.length)) : resolve(PACKAGE, path ? join(dirname(page), path) : page);
    return { link, file, anchor };
  });
}

test("the pages held are the npm page and every page of docs/ that is not for maintainers, the SDK quick start among them", () => {
  assert.deepEqual(USER_PAGES.toSorted((a, b) => a.localeCompare(b, "en")), ["docs/attach.md", "docs/mcp.md", "docs/migration.md", "docs/playwright.md", "docs/recordings.md", "docs/sdk.md", "docs/standalone.md", "docs/usage.md", "README.md"]);
});

test("the user pages and the npm summary name no ticket, decision record or person of the team, no spike and no fleet", () => {
  const internal = [/\bA11-\d+\b/i, /\ba11ign#\d+\b/i, /chairman/i, /\bADR[ -]?\d*\b/i, /\bspikes?\b/i, /\bthe owner\b/i, /published nowhere/i, /\bfleet\b/i];
  // package.json's `description` is what npm shows in a search and above the page.
  const { description } = JSON.parse(read("package.json")) as WithDescription;
  for (const [where, text] of [...USER_PAGES.map((page) => [page, read(page)]), ["package.json description", description]] as [string, string][]) {
    for (const pattern of internal) assert.doesNotMatch(text, pattern, where);
  }
});

test("the user pages say what Foresay is in the approved words, and that the speech is advisory and never evidence", () => {
  for (const page of USER_PAGES) {
    const text = read(page);
    assert.ok(text.includes("Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access."), page);
    assert.match(text, /advisory/i, page);
    assert.match(text, /never evidence/i, page);
  }
});

test("the user pages claim no NVDA, endorsement or compatibility, and show no image or logo", () => {
  for (const page of USER_PAGES) {
    // Line breaks are spaces to a reader, so to the patterns too.
    assert.doesNotMatch(read(page).replaceAll(/\s+/g, " "), /NVDA[- ]compatible|compatible with NVDA|endorsed by NV Access|NV Access endorses|\bis NVDA\b|official NVDA/i, page);
    assert.doesNotMatch(read(page), /!\[|<img\b/i, page);
  }
});

test("the user pages hold no invisible character, which would make two different strings read the same", () => {
  for (const page of USER_PAGES) assert.doesNotMatch(read(page), /[\u200B-\u200F\u2060\uFEFF]/, page);
});

test("the README shows what the output looks like", () => {
  const section = read("README.md").split(/^### What the output looks like$/m, 2)[1]?.split(/^## /m, 1)[0];
  assert.match(section ?? "", /^```\n[\s\S]*^\+\d+\.\d+s {2}focus [\s\S]*^```$/m);
});

test("every link of a user page into the repository names a file that is there, and a heading it has", () => {
  for (const page of USER_PAGES) {
    const links = repositoryLinks(page);
    assert.ok(links.length > 0, `${page} has no link to check`);
    for (const { link, file, anchor } of links) {
      assert.ok(existsSync(file), `${page}: ${link} names no file`);
      if (anchor !== undefined) assert.ok(anchorsIn(file).includes(anchor), `${page}: ${link} names no heading`);
    }
  }
});

test("a link by the repository's earlier name counts as a link into it, as one by its new name does", () => {
  for (const name of ["announcement-emulator", "foresay"]) assert.match(`https://github.com/a11ign/${name}/blob/main/README.md`, LINK_INTO_REPOSITORY);
});

test("a user page links to the repository's files at main, which is what the link check reads", () => {
  for (const page of USER_PAGES) {
    const elsewhere = linksIn(page).filter((link) => LINK_INTO_REPOSITORY.test(link) && !link.startsWith(REPOSITORY_FILES));
    assert.deepEqual(elsewhere, [], page);
  }
});

test("the npm page links to nothing by a relative path, which would be broken on npm", () => {
  const relative = linksIn("README.md").filter((link) => !/^(https?:|#)/.test(link));
  assert.deepEqual(relative, []);
});

/** The README's table row for a build, from the list's own figures. */
function row(build: SupportedBuild): string {
  const linux = build.measured["devtools-linux"]!, macos = build.measured["devtools-macos"]!;
  const dates = [...new Set([linux.date, macos.date])].join(", ");
  return `| ${build.playwright.join(", ")} | ${build.chromium} | ${percent(linux.agreement)} | ${percent(macos.agreement)} | ${linux.population!.pages}, ${macos.population!.pages} | ${dates} |`;
}

test("the README's table of supported versions is supported-versions.json's, build for build", () => {
  const lines = read("README.md").split("\n");
  assert.ok(lines.includes("| Playwright | Chromium | Linux | macOS | Pages compared (Linux, macOS) | Measured |"), "the columns are in the order the rows are checked in");
  // Any table row that names a Chromium build, however it is written, so that a second table cannot hold other figures unseen.
  const rows = lines.filter((line) => line.startsWith("|") && /\b\d+\.\d+\.\d+\.\d+\b/.test(line));
  assert.deepEqual(rows, readSupported().builds.map(row));
});
