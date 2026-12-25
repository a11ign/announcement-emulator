import { after, test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { boxFontsConfig, FONTS_FOLDER } from "../sample-suite/tests/corpus/box-fonts.mjs";

// A11-971: a corpus reading runs its browser with the boxes' fonts, or is not made.
const toClear: (() => void)[] = [];
after(() => { for (const clear of toClear.splice(0)) clear(); });

function temporary(): string {
  const folder = mkdtempSync(join(tmpdir(), "box-fonts-"));
  toClear.push(() => rmSync(folder, { recursive: true, force: true }));
  return folder;
}

/** A server that answers every request with `bytes`, and an archive holding one "font". */
async function archiveServer() {
  const source = temporary();
  mkdirSync(join(source, FONTS_FOLDER));
  writeFileSync(join(source, FONTS_FOLDER, "A.ttf"), "a font");
  execFileSync("tar", ["-czf", join(source, "a.tar.gz"), "-C", source, FONTS_FOLDER]);
  const bytes = readFileSync(join(source, "a.tar.gz"));
  const server = createServer((_request, response) => response.end(bytes));
  await new Promise<void>((listening) => server.listen(0, "127.0.0.1", listening));
  toClear.push(() => { server.close(); });
  const { port } = server.address() as { port: number };
  return { url: `http://127.0.0.1:${port}/a.tar.gz`, sha256: createHash("sha256").update(bytes).digest("hex") };
}

test("the fonts are downloaded once, and the fontconfig file names them for what a box draws", async () => {
  const folder = temporary();
  const archive = await archiveServer();
  const config = await boxFontsConfig({ folder, ...archive });
  assert.equal(readFileSync(join(folder, FONTS_FOLDER, "A.ttf"), "utf8"), "a font");
  const written = readFileSync(config, "utf8");
  assert.ok(written.includes(`<dir>${join(folder, FONTS_FOLDER)}</dir>`), written);
  for (const [asked, given] of [["Helvetica", "Liberation Sans"], ["Times New Roman", "Liberation Serif"], ["Courier New", "Liberation Mono"]]) {
    assert.match(written, new RegExp(`<string>${asked}</string></test>.*<string>${given}</string>`));
  }
  assert.deepEqual(readdirSync(folder).sort(), ["fonts.conf", FONTS_FOLDER]);
  assert.equal(await boxFontsConfig({ folder, url: "http://127.0.0.1:1/gone", sha256: "" }), config);      // nothing is downloaded again
});

test("an archive with another checksum stops the reading, and nothing is kept of it", async () => {
  const folder = temporary();
  const { url } = await archiveServer();
  await assert.rejects(boxFontsConfig({ folder, url, sha256: "0".repeat(64) }), /this corpus reading is not made: the archive's sha256 is/);
  assert.equal(existsSync(join(folder, FONTS_FOLDER)), false);
});

test("the corpus project of a reading (CORPUS_PAGES) runs its browser with them, and another run does not; both show scrollbars", { skip: process.platform !== "linux" }, () => {
  const home = temporary();
  mkdirSync(join(home, ".local", "share", "a11ign", "fonts", FONTS_FOLDER), { recursive: true });
  const config = new URL("../sample-suite/base.config.ts", import.meta.url).href;
  const print = `const { config } = await import(${JSON.stringify(config)}); const { launchOptions } = config.projects.find((p) => p.name === "corpus").use; console.log(JSON.stringify([launchOptions.ignoreDefaultArgs, launchOptions.env?.FONTCONFIG_FILE ?? null]));`;
  const launched = (extra: Record<string, string>) => JSON.parse(execFileSync(process.execPath, ["--input-type=module", "-e", print], { encoding: "utf8", env: { PATH: process.env.PATH, HOME: home, ...extra } }));
  assert.deepEqual(launched({ CORPUS_PAGES: "pages.json" }), [["--hide-scrollbars"], join(home, ".local", "share", "a11ign", "fonts", "fonts.conf")]);
  assert.deepEqual(launched({}), [["--hide-scrollbars"], null]);
});
