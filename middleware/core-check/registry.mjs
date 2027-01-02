/**
 * A registry on 127.0.0.1 for two-ways-check.sh (A11-1208): the packed tarballs of a folder, served as npm and pnpm ask for them. It is there because the facade needs two versions of one package name,
 * which installing tarballs by their paths cannot give. It holds those packages alone: a project points the `@a11ign` scope at it, and gets everything else from its usual registry.
 *
 *     node registry.mjs <folder of tarballs> <file to write the port into>
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";

const [folder, portFile] = process.argv.slice(2);
const tarballs = readdirSync(folder).filter((name) => name.endsWith(".tgz"));

const server = createServer(answer);
server.listen(0, "127.0.0.1", () => writeWhole(portFile, String(server.address().port)));

/** Writes `text` to `path`: beside it first and then renamed, so that the script that waits for the file never reads half a number. */
function writeWhole(path, text) {
  writeFileSync(`${path}.new`, text);
  renameSync(`${path}.new`, path);
}

function answer(request, response) {
  const path = decodeURIComponent(request.url.split("?", 1)[0].slice(1));
  const tarball = tarballs.find((file) => path === `tarballs/${file}`);
  if (tarball) { response.end(readFileSync(join(folder, tarball))); return; }
  const found = documentOf(path, `http://${request.headers.host}`);
  response.writeHead(found ? 200 : 404, { "content-type": "application/json" });
  response.end(JSON.stringify(found ?? { error: "Not found" }));
}

/** The registry's document of the package `name`, its tarballs fetched from `origin`, or nothing where no tarball is of it. The highest version is `latest`. */
function documentOf(name, origin) {
  const versions = tarballs.map((file) => published(file, origin)).filter((each) => each.name === name).toSorted((a, b) => a.version.localeCompare(b.version, "en", { numeric: true }));
  if (versions.length === 0) return;
  return { name, "dist-tags": { latest: versions.at(-1).version }, versions: Object.fromEntries(versions.map((each) => [each.version, each])) };
}

/** What the tarball `file` is published as: its manifest, with where to fetch it from `origin` and the sum of its bytes. */
function published(file, origin) {
  const path = join(folder, file);
  const manifest = JSON.parse(execFileSync("tar", ["-xzOf", path, "package/package.json"], { encoding: "utf8" }));
  const integrity = `sha512-${createHash("sha512").update(readFileSync(path)).digest("base64")}`;
  return { ...manifest, dist: { tarball: `${origin}/tarballs/${file}`, integrity } };
}
