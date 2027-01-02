import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";

import { boxFontsConfig, FONTS_FOLDER } from "../sample-suite/tests/corpus/box-fonts.mjs";
import type { ToClear, WithPort } from "./box-fonts.types.ts";

/** A11-971: a corpus reading runs its browser with the boxes' fonts, or is not made. */
const toClear: ToClear[] = [];
after(() => { for (const clear of toClear.splice(0)) clear(); });

/** A server of an archive holding one "font". Its first answers are `answers` (a status, "drop" for a cut connection, or "hang" for none), then the archive. `askedAt` holds when each request came. */
async function archiveServer(...answers: (number | "drop" | "hang")[]) {
  const source = temporary();
  mkdirSync(join(source, FONTS_FOLDER));
  writeFileSync(join(source, FONTS_FOLDER, "A.ttf"), "a font");
  execFileSync("tar", ["-czf", join(source, "a.tar.gz"), "-C", source, FONTS_FOLDER]);
  const bytes = readFileSync(join(source, "a.tar.gz"));
  const askedAt: number[] = [];
  const server = createServer((request, response) => {
    const answer = answers[askedAt.push(Date.now()) - 1];
    if (answer === "drop") return request.socket.destroy();
    if (answer === "hang") return;
    response.statusCode = answer ?? 200;
    response.end(bytes);
  });
  await new Promise<void>((listening) => server.listen(0, "127.0.0.1", listening));
  toClear.push(() => { server.closeAllConnections(); server.close(); });
  const { port } = server.address() as WithPort;
  return { url: `http://127.0.0.1:${port}/a.tar.gz`, sha256: createHash("sha256").update(bytes).digest("hex"), askedAt, asked: () => askedAt.length };
}

function temporary(): string {
  const folder = mkdtempSync(join(tmpdir(), "box-fonts-"));
  toClear.push(() => rmSync(folder, { recursive: true, force: true }));
  return folder;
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

const NO_WAITS = [0, 0];

test("a download that fails in a way that may pass is tried again", async () => {
  for (const first of [503, 429, "drop"] as const) {
    const folder = temporary();
    const { url, sha256, asked } = await archiveServer(first, first);
    await boxFontsConfig({ folder, url, sha256, retryWaitsMs: NO_WAITS });
    assert.equal(readFileSync(join(folder, FONTS_FOLDER, "A.ttf"), "utf8"), "a font", String(first));
    assert.equal(asked(), 3, String(first));
  }
});

test("after the third try the reading stops, and says how many tries were made", async () => {
  const { url, sha256, asked } = await archiveServer(503, 503, 503);
  await assert.rejects(boxFontsConfig({ folder: temporary(), url, sha256, retryWaitsMs: NO_WAITS }), /this corpus reading is not made: the server answered 503 \(tries: 3\)/);
  assert.equal(asked(), 3);
});

test("an answer that will not change is asked for once", async () => {
  const { url, sha256, asked } = await archiveServer(404);
  await assert.rejects(boxFontsConfig({ folder: temporary(), url, sha256, retryWaitsMs: NO_WAITS }), /the server answered 404 \(tries: 1\)/);
  assert.equal(asked(), 1);
});

test("the waits between the tries are one second and then three", async () => {
  const { url, sha256, askedAt } = await archiveServer(503, 503);
  await boxFontsConfig({ folder: temporary(), url, sha256 });
  const [first, second] = [askedAt[1] - askedAt[0], askedAt[2] - askedAt[1]];
  assert.ok(first >= 950 && second >= 2950 && first < second, `${first} ms, then ${second} ms`);
});

test("a try that gets no answer is given up and made again", async () => {
  const { url, sha256, asked } = await archiveServer("hang");
  await boxFontsConfig({ folder: temporary(), url, sha256, retryWaitsMs: NO_WAITS, tryTimeoutMs: 2000 });
  assert.equal(asked(), 2);
});

test("an archive with another checksum stops the reading, and nothing is kept of it", async () => {
  const folder = temporary();
  const { url } = await archiveServer();
  await assert.rejects(boxFontsConfig({ folder, url, sha256: "0".repeat(64) }), /this corpus reading is not made: the archive's sha256 is/);
  assert.equal(existsSync(join(folder, FONTS_FOLDER)), false);
});

test("the corpus project of a reading (CORPUS_PAGES) runs its browser with them and unhinted letters, and another run does not; both show scrollbars", { skip: process.platform !== "linux" }, () => {
  const home = temporary();
  mkdirSync(join(home, ".local", "share", "a11ign", "fonts", FONTS_FOLDER), { recursive: true });
  const config = new URL("../sample-suite/base.config.ts", import.meta.url).href;
  const print = `const { config } = await import(${JSON.stringify(config)}); const { launchOptions } = config.projects.find((p) => p.name === "corpus").use; console.log(JSON.stringify([launchOptions.ignoreDefaultArgs, launchOptions.env?.FONTCONFIG_FILE ?? null, launchOptions.args.includes("--font-render-hinting=none"), launchOptions.args.includes("--disable-blink-features=AutomationControlled")]));`;
  const launched = (extra: Record<string, string>) => JSON.parse(execFileSync(process.execPath, ["--input-type=module", "-e", print], { encoding: "utf8", env: { PATH: process.env.PATH, HOME: home, ...extra } }));
  assert.deepEqual(launched({ CORPUS_PAGES: "pages.json" }), [["--hide-scrollbars"], join(home, ".local", "share", "a11ign", "fonts", "fonts.conf"), true, true]);
  assert.deepEqual(launched({}), [["--hide-scrollbars"], null, false, true]);
});
