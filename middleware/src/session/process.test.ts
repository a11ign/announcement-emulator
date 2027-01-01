import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { test } from "node:test";

import { endGroup, endWithin, finished } from "./process.ts";

const shell = (script: string) => spawn("sh", ["-c", script], { stdio: ["ignore", "ignore", "pipe"], detached: true });

test("a child that ends of itself within its time is not killed", async () => {
  const child = shell("sleep 0.2; exit 7");
  await endWithin(child, 5000);
  assert.deepEqual([child.exitCode, child.signalCode], [7, null]);
});

test("with a time of `Infinity` a child is waited for and never killed", async () => {
  const child = shell("sleep 0.2; exit 7");
  await endWithin(child, Infinity);
  assert.deepEqual([child.exitCode, child.signalCode], [7, null]);
});

test("what is written just after a child ended is still read", async () => {
  const child = shell("(sleep 0.2; echo late >&2) & exit 3");
  const said: string[] = [];
  child.stderr.setEncoding("utf8").on("data", (data: string) => { said.push(data); });
  const how = await finished(child, 5000);
  assert.deepEqual([how, said.join("")], ["3", "late\n"]);
});

test("a child's pipes that something else holds are let go", async () => {
  const child = shell("sleep 2 & exit 0");
  const began = Date.now();
  await finished(child, 100);
  assert.ok(Date.now() - began < 1500);
});
/** A script that starts a process in its own group, says its number and ends. */
const LEAVES_ONE = `const left = require("node:child_process").spawn("sleep", ["30"], { stdio: "ignore" }); left.unref(); process.stdout.write(String(left.pid));`;

const isAlive = (pid: number): boolean => { try { return process.kill(pid, 0); } catch { return false; } };

test("what is left of the group of a process that has ended is ended with it", async () => {
  const child = spawn(process.execPath, ["-e", LEAVES_ONE], { detached: true, stdio: ["ignore", "pipe", "ignore"] });
  let said = "";
  child.stdout.on("data", (data: Buffer) => { said += data.toString(); });
  await once(child, "close");
  await endGroup(child);
  assert.equal(isAlive(Number(said)), false);
});
