/**
 * The part of two-ways-check.sh that runs `foresay open` as a user of the facade has it installed (A11-1208): a page is read in Playwright's Chromium until its heading is spoken, then Ctrl+C ends the
 * command, which must exit 130. It is run in the project, whose installed packages it resolves.
 */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import { chromium } from "@playwright/test";

const WAIT_MS = 60_000;
writeFileSync("open.html", "<!doctype html><title>Open</title><h1>Hello from the facade</h1>");
const command = join("node_modules", "@a11ign", "foresay", "cli.mjs");
const options = ["--headless", "--jsonl", "--no-sandbox", "--browser", chromium.executablePath()];
const child = spawn(process.execPath, [command, "open", pathToFileURL("open.html").href, ...options], { stdio: ["ignore", "pipe", "inherit"] });
const ended = once(child, "exit");
const late = setTimeout(() => child.kill("SIGKILL"), WAIT_MS);
const heard = [];
for await (const data of child.stdout) hear(String(data));
const [code, signal] = await ended;
clearTimeout(late);
assert.equal(code, 130, `foresay open ended with ${signal ?? code}, having written:\n${heard.join("")}`);
console.log("two-ways: foresay open reads the page and Ctrl+C ends it");

/** Takes `text`, which the command wrote, and presses Ctrl+C the first time the page's heading is among it. */
function hear(text) {
  const wasHeard = isHeard();
  heard.push(text);
  if (!wasHeard && isHeard()) child.kill("SIGINT");
}

function isHeard() {
  return heard.join("").includes("Hello from the facade");
}
