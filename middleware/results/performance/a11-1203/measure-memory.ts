// A11-1203 step 2: what the reporter holds at the end of a run. The real reporter, in a process of its own, with a stand-in runtime that writes made records. Nothing here is a page's text.
//   node results/performance/a11-1203/measure-memory.ts [--sides before=8b054f6f,after=.] [--runs 7] [--cases small-1,sweeps-4]
// A side is a git ref, or "." for the working tree. The first side is what the others are compared with. Linux (peak memory is process.resourceUsage().maxRSS).
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SELF = fileURLToPath(import.meta.url);
const MIDDLEWARE = resolve(SELF, "../../../..");
const TESTS = 1000;
const MB = 1024 * 1024;

/** `records` for each test: 100 small speech records, or one sweep with `items` entries in its lists. */
const SHAPES = { small: { speech: 100, items: 0 }, sweeps: { speech: 0, items: 1500 } } as const;
type Shape = keyof typeof SHAPES;
type Case = { shape: Shape; workers: number };

/** The stand-in: it says it is ready, writes its worker's records, and answers a drain after them, as the runtime does. It is CommonJS, having no extension. */
const STAND_IN = `#!${process.execPath}
const { writeSync } = require("node:fs");
const { createInterface } = require("node:readline");
const { base, workers, tests, speech, items } = JSON.parse(process.env.MEASURE);
// The reporter publishes its workers' marks before it starts a runtime, so each stand-in knows which worker's it is.
const worker = JSON.parse(process.env.ANNOUNCEMENT_EMULATOR_RUN).marks.indexOf(process.argv[process.argv.indexOf("--browser-mark") + 1]);
if (worker < 0) process.exit(1);
const out = (message) => { const line = Buffer.from(JSON.stringify(message) + "\\n"); let at = 0; while (at < line.length) { try { at += writeSync(1, line, at); } catch (e) { if (e.code !== "EAGAIN") throw e; } } };
const record = (rec) => out({ type: "record", rec });
out({ type: "ready", bootMs: 1 });
record({ kind: "start", what: "tree-source", t: base });
record({ kind: "start", what: "devtools", t: base, browser: "149.0.0.0" });
for (let test = worker; test < tests; test += workers) {
  const t = base + Math.floor(test / workers) * 2000 + 10, page = Math.floor(test / workers) + 1, url = "http://made.invalid/page/" + test;
  for (let i = 0; i < speech; i++) record({ kind: "speech", t: t + i, page, cause: "focus", text: "link, Made entry " + test + "-" + i, utterances: ["link", "Made entry " + test + "-" + i], shape: "ROLE + NAME", node: { role: "link", name: "Made entry " + test + "-" + i }, ms: 2, url });
  if (items) {
    const list = (kind) => Array.from({ length: items / 3 }, (_, i) => kind + ", Made " + kind + " " + test + "-" + i);
    record({ kind: "sweep", t, page, trigger: "load", url, lists: { heading: list("heading"), link: list("link"), button: list("button") }, counts: { heading: items / 3, link: items / 3, button: items / 3 }, keys: items, notDelivered: 0, ms: 40 });
  }
}
record({ kind: "flag", t: base + 20, page: 1, flag: "made", detail: "made" });
createInterface({ input: process.stdin }).on("line", (line) => {
  const { cmd, id } = JSON.parse(line);
  if (cmd === "quit") process.exit(0);
  record({ kind: "observe", t: base + 30, page: 1 });
  out({ type: "drained", id, stats: { lostEvents: 0, skippedSweeps: 0 } });
});
`;

type Reporting = { runtimes: { records: unknown[] }[] };

/** One run of one side's reporter, printed as one line of JSON. */
async function child(src: string, { shape, workers }: Case): Promise<void> {
  const directory = mkdtempSync(join(tmpdir(), "a11-1203-run-"));
  try {
    const bundle = join(directory, "bundle"), base = 1_800_000_000_000;
    mkdirSync(join(bundle, "python", "bin"), { recursive: true });
    writeFileSync(join(bundle, "python", "bin", "python3"), STAND_IN, { mode: 0o755 });
    process.env.MEASURE = JSON.stringify({ base, workers, tests: TESTS, ...SHAPES[shape] });
    const { default: Reporter } = await import(join(src, "reporter.ts"));
    const heap = () => { globalThis.gc!(); globalThis.gc!(); return process.memoryUsage().heapUsed; };
    const baseline = heap();
    const reporter = new Reporter({ bundle });
    await reporter.onBegin({ rootDir: directory, workers });
    const expected = TESTS * (SHAPES[shape].speech + (SHAPES[shape].items ? 1 : 0)) + workers * 3;
    const { runtimes } = reporter as unknown as Reporting;
    while (runtimes.reduce((sum, r) => sum + r.records.length, 0) < expected) await new Promise((r) => setTimeout(r, 10));
    const records = heap() - baseline;
    const results = Array.from({ length: TESTS }, (_, i) => {
      const test = { annotations: [] as unknown[], titlePath: () => ["made", "test " + i], parent: { project: () => ({ use: {} }) } };
      const result = { attachments: [] as { body: Buffer }[], startTime: new Date(base + Math.floor(i / workers) * 2000), duration: 900, parallelIndex: i % workers, workerIndex: i % workers, steps: [] };
      reporter.onTestEnd(test, result);
      return { attachments: result.attachments, annotations: test.annotations };
    });
    console.log = () => {};
    const ended = performance.now();
    await reporter.onEnd();
    const endMs = performance.now() - ended;
    const attachments = results.reduce((sum, r) => sum + r.attachments.reduce((n, a) => n + a.body.length, 0), 0);
    if (results.some((r) => r.attachments.length !== 2)) throw new Error("a test has no report");
    const out = join(directory, "test-results", "announcement-emulator");
    const files = readdirSync(out).filter((f) => f.startsWith("records-")).sort();
    const recordsText = files.reduce((sum, f) => sum + statSync(join(out, f)).size, 0);
    const peak = process.resourceUsage().maxRSS * 1024, heapAfter = heap() - baseline;      // both read before the reports are read back, which costs memory of its own
    // What the run reported, but for the times it measured: two sides that differ in one byte of it are not compared.
    const run = JSON.parse(readFileSync(join(out, "run.json"), "utf8"), (key, value) => ["wallMs", "drainMs", "bootMs"].includes(key) ? undefined : value);
    if (run.recordsOutsideAnyTest !== 0) throw new Error("records that belong to no test: the made run is wrong");
    const reports = createHash("sha256").update(JSON.stringify(run));
    for (const r of results) { reports.update(JSON.stringify(r.annotations)); for (const a of r.attachments) reports.update(a.body); }
    for (const f of files) reports.update(readFileSync(join(out, f)));
    process.stdout.write(JSON.stringify({ peak, heapAfter, records, attachments, recordsText, endMs, reports: reports.digest("hex") }) + "\n");
  } finally { rmSync(directory, { recursive: true, force: true }); }
}

type Figure = "peak" | "heapAfter" | "records" | "attachments" | "recordsText" | "endMs";
type Run = Record<Figure, number> & { reports: string };

/** The folder that holds `ref`'s `src`, with what it reads beside it. */
function sourceOf(ref: string, into: string): string {
  if (ref === ".") return join(MIDDLEWARE, "src");
  const at = join(into, ref.replaceAll("/", "_"));
  mkdirSync(at, { recursive: true });
  const tar = execFileSync("git", ["-C", join(MIDDLEWARE, ".."), "archive", ref, "middleware/src", "middleware/package.json", "middleware/pins.json", "middleware/supported-versions.json"], { maxBuffer: 256 * MB });
  execFileSync("tar", ["-x", "-C", at], { input: tar });
  symlinkSync(join(MIDDLEWARE, "node_modules"), join(at, "middleware", "node_modules"));
  return join(at, "middleware", "src");
}

const median = (values: number[]) => { const s = [...values].sort((a, b) => a - b); const m = s.length >> 1; return s.length % 2 ? s[m]! : (s[m - 1]! + s[m]!) / 2; };

/** A 95% bootstrap interval of the change of the median, in percent; seeded, so a table can be made again from its samples. */
function interval(before: number[], after: number[]): [number, number] {
  let seed = 1;
  const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  const draw = (from: number[]) => median(from.map(() => from[Math.floor(random() * from.length)]!));
  const changes = Array.from({ length: 5000 }, () => (draw(after) / draw(before) - 1) * 100).sort((a, b) => a - b);
  return [changes[125]!, changes[4874]!];
}

const signed = (n: number) => (n > 0 ? "+" : "") + n.toFixed(1) + "%";

function compare(sides: [string, string][], cases: string[], runs: number): void {
  const into = mkdtempSync(join(tmpdir(), "a11-1203-sides-"));
  try {
    const sources = sides.map(([name, ref]) => [name, sourceOf(ref, into)] as const);
    for (const label of cases) {
      const samples = new Map<string, Run[]>(sources.map(([name]) => [name, []]));
      for (let i = 0; i < runs; i++) {
        for (const [name, src] of i % 2 ? [...sources].reverse() : sources) {
          const out = execFileSync(process.execPath, ["--expose-gc", SELF, "--child", src, label], { encoding: "utf8" });
          samples.get(name)!.push(JSON.parse(out));
        }
      }
      if (new Set([...samples.values()].flat().map((r) => r.reports)).size !== 1) throw new Error(label + ": the reports are not the same in every run");
      const of = (name: string, key: Figure) => samples.get(name)!.map((r) => r[key]);
      console.log(`\n## ${label} (${runs} runs a side; MB, and ms for the end)\n`);
      console.log("| Side | Peak RSS (min–max) | Change [95%] | Records held | Attachments | records-<i>.json | Heap after | End of run (min–max) | Change [95%] |\n| --- | --- | --- | --- | --- | --- | --- | --- | --- |");
      const first = sources[0]![0];
      for (const [name] of sources) {
        const mb = (key: Figure) => (median(of(name, key)) / MB).toFixed(1);
        const spread = (key: Figure, unit: number) => `${(median(of(name, key)) / unit).toFixed(0)} (${(Math.min(...of(name, key)) / unit).toFixed(0)}–${(Math.max(...of(name, key)) / unit).toFixed(0)})`;
        const change = (key: Figure) => name === first ? "" : `${signed((median(of(name, key)) / median(of(first, key)) - 1) * 100)} [${interval(of(first, key), of(name, key)).map(signed).join(", ")}]`;
        console.log(`| ${name} | ${spread("peak", MB)} | ${change("peak")} | ${mb("records")} | ${mb("attachments")} | ${mb("recordsText")} | ${mb("heapAfter")} | ${spread("endMs", 1)} | ${change("endMs")} |`);
      }
      console.log("\nReports (attachments, annotations, records-<i>.json, run.json but for its times): the same bytes in all " + sources.length * runs + " runs.");
      console.log("\nSamples, peak MB / end ms: " + sources.map(([name]) => name + " " + samples.get(name)!.map((r) => `${(r.peak / MB).toFixed(0)}/${r.endMs.toFixed(0)}`).join(" ")).join("; "));
    }
  } finally { rmSync(into, { recursive: true, force: true }); }
}

const parseCase = (label: string): Case => { const [shape, workers] = label.split("-"); return { shape: shape as Shape, workers: Number(workers) }; };
const option = (name: string, otherwise: string) => { const at = process.argv.indexOf("--" + name); return at === -1 ? otherwise : process.argv[at + 1]!; };

if (process.argv[2] === "--child") await child(process.argv[3]!, parseCase(process.argv[4]!));
else compare(option("sides", "before=8b054f6f,after=.").split(",").map((s) => s.split("=") as [string, string]), option("cases", "small-1,small-4,sweeps-1,sweeps-4").split(","), Number(option("runs", "7")));
