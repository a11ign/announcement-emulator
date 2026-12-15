import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { percent, readSupported, type SupportedBuild } from "./supported.ts";

// A11-629: the pages a developer outside a11ign reads, the npm page (README.md) and the usage guide (docs/usage.md). Internal material is in docs/maintainers.md, which nothing here holds to these rules.

const PACKAGE = fileURLToPath(new URL("..", import.meta.url));
/** How the npm page links to the repository: `docs/` and `results/` are not packed, so a relative link there would be broken. */
const REPOSITORY_FILES = "https://github.com/a11ign/announcement-emulator/blob/main/";
const USER_PAGES = ["README.md", "docs/usage.md"];

const read = (path: string): string => readFileSync(join(PACKAGE, path), "utf8");
const withoutCodeBlocks = (text: string): string => text.replace(/^```[\s\S]*?^```$/gm, "");
/** A heading's anchor as GitHub makes it. */
const anchorOf = (heading: string): string => heading.toLowerCase().replace(/[^\p{L}\p{N} _-]/gu, "").replace(/ /g, "-");
const anchorsIn = (file: string): string[] => [...withoutCodeBlocks(readFileSync(file, "utf8")).matchAll(/^#{1,6} (.+)$/gm)].map((match) => anchorOf(match[1]!));

/** Each link of a page that names something in this repository, as the file it names and the heading in it, if any. */
function repositoryLinks(page: string): { link: string; file: string; anchor: string | undefined }[] {
  const links = [...withoutCodeBlocks(read(page)).matchAll(/\]\(([^)\s]+)\)/g)].map((match) => match[1]!);
  return links.filter((link) => link.startsWith(REPOSITORY_FILES) || !/^[a-z]+:/i.test(link)).map((link) => {
    const [path, anchor] = link.split("#") as [string, string?];
    // No path is a link to a heading of the page itself.
    const file = link.startsWith(REPOSITORY_FILES) ? resolve(PACKAGE, "..", path.slice(REPOSITORY_FILES.length)) : resolve(PACKAGE, path ? join(dirname(page), path) : page);
    return { link, file, anchor };
  });
}

test("the user pages name no ticket, decision record or person of the team, and no spike", () => {
  const internal = [/\bA11-\d+\b/, /\ba11ign#\d+\b/, /chairman/i, /\bADR\b/, /\bspike\b/i, /\bthe owner\b/i];
  for (const page of USER_PAGES) for (const pattern of internal) assert.doesNotMatch(read(page), pattern, page);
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
    assert.doesNotMatch(read(page), /NVDA[- ]compatible|endorsed by NV Access|NV Access endorses|\bis NVDA\b|official NVDA/i, page);
    assert.doesNotMatch(read(page), /!\[|<img\b/i, page);
  }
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

test("the npm page links to nothing by a relative path, which would be broken on npm", () => {
  const relative = [...withoutCodeBlocks(read("README.md")).matchAll(/\]\(([^)\s]+)\)/g)].map((match) => match[1]!).filter((link) => !/^(https?:|#)/.test(link));
  assert.deepEqual(relative, []);
});

/** The README's table row for a build, from the list's own figures. */
function row(build: SupportedBuild): string {
  const linux = build.measured["devtools-linux"]!, macos = build.measured["devtools-macos"]!;
  return `| ${build.playwright.join(", ")} | ${build.chromium} | ${percent(linux.agreement)} | ${percent(macos.agreement)} | ${linux.population!.pages}, ${macos.population!.pages} | ${linux.date} |`;
}

test("the README's table of supported versions is supported-versions.json's, build for build", () => {
  const rows = read("README.md").split("\n").filter((line) => /^\| \d+\.\d+\.\d+/.test(line));
  assert.deepEqual(rows, readSupported().builds.map(row));
});
