/**
 * The figures of a session of the SDK (A11-1206), beside `measure.py`'s of the engine alone: from `launch` until it resolves and until the first speech of a page, the
 * memory of every process under this one at rest, and a drain's time. Linux only: memory is read from /proc. The browser runs headless and without its sandbox.
 *
 *     node docs/foresay-standalone/measure-sdk.mjs <an unpacked bundle> <a Chromium executable> [runs]
 */
import { readdirSync, readFileSync } from "node:fs";

import { foresay } from "../../middleware/src/core.ts";
import { serve } from "../../middleware/test-site/serve.mjs";

const REST_MS = 3000;

function status(pid) {
  try { return readFileSync(`/proc/${pid}/status`, "utf8"); } catch { return ""; }
}

/** The resident memory of every process under this one, in MiB. */
function resident() {
  const all = readdirSync("/proc").filter((name) => /^\d+$/.test(name)).map((pid) => [Number(pid), status(pid)]);
  const family = new Set([process.pid]);
  for (let size = 0; size !== family.size;) {
    size = family.size;
    for (const [pid, text] of all) if (family.has(Number(/^PPid:\s+(\d+)/m.exec(text)?.[1]))) family.add(pid);
  }
  family.delete(process.pid);
  return Math.round(all.filter(([pid]) => family.has(pid)).reduce((sum, [, text]) => sum + Number(/^VmRSS:\s+(\d+)/m.exec(text)?.[1] ?? 0), 0) / 1024);
}

async function once(options, url) {
  const began = performance.now();
  const since = () => Math.round(performance.now() - began);
  const session = await foresay.launch(options);
  const found = { launched: since() };
  const heard = new Promise((resolve) => { session.on("speech", resolve); });
  await session.navigate(url);
  await heard;
  found.first = since();
  await new Promise((resolve) => setTimeout(resolve, REST_MS));
  found.rss = resident();
  const asked = performance.now();
  await session.drain();
  found.drain = Math.round(performance.now() - asked);
  await session.close();
  return found;
}

const [bundle, executablePath, runs = "5"] = process.argv.slice(2);
const site = await serve();
const all = [];
for (let i = 0; i < Number(runs); i += 1) all.push(await once({ bundle, executablePath, headless: true, sandbox: false }, site.url));
await site.close();
for (const name of ["launched", "first", "rss", "drain"]) {
  const values = all.map((run) => run[name]).toSorted((a, b) => a - b);
  console.log(`${name}: median ${values[Math.floor(values.length / 2)]}, from ${values[0]} to ${values.at(-1)} (${values.length} runs)`);
}
