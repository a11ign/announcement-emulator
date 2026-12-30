// Prints a loopback port that is free now, for a server that is started a moment later (`base.config.ts`).
//
// The port is outside the range a system gives to a connection or a server that names none: 32768 to 60999 on Linux, 49152 to 65535 on macOS and Windows. One from that range can be given away between this look and the
// server's start. That ended one page's run in a reading of 129 pages with "address already in use" (30 December 2026), and the reading was not kept.
import { realpathSync } from "node:fs";
import { createServer } from "node:net";
import { fileURLToPath } from "node:url";

export const FIRST = 20_000;
export const COUNT = 10_000;
const TRIES = 50;

/** Whether nothing listens at `port` on this machine's loopback address. */
const isFree = (port) => new Promise((resolve) => {
  const server = createServer();
  server.once("error", () => resolve(false));
  server.listen(port, "127.0.0.1", () => server.close(() => resolve(true)));
});

/** A free port from FIRST on, below FIRST + COUNT: drawn, so that runs started together do not look at the same one. */
export async function freePort(draw = Math.random) {
  for (let tried = 0; tried < TRIES; tried += 1) {
    const port = FIRST + Math.floor(draw() * COUNT);
    if (await isFree(port)) return port;
  }
  throw new Error(`no free port in ${TRIES} tries from ${FIRST} to ${FIRST + COUNT - 1}`);
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) console.log(String(await freePort()));
