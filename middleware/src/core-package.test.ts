import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { Command, Consumer, PackedManifest } from "./core-package.test.types.ts";

const PACKAGE = fileURLToPath(new URL("..", import.meta.url));

/** What is built and packed, copied so that the build does not write over the `dist` other tests read. */
const SOURCES = ["package.json", "rslib.config.ts", "tsconfig.json", "tsconfig.build.json", "src", "pins.json", "supported-versions.json", "README.md", "LICENSE", "NOTICE"];

/** What the consumer's compiler reads: every export of the root, used as a program would. */
const TYPED = `import { EVENT_SCHEMA_VERSION, foresay, ForesayError, parseEvent } from "@a11ign/foresay";
import type { DrainResult, ExpectedSession, Session, SessionEvent } from "@a11ign/foresay";
import { doctor, evidenceFieldsIn, FLEET_VIEWPORT } from "@a11ign/foresay/integration";
import type { ProjectCheck, RuntimeRecord } from "@a11ign/foresay/integration";

export const integration = (project: ProjectCheck, record: RuntimeRecord): [number, number, string] => [doctor({}, project), FLEET_VIEWPORT.width, evidenceFieldsIn(record).join() + record.kind];

export async function run(): Promise<[DrainResult, string[], SessionEvent, number, ForesayError | null]> {
  const session: Session = await foresay.launch({ headless: true });
  session.on("speech", (event) => { const text: string = event.text; process.stdout.write(text); });
  const observing: ExpectedSession = await foresay.expectBrowser();
  return [await session.drain(), observing.launchArgs, parseEvent("{}"), EVENT_SCHEMA_VERSION, null];
}
`;

const COMPILER = { strict: true, noEmit: true, skipLibCheck: false, module: "nodenext", target: "es2023", types: ["node"], typeRoots: [join(PACKAGE, "node_modules", "@types")] };

const RUN = `import { foresay } from "@a11ign/foresay";
await import("@a11ign/foresay/integration");
const session = await foresay.launch(JSON.parse(process.argv[2]));
const { complete } = await session.drain();
await session.close();
console.log(JSON.stringify({ complete, status: session.history().at(-1).status }));
`;

/** A project outside the workspace with the packed package installed as npm installs it by default: it asks for no Playwright, not even as a peer. */
function installed(): Consumer {
  const build = mkdtempSync(join(tmpdir(), "ae-core-build-")), folder = mkdtempSync(join(tmpdir(), "ae-core-consumer-"));
  for (const name of SOURCES) cpSync(join(PACKAGE, name), join(build, name), { recursive: true });
  symlinkSync(join(PACKAGE, "node_modules"), join(build, "node_modules"));
  ran({ command: "npm", args: ["pack", "--pack-destination", folder], folder: build });
  const tarball = readdirSync(folder).find((name) => name.endsWith(".tgz"));
  assert.ok(tarball, "nothing was packed");
  writeFileSync(join(folder, "package.json"), JSON.stringify({ name: "consumer", private: true, type: "module" }));
  ran({ command: "npm", args: ["install", "--offline", "--no-audit", "--no-fund", join(folder, tarball)], folder });
  return { folder };
}

/** What `command` prints, run with the arguments `given` in `folder`; a failure fails the test with what it said. */
function ran({ command, args: given, folder }: Command): string {
  const done = spawnSync(command, given, { cwd: folder, encoding: "utf8", env: { ...process.env, npm_config_cache: join(folder, ".npm-cache") } });
  assert.equal(done.status, 0, `${command} ${given.join(" ")}\n${done.stdout}\n${done.stderr}`);
  return done.stdout;
}

/** The options of a launch with a stand-in runtime and browser made in `folder`, as `session/session.test.ts` makes them, for a program that runs from anywhere. */
function standIns(folder: string): string {
  const bundle = join(folder, "bundle"), chromium = join(folder, "chromium");
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  for (const behaviour of [join(bundle, "behaviour.json"), join(folder, "behaviour.json")]) writeFileSync(behaviour, "{}");
  writeFileSync(join(bundle, "bundle.json"), "{}");
  for (const [path, script] of [[join(bundle, "python", "bin", "python3"), "stand-in-engine.mjs"], [chromium, "stand-in-browser.mjs"]] as const) {
    writeFileSync(path, `#!${process.execPath}\nimport(${JSON.stringify(new URL(`session/${script}`, import.meta.url).href)});\n`);
    chmodSync(path, 0o755);
  }
  return JSON.stringify({ bundle, executablePath: chromium, headless: true });
}

test("the packed core is installed, type-checked and run with no Playwright", () => {
  const { folder } = installed();
  assert.deepEqual(readdirSync(join(folder, "node_modules")).filter((name) => !name.startsWith(".")), ["@a11ign"]);
  assert.deepEqual(readdirSync(join(folder, "node_modules", "@a11ign")), ["foresay"]);
  const { peerDependencies } = JSON.parse(readFileSync(join(folder, "node_modules", "@a11ign", "foresay", "package.json"), "utf8")) as PackedManifest;
  assert.equal(peerDependencies, undefined);
  writeFileSync(join(folder, "consumer.ts"), TYPED);
  writeFileSync(join(folder, "tsconfig.json"), JSON.stringify({ compilerOptions: COMPILER, files: ["consumer.ts"] }));
  ran({ command: join(PACKAGE, "node_modules", ".bin", "tsc"), args: ["-p", "."], folder });
  writeFileSync(join(folder, "run.mjs"), RUN);
  const said = ran({ command: process.execPath, args: ["run.mjs", standIns(folder)], folder });
  assert.deepEqual(JSON.parse(said), { complete: true, status: "closed" });
  onlyTheServerNamesTheMcpSdk(folder, standIns(folder));
});

/** The MCP SDK is bundled in one chunk, which neither the root nor another command loads: with that chunk broken, the script of `folder`, given its `options`, and the command line still run, and `mcp` does not. */
function onlyTheServerNamesTheMcpSdk(folder: string, options: string): void {
  const built = join(folder, "node_modules", "@a11ign", "foresay", "dist");
  const naming = readdirSync(built).filter((name) => name.endsWith(".mjs") && readFileSync(join(built, name), "utf8").includes("modelcontextprotocol"));
  assert.deepEqual(naming, ["serve.mjs"]);
  writeFileSync(join(built, "serve.mjs"), "throw new Error('the server was loaded');\n");
  ran({ command: process.execPath, args: ["run.mjs", options], folder });
  ran({ command: process.execPath, args: [join(built, "cli.mjs")], folder });
  const server = spawnSync(process.execPath, [join(built, "cli.mjs"), "mcp"], { cwd: folder, encoding: "utf8" });
  assert.match(server.stderr, /the server was loaded/);
}
