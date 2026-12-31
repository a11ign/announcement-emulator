import { spawnSync } from "node:child_process";
import { createServer, type Server } from "node:net";
import { fileURLToPath } from "node:url";

import { afterEach, expect, test } from "@rstest/core";

import { COUNT, FIRST, freePort } from "../sample-suite/tests/free-port.mjs";

const servers: Server[] = [];
afterEach(() => { for (const server of servers.splice(0)) server.close(); });

const hold = (port: number) => new Promise<number>((resolve, reject) => {
  const server = createServer();
  servers.push(server);
  server.once("error", reject);
  server.listen(port, "127.0.0.1", () => resolve(port));
});

test("the sample suite's port is outside every range a system gives away by itself", () => {
  expect(FIRST).toBeGreaterThan(1023);
  expect(FIRST + COUNT).toBeLessThanOrEqual(32_768);
});

test("a port that something holds is passed over", async () => {
  const held = await hold(await freePort());
  const draws = [(held - FIRST) / COUNT, (held - FIRST) / COUNT, 0.5];
  const found = await freePort(() => draws.shift() ?? Math.random());
  expect(found).not.toBe(held);
});

test("the config names one port, and each load of it finds the same", () => {
  const config = fileURLToPath(new URL("../sample-suite/base.config.ts", import.meta.url));
  const print = `const load = async (n) => (await import(${JSON.stringify(`file://${config}`)} + "?" + n)).config.webServer.env.PORT; console.log(JSON.stringify([await load(1), await load(2)]))`;
  const run = spawnSync(process.execPath, ["--input-type=module", "-e", print], { encoding: "utf8", env: { ...process.env, SAMPLE_SUITE_PORT: "" } });
  expect(run.stderr).toBe("");
  const [first, second] = JSON.parse(run.stdout) as string[];
  expect(second).toBe(first);
  expect(Number(first)).toBeGreaterThanOrEqual(FIRST);
  expect(Number(first)).toBeLessThan(FIRST + COUNT);
});
