// Reads the JSON report of a run of this suite and checks what the middleware put in it (A11-208's acceptance): every test has the two attachments, every attachment says what it is, and the
// flags are on the tests whose pages have what the flags look for and on none of the others.
//   node check-report.mjs [--expect-unmeasured <build> | --expect-measured <build>] [--expect-shape-rates] [test-results/report.json [test-results/announcement-emulator/run.json]]
// The tree is the DevTools port's on every platform (A11-229: there is no other source), so every test is held to saying so (`treeSource: "devtools"`), and the suite to a page load predicted for most of the tests that load a page, a sweep and
// at least one of the flags it is built to raise. Which flags are raised for a quick test depends on how soon the browser's answer comes: one may be missing, and one a test is not built to raise may appear (counted and
// printed, not a failure). A run that read nothing predicts no page load, and fails.
// --expect-unmeasured <build> holds every test, and the run summary of every worker, to the Chromium <build> the team's Playwright installed and to the sentence "agreement not measured for Chromium <build>": the build
// is not on the supported list (A11-230). --expect-measured <build> holds them to the sentence of a listed build, "agreement measured for Chromium <build> (Playwright ...), devtools: <rate>% of <units> units[ on <pages> held-out pages], <date>[; two NVDA
// readings of the same pages agree on <ceiling>%] (<figure>)": the part in brackets is there when the figure says what it was measured on and what the oracle's own noise puts as the ceiling (A11-234).
// --expect-shape-rates holds every predicted utterance to what the figure says of its shape (A11-234): where the build's figure has the rates of shapes, each utterance carries its shape's rate in the json (`shapeRate`) and in the text
// (`[NAME + ROLE: 86.0% of 57]`, `, low confidence` where the figure marks the shape weak, or `[shape not measured]`); where it has none (a build that is not measured, or a figure from before shapes), no utterance carries one.
// Any other option is refused (exit 2), so that a misspelt one cannot turn a check off, and neither can one that went with the extension (`--expect-no-tree`, `--lower-fidelity`).
import { readFileSync } from "node:fs";
import { basename } from "node:path";

const commandLine = process.argv.slice(2);
const valueOf = (flag) => {
  const at = commandLine.indexOf(flag);
  if (at === -1) return null;
  const [, value] = commandLine.splice(at, 2);
  if (value === undefined || value.startsWith("--")) { console.error(`${flag} needs a value`); process.exit(2); }      // an empty ${{ matrix.chromium }} must not turn the build check off
  return value;
};
const unmeasured = valueOf("--expect-unmeasured"), measured = valueOf("--expect-measured");
const expectShapeRates = commandLine.includes("--expect-shape-rates");
const KNOWN = ["--expect-shape-rates"];
const unknown = commandLine.filter((a) => a.startsWith("--") && !KNOWN.includes(a));
if (unknown.length > 0) { console.error(`unknown option ${unknown.join(", ")}; known: ${KNOWN.join(", ")}, --expect-unmeasured <build>, --expect-measured <build>`); process.exit(2); }
const [reportPath, runPath] = commandLine.filter((a) => !a.startsWith("--"));
const expectedBuild = unmeasured ?? measured;
const report = JSON.parse(readFileSync(reportPath ?? "test-results/report.json", "utf8"));
const EXPECTED = {
  "the toolbar buttons can be reached by keyboard": ["focus-without-name"],
  "the cookie panel opens": ["silent-dialog"],
  "an empty email is refused": ["unheard-error"],
  "an empty email is refused and the field is focused": ["unheard-error"],
};
// What a test must have heard: a part of each wording its pages predict. A test of two contexts has the speech of both (the fixture's page and the one the test opened itself).
const HEARD = { "a context the suite opens itself is announced like the page the fixture gives it": ["Full name", "Add a mug"] };
// Tests that raise no flag and are not held to the flags: the contexts project's. Any other test is, so renaming one cannot silently stop the flag check.
const FLAGLESS = new Set([...Object.keys(HEARD), "a page open while the browser comes up"]);
// A11-742: the dialogs the late-dialog tests open at step 3 (the walk presses three Tabs, then waits for the dialog), as `[scope, event, step, modal]`; `[]` is a test that must report none.
const DIALOGS = {
  "a modal dialog that opens by itself after the third Tab holds the focus": [["page", "opened", 3, true]],
  "a trapped aria-modal dialog that opens after the third Tab cycles Tab inside it": [["page", "opened", 3, true], ["page", "closed", null, true]],
  "a dialog that is not modal opens after the third Tab and takes no focus": [],      // not modal: no event (the ticket's decision of 2026-12-20)
  "an aria-modal element that is no dialog opens after the third Tab": [],      // aria-modal on an element with no dialog role is no dialog (the same decision)
  "a confirm box that opens after the third Tab is dismissed": [["native", "opened", 3, null]],
  "a full-viewport frame from another site takes the focus after the third Tab": [["frame", "opened", 3, true]],      // the overlay, told by the page above it from the frame it cannot read; a frame that can be read may add its own dialog
};
/** The files whose tests end their own tab, or open no page: whether a load of such a test is read is a race (A11-1240), so they are in neither count of the page loads. Every other check holds them as before. A run that read nothing fails all the same (`!loads`). */
const NO_LOAD_FILES = new Set(["a11-1057-copy-limit.spec.ts", "a11-1191-browser-end.spec.ts", "a11-940-memory.spec.ts"]);
// The frame the page above cannot read, named by its title: its overlay is a dialog in a frame at step 3 (the frame's own dialog, where the frame can be read, is a second mark).
const OVERLAYS = { "a full-viewport frame from another site takes the focus after the third Tab": "Sign Up via Text for Offers" };
// A11-742 step 3: what a frame of another site (a target of its own) must have said for the stops inside it, one wording of each of the dialog's two controls
const INSIDE_FRAMES = { "a full-viewport frame from another site takes the focus after the third Tab": ["Join, button", "Phone number, edit"] };
// The dialogs of one test that has a list of its own: the ones opened are the ones wanted, the ones closed are as many, and the text has a line for each page dialog.
function checkDialogs(title, data, body) {
  const problems = [];
  const marks = (data.dialogs ?? []).map((d) => [d.scope, d.event, d.step, d.modal]);
  const closed = marks.filter((m) => m[1] === "closed").length;      // a close's step is that of the Tab it came after: the test closes it by a click, so only that it closed is held
  const opens = marks.filter((m) => m[1] === "opened");
  const wanted = DIALOGS[title].filter((m) => m[1] === "opened");
  const sameMarks = (got, want) => want.every((w) => got.some((g) => JSON.stringify(g) === JSON.stringify(w))) && (got.length === want.length || got.every((g) => g[0] === "frame"));      // more frame marks are allowed: a frame of the page's own site tells of its own dialog too
  if (!sameMarks(opens, wanted)) problems.push(`${title}: the dialogs opened are ${JSON.stringify(opens)}, wanted ${JSON.stringify(wanted)}`);
  if (closed !== DIALOGS[title].filter((m) => m[1] === "closed").length) problems.push(`${title}: ${closed} dialog(s) closed, wanted ${DIALOGS[title].filter((m) => m[1] === "closed").length}`);
  for (const d of data.dialogs ?? []) if (d.scope === "page" && !body.includes(`dialog ${d.event} `)) problems.push(`${title}: the text has no line for a dialog that ${d.event}`);
  return problems;
}

// Each predicted unit of one test carries the rate of its shape, the text carries the same figure, and the two flags of weak confidence agree.
function checkShapeRates(title, data, body) {
  const problems = [];
  let rated = 0, weak = 0;
  const byShape = data.agreement?.measured && data.agreement.shapes;
  for (const u of data.predictedSpeech) {
    if (!byShape) { if (u.shapeRate || u.lowConfidence) problems.push(`${title}: "${u.text}" carries a rate by shape, and the build's figure has none`); continue; }
    const r = u.shapeRate;
    if (!r) { problems.push(`${title}: "${u.text}" carries no rate for its shape`); continue; }
    const note = r.measured ? `${r.shape}: ${(r.agreement * 100).toFixed(1)}% of ${r.units}${r.lowConfidence ? ", low confidence" : ""}` : "shape not measured";
    if (!body.includes(`[${note}]`)) problems.push(`${title}: the text does not carry "[${note}]"`);
    if (Boolean(u.lowConfidence) !== Boolean(r.lowConfidence)) problems.push(`${title}: "${u.text}" is ${r.lowConfidence ? "" : "not "}low confidence in its rate, and ${u.lowConfidence ? "" : "not "}flagged`);
    rated += 1; if (r.lowConfidence) weak += 1;
  }
  return { problems, rated, weak };
}

// A test skipped before it started (its group is for another platform) ran no fixture, so there is no speech to hold it to. One that skips itself has its attachments, and is held as before.
const neverStarted = ({ results }) => results.at(-1).status === "skipped" && results.at(-1).attachments.length === 0;
const all = [];
(function walk(suite) { for (const s of suite.suites ?? []) walk(s); for (const spec of suite.specs ?? []) for (const t of spec.tests) all.push({ title: spec.title, file: basename(spec.file ?? ""), results: t.results }); })({ suites: report.suites });
const tests = all.filter((t) => !neverStarted(t)), notStarted = all.length - tests.length;

let workers = [];
try { workers = JSON.parse(readFileSync(runPath ?? "test-results/announcement-emulator/run.json", "utf8")).workers; } catch { /* no run summary: no worker is held to a build */ }

const problems = [];
let speech = 0, sweeps = 0, flags = 0, loads = 0, expectedFlags = 0, rated = 0, weak = 0;
const extra = [];      // flags a test is not built to raise: a test quicker than the read of a tree loses its last events, and a flag made of what is missing is false. Counted and shown; not a failure.
for (const { title, file, results } of tests) {
  const result = results.at(-1);
  const byName = Object.fromEntries(result.attachments.map((a) => [a.name, a]));
  const text = byName["predicted NVDA speech"], json = byName["predicted-nvda-speech.json"];
  if (!text || !json) { problems.push(`${title}: no predicted-speech attachments`); continue; }
  const body = Buffer.from(text.body, "base64").toString();
  if (!/^PREDICTED NVDA SPEECH: ADVISORY, NOT A READING OF NVDA, NEVER EVIDENCE/.test(body)) problems.push(`${title}: the text does not say it is a prediction`);
  const data = JSON.parse(Buffer.from(json.body, "base64").toString());
  if (!/^predicted NVDA speech: advisory, not a reading of NVDA, never evidence/.test(data.label)) problems.push(`${title}: the json does not say it is a prediction`);
  for (const banned of ["transcript", "structure", "interaction", "focusOrder"]) if (JSON.stringify(data).includes(`"${banned}"`)) problems.push(`${title}: a field is named ${banned}`);
  if (expectedBuild) {
    const line = data.agreement?.line ?? "";
    const wanted = unmeasured ? `agreement not measured for Chromium ${unmeasured}` : null;
    if (wanted && line !== wanted) problems.push(`${title}: the agreement line is "${line}", wanted "${wanted}"`);
    if (measured && !line.startsWith(`agreement measured for Chromium ${measured} (Playwright `)) problems.push(`${title}: the agreement line is "${line}", wanted a measured one for Chromium ${measured}`);
    if (!body.split("\n").includes(line)) problems.push(`${title}: the text does not carry the agreement line`);
  }
  if (expectShapeRates) {
    const checked = checkShapeRates(title, data, body);
    problems.push(...checked.problems); rated += checked.rated; weak += checked.weak;
  }
  if (DIALOGS[title]) problems.push(...checkDialogs(title, data, body));
  if (OVERLAYS[title] && (data.dialogs ?? []).every((d) => !(d.scope === "frame" && d.step === 3 && d.name === OVERLAYS[title]))) problems.push(`${title}: no mark at step 3 for the frame overlay "${OVERLAYS[title]}"`);
  const said = data.predictedSpeech.map((s) => s.text).join(" | ").toLowerCase();
  for (const part of HEARD[title] ?? []) if (!said.includes(part.toLowerCase())) problems.push(`${title}: nothing predicted contains "${part}"`);
  for (const part of INSIDE_FRAMES[title] ?? []) if (!said.includes(part.toLowerCase())) problems.push(`${title}: no stop inside the frame was predicted (nothing contains "${part}")`);
  speech += data.predictedSpeech.length; sweeps += data.sweeps.length; flags += data.flags.length;
  if (data.treeSource !== "devtools") problems.push(`${title}: the output does not say its tree came through the DevTools port (${data.treeSource})`);
  const want = EXPECTED[title] ?? [], got = data.flags.map((f) => f.flag);
  for (const f of got) if (want.includes(f)) expectedFlags += 1; else extra.push(`${title}: ${f}`);
  if (!NO_LOAD_FILES.has(file) && data.predictedSpeech.some((s) => s.cause === "load")) loads += 1;
}
const loading = tests.filter((t) => !NO_LOAD_FILES.has(t.file)).length;
if (!loads || loads < Math.ceil(loading * 0.6)) problems.push(`a page load was predicted for ${loads} of ${loading} tests: fewer than three in five`);
if (tests.some((t) => !FLAGLESS.has(t.title)) && !expectedFlags) problems.push("none of the flags the sample suite is built to raise was raised");
if (!sweeps) problems.push("no sweep was made");
if (expectedBuild) {
  if (workers.length === 0) problems.push("no run summary: cannot say which Chromium the workers ran in");
  workers.forEach((w, i) => { if (w.startup?.chromium !== expectedBuild) problems.push(`worker ${i}: ran in Chromium ${w.startup?.chromium}, wanted ${expectedBuild}`); });
}
console.log(`${tests.length} tests, ${speech} predicted utterances, ${sweeps} sweeps, ${flags} flags; a page load for ${loads} of ${loading} tests, tree through the DevTools port` + (notStarted ? `; ${notStarted} skipped before they started` : "") + (extra.length > 0 ? `; ${extra.length} flag(s) the suite is not built to raise for that test: ${extra.join("; ")}` : "") + (expectedBuild ? `; Chromium ${expectedBuild}, agreement ${unmeasured ? "not measured" : "measured"}` : "") + (expectShapeRates ? `; a rate by shape on ${rated} utterances (${weak} low confidence)` : ""));
if (problems.length > 0) { console.error(problems.join("\n")); process.exit(1); }
