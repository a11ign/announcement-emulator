import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { PlaywrightTestConfig } from "@playwright/test";
import type { FullConfig, TestCase, TestResult } from "@playwright/test/reporter";

import { withAnnouncements } from "../../foresay-playwright/src/config.ts";
import AnnouncementsReporter from "../../foresay-playwright/src/reporter.ts";
import { RUN_ENV } from "../../foresay-playwright/src/run.ts";
import { ATTACH_OPTIONS } from "./attach/attach.ts";
import { COMMANDS } from "./commands/index.ts";
import { OPEN_OPTIONS } from "./open/arguments.ts";
import type { Annotated, Attached, Manifest, Said, Scenario, Work } from "./public-surface.types.ts";

/**
 * What a team that uses the package can see of it, held against the files in `public-surface/` (A11-1206). A change of them is then made on purpose, in the file its subject has:
 * `exports.json` (subpaths, exported names, bins, peers), `commands.json` (the commands of `foresay` and their options) and `report.json` (defaults, attachments, report fields).
 */
/** What the file at `path` holds. */
const readJson = (path: string | URL): unknown => JSON.parse(readFileSync(path, "utf8"));
const held = (name: string) => readJson(new URL(`public-surface/${name}`, import.meta.url));
const source = (name: string) => readFileSync(new URL(name, import.meta.url), "utf8");

/** The two packages, by their folders: Foresay, and its add-on for Playwright, which has the reporter, the options and the `test` command (A11-1208). */
const CORE = new URL("../", import.meta.url);
const ADD_ON = new URL("../../foresay-playwright/", import.meta.url);

/** No limit on a split: every part. */
const EVERY = Number.MAX_SAFE_INTEGER;
const entrySource = (target: string) => target.replace(/^\.\/dist\//, "src/").replace(/\.mjs$/, ".ts");
const manifestOf = (folder: URL) => readJson(new URL("package.json", folder)) as Manifest;
/** Each subpath of the package in `folder` that is built, with the source file it is built from. */
const entriesOf = (folder: URL) => Object.entries(manifestOf(folder).exports).flatMap(([subpath, target]) => (typeof target === "string" ? [] : [[subpath, new URL(entrySource(target.default), folder).href] as const]));
const distinct = (values: string[]) => [...new Set(values)].toSorted((a, b) => a.localeCompare(b, "en"));

/** What a project can see of the manifest and the entries of the package in `folder`. */
function surfaceOf(folder: URL) {
  const exported = Object.fromEntries(entriesOf(folder).map(([subpath, entry]) => [subpath, exportedNames(entry)]));
  const { exports: targets, bin: bins, peerDependencies: peers = {}, peerDependenciesMeta: peerNotes = {}, dependencies = {}, engines } = manifestOf(folder);
  return { targets, exports: exported, bins, peers, peerNotes, dependencies, engines };
}

test("each package's subpaths, exported names, bins, dependencies and Node range are the ones held, and the add-on's options", () => {
  const options = found(source(new URL("src/config.types.ts", ADD_ON).href).split("export interface Options {", 2)[1]?.split("\n}", 1)[0] ?? "", /^ {2}(\w+)\?:/gm);
  assert.deepEqual({ ...surfaceOf(CORE), addOn: { ...surfaceOf(ADD_ON), options } }, held("exports.json"));
});

test("what each entry exports when it is run is what was read from its source", async () => {
  const entries = [...entriesOf(CORE), ...entriesOf(ADD_ON)];
  const loaded = await Promise.all(entries.map(async ([, entry]) => await import(entry) as object));
  const values = entries.map(([, entry]) => exportedNames(entry).filter((name) => !name.startsWith("type ")));
  assert.deepEqual(loaded.map((found) => distinct(Object.keys(found))), values);
});

/** The names the entry module `entry` exports, a type's with `type ` before it. */
function exportedNames(entry: string): string[] {
  return distinct(source(entry).split("\n", EVERY).filter((line) => line.startsWith("export ")).flatMap((line) => namesIn(line)));
}

/** The names one `export` statement, `line`, gives. A statement of a form not read here fails, and is not skipped. */
function namesIn(line: string): string[] {
  const listed = /^export (type )?\{([^}]*)\} from /.exec(line);
  if (listed) return (listed[2] ?? "").split(",", EVERY).map((name) => `${listed[1] ?? ""}${name.trim().split(" as ", 2).at(-1) ?? ""}`);
  const declared = /^export (default )?(?:async )?(function|class|const|type|interface) (\w+)/.exec(line);
  assert.ok(declared, `an entry exports something this test cannot read: ${line}`);
  const [, byDefault, form = "", name = ""] = declared;
  if (byDefault) return ["default"];
  const isType = form === "type" || form === "interface";
  return [`${isType ? "type " : ""}${name}`];
}

/** The first group of each match of `pattern` in `text`, each once. */
const found = (text: string, pattern: RegExp) => distinct(Array.from(text.matchAll(pattern), (match) => match[1] ?? ""));

test("the commands of `foresay`, their synopses and the options it reads are the ones held", () => {
  const done = spawnSync(process.execPath, [fileURLToPath(new URL("cli.ts", import.meta.url))], { encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  const testCommandSource = source(new URL("src/commands/test.ts", ADD_ON).href);
  const synopses = done.stdout.split("\n", EVERY).filter((line) => /^ {2}\S/.test(line)).map((line) => line.trim().split(/ {2,}/, 1)[0]);
  assert.deepEqual({ synopses, dispatched: distinct(COMMANDS.map((command) => command.name)), optionsRead: found(testCommandSource, /"(--?[a-z][a-z-]*)=?"/g), openOptions: Object.keys(OPEN_OPTIONS).map((name) => `--${name}`), attachOptions: Object.keys(ATTACH_OPTIONS).map((name) => `--${name}`) }, held("commands.json"));
});

const URL_OF_PAGE = "http://held/";
const speech = { kind: "speech", page: 1, cause: "focus", text: "Buy, button", utterances: ["Buy, button"], shape: ["NAME", "ROLE", "STATE"], node: 7, ms: 1, treeAt: 0, repeatFocus: "Buy, button", repeatFocusShape: "NAME + ROLE", focusGeometry: { before: { treeAt: 0 }, after: null, staysOffScreen: false, reading: null, answeredBy: "tree" } };
const sweep = { kind: "sweep", page: 1, trigger: "load", url: URL_OF_PAGE, lists: { headings: ["Shop"] }, counts: { headings: 1 }, census: {}, keys: 1, notDelivered: 0, ms: 40, tree: { t: 0, dialogOnly: true }, fullest: { t: 0 }, last: { t: 0 }, trees: 1, endedBy: "quiet", retried: false, nearlyEmpty: { treeNodes: 2 }, late: { quietNodes: 1 }, noticeAfterMs: 1, stops: { headings: ["deadline"] }, readThrough: {}, planned: {} };
/** One record of each kind a report reads, with every field it copies. */
const EVERY_RECORD = [
  { kind: "start", what: "devtools", browser: "Chrome/160.0.8195.19", page: 1 },
  speech, { kind: "focus-left", page: 1, repeatFocus: "document", repeatFocusShape: "ROLE" }, sweep, { kind: "sweep-skipped", page: 1, trigger: "asked", url: URL_OF_PAGE, reason: "bound" },
  { kind: "flag", page: 1, flag: "focus-without-name", detail: "a button", node: 7 },
  { kind: "lost", page: 1, url: URL_OF_PAGE, cause: "ignored", event: "focusin", key: "Tab", reasons: ["presentational"], resolution: "none", element: { tag: "a", id: "more", name: "Read more" } },
  { kind: "error", page: 1, where: "snapshot", message: "failed", url: URL_OF_PAGE },
  { kind: "dialogs", page: 1, events: [{ atMs: 0, event: "dialogOpened", step: 1, name: "Join", modal: true, role: "dialog", focusMovedIn: true, trigger: "Tab" }] },
  { kind: "tab-differs", page: 1, nvda: { role: "link", name: "a" }, browser: null },
  { kind: "focus-followed", page: 1, node: { role: "link", name: "a" } },
  { kind: "page-facts", page: 1, language: "en" },
];
const PRESSES = Array.from({ length: 60 }, () => ({ category: "pw:api", title: 'Press "Tab"', params: { key: "Tab" }, steps: [] }));
/** A run that says all it can, one whose browser is not reached, one nearly silent and one whose runtime ends early. */
const SCENARIOS: Scenario[] = [{}, { records: [], steps: [{ category: "pw:api", title: "Create page" }] }, { records: EVERY_RECORD.slice(0, 1), steps: PRESSES }, { isExitingEarly: true }, { records: EVERY_RECORD.slice(0, 1), steps: [{ category: "pw:api", title: 'Type "ab"', params: { text: "ab" }, startTime: new Date(0), steps: [] }] }];

test("the defaults, the attachments and the fields of a report are the ones held", async () => {
  const runs = [];
  for (const scenario of SCENARIOS) runs.push(await runOf(scenario));
  const [full] = runs;
  assert.ok(full);
  assert.deepEqual({
    defaults: { worker: workerDefaults(standInBundle({})), runtimeArguments: full.runtimeArguments },
    attachments: full.attached.map(({ name, contentType }) => [name, contentType]),
    annotationTypes: distinct(runs.flatMap((r) => r.annotations.map((a) => a.type))),
    reportFields: distinct(runs.flatMap((r) => fields(r.json, ""))),
    runFields: distinct(runs.flatMap((r) => fields(r.run, ""))),
  }, held("report.json"));
});

test("the values of a report are the ones held, apart from its times and the measured figures", async () => {
  const runs = [];
  for (const scenario of SCENARIOS) runs.push(await runOf(scenario));
  assert.deepEqual(runs.map(valuesOf), held("report-values.json"));
});

/** The fields of a report that say when something was, which no two runs share. */
const TIME_FIELDS = new Set(["t", "stopAt", "originT", "atMs", "treeAtMs", "wallMs", "drainMs", "treeSourceUpAfterFirstTestStartedMs", "devtoolsAttachedAfterFirstTestStartedMs", "lateByMs"]);
/** The fields of a shape's rate that come from `supported-versions.json`, which a new measurement changes. */
const FIGURE_FIELDS = new Set(["agreement", "units"]);

/**
 * One run's report, value by value, with its times and measured figures named and not spelled: the `attached` files, the `annotations`, `run.json` (`run`) and `records-0.json` (`records`).
 * `public-surface/report-values.json` holds it as the code from before Playwright's files moved out gave it (A11-1208), so a change of it is a change of what a team reads.
 */
function valuesOf({ attached, annotations, run, records }: Awaited<ReturnType<typeof runOf>>): unknown {
  const attachments = attached.map(({ name, contentType, body }) => ({ name, contentType, body: contentType === "application/json" ? JSON.parse(body.toString()) as unknown : body.toString().split("\n", EVERY) }));
  return JSON.parse(JSON.stringify({ attachments, annotations, run, records }, named));
}

/** `value` as it is held, under the field `key`. */
function named(key: string, value: unknown): unknown {
  if (typeof value === "number" && TIME_FIELDS.has(key)) return "<time>";
  if (typeof value === "number" && FIGURE_FIELDS.has(key)) return "<figure>";
  if (typeof value !== "string") return value;
  return value.replaceAll(/\+\d+\.\d\ds/g, "+<time>s").replaceAll(/listening \d+\.\d s after/g, "listening <time> s after").replaceAll(/\d+(?:\.\d+)?% of \d+/g, "<figure>");
}

/** One test run through the reporter, with no option set, over a stand-in runtime that does what `scenario` says. */
async function runOf(scenario: Scenario) {
  const bundle = standInBundle(scenario);
  const project = mkdtempSync(join(tmpdir(), "ae-surface-project-"));
  const attached: Attached[] = [], annotations: Annotated[] = [];
  const result = { startTime: new Date(Date.now() - 500), duration: 60_000, parallelIndex: 0, attachments: attached, steps: scenario.steps ?? [] };
  const reporter = new AnnouncementsReporter({ bundle });
  await onLinux(async () => {
    await reporter.onBegin({ configFile: join(project, "playwright.config.ts"), workers: 1 } as FullConfig);
    reporter.onTestEnd({ titlePath: () => ["held"], annotations } as unknown as TestCase, result as unknown as TestResult);
    await reporter.onEnd();
  });
  const json: unknown = JSON.parse(attached.find((a) => a.contentType === "application/json")?.body.toString() ?? "null");
  const kept = (name: string) => readJson(join(project, "test-results", "announcement-emulator", name));
  return { attached, annotations, json, run: kept("run.json"), records: kept("records-0.json"), runtimeArguments: runtimeArguments(bundle) };
}

/** Runs `work` as on Linux x64, where the stand-in's browser has a measured rate for each shape, with nothing of it in the terminal, and leaves the run it publishes in the environment as it was. */
async function onLinux(work: Work): Promise<void> {
  const { log, error } = console, before = { ...process.env };
  const { platform, arch } = process;
  const silenced = async () => { Object.assign(console, { log: () => {}, error: () => {} }); runningOn("linux", "x64"); await work(); };
  try { await silenced(); } finally { runningOn(platform, arch); putBack({ log, error }, before); }
}

/** Makes `process` say it runs on `platform` and `arch`. */
function runningOn(platform: string, arch: string): void {
  Object.defineProperties(process, { platform: { value: platform, configurable: true }, arch: { value: arch, configurable: true } });
}

/** Puts the terminal of `said` and the published run of `before` back. */
function putBack(said: Said, before: NodeJS.ProcessEnv): void {
  Object.assign(console, said);
  restore(before, RUN_ENV);
}

/** Puts the environment variable `name` back as `before` had it. */
function restore(before: NodeJS.ProcessEnv, name: string): void {
  if (before[name] === undefined) Reflect.deleteProperty(process.env, name); else process.env[name] = before[name];
}

/** A folder in a bundle's layout whose Python is `stand-in-runtime.mjs`, sending `records` and, where `isExitingEarly`, ending before it is asked anything. */
function standInBundle({ records = EVERY_RECORD, isExitingEarly = false }: Scenario): string {
  const bundle = mkdtempSync(join(tmpdir(), "ae-surface-bundle-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  writeFileSync(join(bundle, "scenario.json"), JSON.stringify({ records, isExitingEarly, url: URL_OF_PAGE }));
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ name: "stand-in", nvda: { release: "r", commit: "c" }, chromiumTables: "t" }));
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!${process.execPath}\nimport(${JSON.stringify(new URL("public-surface/stand-in-runtime.mjs", import.meta.url).href)});\n`);
  chmodSync(python, 0o755);
  return bundle;
}

/** What the stand-in in `bundle` was started with, the mark and the temporary folder named and not spelled. */
function runtimeArguments(bundle: string): string[] {
  const given = (readJson(join(bundle, "argv.json")) as string[]).map((argument) => argument.replace(bundle, "<bundle>"));
  const named: Record<string, string> = { "--browser-mark": "<mark>", "--profiles": "<tmp>" };
  return given.map((argument, at) => named[given[at - 1] ?? ""] ?? argument);
}

/** What `withAnnouncements` with no option gives a worker of a config with no project, whose runtime is `bundle`. */
function workerDefaults(bundle: string) {
  const set = { ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, TEST_PARALLEL_INDEX: "0", [RUN_ENV]: JSON.stringify({ bundle, dir: bundle, marks: ["<mark>"], verify: false, sweeps: true }) };
  const before = { ...process.env };
  Object.assign(process.env, set);
  const added = attachedTo({});
  for (const name of Object.keys(set)) restore(before, name);
  return added;
}

/** The names of the reporter's options and the `use` that `withAnnouncements` adds to `config`. */
function attachedTo(config: object) {
  const { reporter, use } = withAnnouncements<PlaywrightTestConfig>(config);
  return { reporterOptions: Object.keys((reporter as [string, object][])[0]?.[1] ?? {}), use };
}

/** Every field of `value`, by its path under `path`; the items of a list share `[]`. */
function fields(value: unknown, path: string): string[] {
  if (Array.isArray(value)) return distinct(value.flatMap((item) => fields(item, `${path}[]`)));
  if (!value || typeof value !== "object") return [];
  return distinct(Object.entries(value).flatMap(([key, inner]) => {
    const own = path ? `${path}.${key}` : key;
    return [own, ...fields(inner, own)];
  }));
}
