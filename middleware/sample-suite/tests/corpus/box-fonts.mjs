// The boxes' fonts for a corpus reading on Linux (A11-971). A box is Windows: a page that asks for Helvetica, Arial, Times New Roman or Courier New gets Arial, Times New Roman or Courier New there. A host with
// DejaVu alone lays the same text out wider, so a page that cuts its labels to fit a width cuts them earlier (18135). The Liberation fonts have the same widths, letter by letter.
// They are downloaded for the reading into ~/.local/share/a11ign/fonts and named by a fontconfig file of the reading's own: nothing is installed on the host and nothing is committed.
// base.config.ts runs this file, which prints that fontconfig file's path; where the fonts cannot be had it fails, and the reading stops: a reading in other fonts would be another measure.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";
import { pathToFileURL } from "node:url";

export const ARCHIVE_URL = "https://github.com/liberationfonts/liberation-fonts/files/7261482/liberation-fonts-ttf-2.1.5.tar.gz";
export const ARCHIVE_SHA256 = "7191c669bf38899f73a2094ed00f7b800553364f90e2637010a69c0e268f25d0";
export const FONTS_FOLDER = "liberation-fonts-ttf-2.1.5";
export const HOME_FOLDER = join(homedir(), ".local", "share", "a11ign", "fonts");

// what a page may ask for, and the Liberation family with the widths of what a box draws for it
const SUBSTITUTES = [
  ["Arial", "Liberation Sans"], ["Helvetica", "Liberation Sans"], ["sans-serif", "Liberation Sans"],
  ["Times New Roman", "Liberation Serif"], ["serif", "Liberation Serif"],
  ["Courier New", "Liberation Mono"],
];

const escapeXml = (text) => text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

// a runner starts without the fonts, so one dropped connection would stop its whole reading (A11-1179)
const RETRY_WAITS_MS = [1000, 3000];
// for one try: three of them last about what one try did with fetch's own limit of 300 s
const TRY_TIMEOUT_MS = 100_000;

/** Gives the path of the fontconfig file that adds the boxes' fonts to the host's, downloading the fonts where `folder` does not hold them yet. Throws where they cannot be had. */
export async function boxFontsConfig({ folder = HOME_FOLDER, url = ARCHIVE_URL, sha256 = ARCHIVE_SHA256, retryWaitsMs = RETRY_WAITS_MS, tryTimeoutMs = TRY_TIMEOUT_MS } = {}) {
  mkdirSync(folder, { recursive: true });
  if (!existsSync(join(folder, FONTS_FOLDER))) {
    await fetchFonts(folder, url, sha256, { waitsMs: retryWaitsMs, timeoutMs: tryTimeoutMs }).catch((error) => {
      throw new Error(`the boxes' fonts could not be had from ${url}, so this corpus reading is not made: ${error.message}`, { cause: error });
    });
  }
  const written = join(folder, `fonts.conf.${process.pid}`);
  writeFileSync(written, fontsConfig(folder));
  const config = join(folder, "fonts.conf");
  renameSync(written, config);      // over the one there, whole at every moment
  return config;
}

// Unpacked in a folder of this run's own and moved into place in one rename, because shards start together: the fonts' folder is never there in part.
async function fetchFonts(folder, url, sha256, tries) {
  const bytes = await download(url, tries);
  const found = createHash("sha256").update(bytes).digest("hex");
  if (found !== sha256) throw new Error(`the archive's sha256 is ${found}, not ${sha256}`);
  const unpacking = mkdtempSync(join(folder, "unpacking-"));
  try {
    const archive = join(unpacking, "fonts.tar.gz");
    writeFileSync(archive, bytes);
    execFileSync("tar", ["-xzf", archive, "-C", unpacking]);
    moveUnlessThere(join(unpacking, FONTS_FOLDER), join(folder, FONTS_FOLDER));
  } finally {
    rmSync(unpacking, { recursive: true, force: true });
  }
}

function moveUnlessThere(from, to) {
  try {
    renameSync(from, to);
  } catch (error) {
    if (!existsSync(to)) throw error;      // else another run moved its own there first
  }
}

// a failed connection, a 429 or a 5xx is tried again after each of the waits; any other answer is final
async function download(url, { waitsMs, timeoutMs }) {
  for (let tries = 1; ; tries += 1) {
    try {
      return await downloadOnce(url, timeoutMs);
    } catch (error) {
      if (!error.mayPass || tries > waitsMs.length) throw new Error(`${error.message} (tries: ${tries})`, { cause: error });
      await sleep(waitsMs[tries - 1]);
    }
  }
}

async function downloadOnce(url, timeoutMs) {
  let status;
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
    status = response.status;
    if (response.ok) return Buffer.from(await response.arrayBuffer());
  } catch (error) {
    throw Object.assign(new Error(`the connection failed: ${error.cause?.message || error.message}`, { cause: error }), { mayPass: true });
  }
  throw Object.assign(new Error(`the server answered ${status}`), { mayPass: status === 429 || status >= 500 });
}

// The substitutions come before the host's own rules, so that those work from the Liberation family's name. The cache folder comes first, so that the fonts' cache is written beside them.
function fontsConfig(folder) {
  const rules = SUBSTITUTES.map(([asked, given]) =>
    `  <match target="pattern"><test qual="any" name="family"><string>${asked}</string></test><edit name="family" mode="assign" binding="same"><string>${given}</string></edit></match>`);
  return `<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <cachedir>${escapeXml(join(folder, "cache"))}</cachedir>
  <dir>${escapeXml(join(folder, FONTS_FOLDER))}</dir>
${rules.join("\n")}
  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>
</fontconfig>
`;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) console.log(await boxFontsConfig());
