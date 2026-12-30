import { ANNOTATION, ATTACH_JSON, ATTACH_TEXT, LABEL } from "./label.ts";
import type { BundleManifest } from "./bundle.ts";
import type { RuntimeRecord } from "./runtime.ts";
import { percent, shapeRateFor, type Agreement, type ShapeRate } from "./supported.ts";

const TREE_NOTE = "Predicted by Foresay from the accessibility tree the browser's DevTools port gives, with NVDA's own Python. Not what NVDA said, and never evidence of what NVDA says.";

/** The Chromium build a worker's browser named when the runtime reached it (`/json/version`), which is not always the one `browsers.json` names: a team's channel or executablePath may run another. */
export function browserBuild(records: RuntimeRecord[]): string | null {
  const found = records.find((r) => r.kind === "start" && r.what === "devtools" && typeof r.browser === "string");
  return (found?.browser as string | undefined) ?? null;
}

/** The slice of a run one test owns: what happened on its worker's browser while the test ran. */
export interface Window { title: string; start: number; end: number }

/** How long after a test ends its last events may still arrive: the browser tells the runtime about a change some tens of milliseconds after the test's own check of it has passed (measured, docs/playwright-middleware-spike.md). */
export const LAG_MS = 1000;

/**
 * Which test each record belongs to. A test's records are those of the pages it opened, and a page is the test whose window holds the page's first record: a record that arrives after its test
 * ended (the lag above) is still that test's, and not the next one's. A record with no page belongs to no test, but for `lost` and `error` ones, which have a time of their own (an `error` with a page goes with its page, like speech). One with neither a page nor a time belongs to none. Returns the records for each window, and how many belonged to none.
 */
export function assign(records: RuntimeRecord[], windows: Window[]): { byWindow: Map<Window, RuntimeRecord[]>; unassigned: number } {
  const byWindow = new Map<Window, RuntimeRecord[]>(windows.map((w) => [w, []]));
  const first = new Map<number, number>();
  for (const r of records) if (typeof r.page === "number") first.set(r.page, Math.min(first.get(r.page) ?? Infinity, r.t));
  let unassigned = 0;
  for (const r of records) {
    // A `lost` or `error` record with no page has a time of its own, on the same clock as the windows.
    const t = typeof r.page === "number" ? first.get(r.page)! : r.kind === "lost" || r.kind === "error" ? r.t : NaN;
    const owner = windows.filter((w) => t >= w.start && t <= w.end + LAG_MS).sort((a, b) => b.start - a.start)[0];
    if (owner) byWindow.get(owner)!.push(r); else unassigned += 1;
  }
  return { byWindow, unassigned };
}

/** Field names an a11ign evidence record uses (the fleet's capture, `screenreader-worker/src/capture-core.mjs`). A prediction never carries one (ADR 0047, Decision 2). */
export const EVIDENCE_FIELDS = ["transcript", "structure", "interaction", "observed", "media", "formInputs", "diagnostics", "focusOrder", "typedFeedback", "dialogEscape", "screenReader"] as const;

const ms = (t: number, w: Window) => Math.max(0, Math.round(t - w.start));
const seconds = (t: number, w: Window) => `+${(ms(t, w) / 1000).toFixed(2)}s`;

/** Where the element of a focus move was in the trees the runtime had (predictor/off_screen.py `focus_geometry`, agreement mode only), with each tree's time the test's own. `reading` is how the page's reading at NVDA's moment ended, or null where the page sent none; `answeredBy` is what `off screen` was answered from. */
function focusGeometry(found: unknown, w: Window): Record<string, unknown> {
  const { before, after, staysOffScreen, reading, answeredBy } = found as { before: { treeAt: number } | null; after: { treeAt: number } | null; staysOffScreen: boolean; reading?: object | null; answeredBy?: string };
  const side = (tree: { treeAt: number } | null) => { if (!tree) return null; const { treeAt, ...rest } = tree; return { ...rest, treeAtMs: ms(treeAt, w) }; };
  return { before: side(before), after: side(after), staysOffScreen, ...(reading === undefined ? {} : { reading }), ...(answeredBy === undefined ? {} : { answeredBy }) };
}

/** What the runtime read of each document a test opened (predictor/page_events.py, agreement mode only). */
const pageFactsOf = (w: Window, records: RuntimeRecord[]) => records.filter((r) => r.kind === "page-facts").map((r) => {
  const facts: Record<string, unknown> = { atMs: ms(r.t, w), ...r };
  for (const own of ["kind", "t", "page"]) delete facts[own];
  return facts;
});

/** What a run knows about a test's browser that its own records do not say: what is measured of the browser's build, and why the runtime did not reach the end of the run, where it did not. */
export interface RunNote { agreement?: Agreement; runtimeFailure?: string }

/** Events of one test that were not told, for one address and cause. `reasons` are the browser's, for an element it leaves out of the accessibility tree. For focus moves, `byResolution` counts how the runtime's question to the browser ended (`node`, `ignored`, `timeout`, `no-element`, `failed`, `closed`, `none`), and `elements` are at most `MOST_ELEMENTS` of the elements, as `tag#id "name"` (A11-659). */
export interface Loss { cause: string; count: number; byKind: Record<string, number>; atMs: number; byKey?: Record<string, number>; url: unknown; reasons?: string[]; byResolution?: Record<string, number>; elements?: string[] }

const MOST_ELEMENTS = 5;

const LOSS_REASONS: Record<string, string> = {
  "no-tree": "its page was closed or left before it had loaded and its accessibility tree had been read",
  undelivered: "the browser's side had not delivered them when the run ended",
  "no-node": "no accessibility tree of its page held the element that took the focus",
  ignored: "the browser leaves the element that took the focus out of the accessibility tree",
  replaced: "its page's document was replaced (a reload) before the move could be told, and the new document is not where it happened",
  silent: "NVDA said nothing when the focus moved to it",
  "same-node": "the element that took the focus was the one that already had it",
  unanswered: "the browser was too busy to say which element took the focus",
  unheard: "the test pressed the keys, and the page never told Foresay of them",
};
/** The causes that name one focus move that is no stop of the predicted walk: what came after it was told. */
const ONE_MOVE_CAUSES = new Set(["silent", "same-node", "unanswered"]);
const EVENT_NAMES: Record<string, [string, string]> = {
  keydown: ["key", "keys"], focusin: ["focus move", "focus moves"], live: ["live-region change", "live-region changes"], observe: ["dialog or error report", "dialog or error reports"],
};

const distinct = (values: string[]) => [...new Set(values)];

/** The ways one direction of a sweep ends before its kind is listed to the end (q3/sweep.py `sweep_in_direction`). The others are how a whole list ends, or how the fleet's own sweep ends early too. */
const CUT_SHORT_STOPS: Record<string, string> = { deadline: "the sweep's time ran out", error: "a key of the sweep failed" };

/** Kinds a sweep may not have listed to the end, and why. */
export interface CutShort { reason: string; kinds: string[] }

function cutShort(r: RuntimeRecord): CutShort[] {
  const stops = Object.entries((r.stops ?? {}) as Record<string, string[]>);
  return Object.entries(CUT_SHORT_STOPS).flatMap(([stop, reason]) => {
    const kinds = stops.filter(([, ends]) => ends.includes(stop)).map(([kind]) => `${kind}s`);
    return kinds.length ? [{ reason, kinds }] : [];
  });
}

/** Which trees a sweep was made from, and whether it was made again or found next to nothing (predictor/walks.py `describe_tree`, `about_state`, `retried`; A11-606). The sweep's row in the JSON report says all that its record does, a tree's time being the test's own. */
const TREE_FIELDS = ["tree", "fullest", "last"] as const, SWEEP_NOTES = ["trees", "endedBy", "retried", "nearlyEmpty", "late", "noticeAfterMs"] as const;

function treeFields(r: RuntimeRecord, w: Window): Record<string, unknown> {
  const kept = Object.fromEntries(SWEEP_NOTES.filter((field) => r[field] !== undefined).map((field) => [field, r[field]]));
  const trees = TREE_FIELDS.filter((field) => r[field] !== undefined).map((field) => { const { t, ...rest } = r[field] as { t: number }; return [field, { ...rest, atMs: ms(t, w) }]; });
  return { ...Object.fromEntries(trees), ...kept };
}

/** One dialog mark of a test: a page dialog that opened or closed (the `dialogs` record's events, in the fleet's shape), a dialog in a frame (which that shape leaves out), or a native alert, confirm or prompt box. `t` is the page's clock. */
export interface DialogMark { t: number; scope: "page" | "frame" | "native"; event: "opened" | "closed"; step: number | null; name: string | null; modal: boolean | null; role?: string; type?: string; focusMovedIn?: boolean | null; trigger?: string }

/** The dialog marks of one test (dialog_events.py): the shared-shape events of each `dialogs` record, at the page's origin plus the event's `atMs`, and the marks of a frame's dialog and a native box. */
export function dialogMarksIn(records: RuntimeRecord[]): DialogMark[] {
  const marks: DialogMark[] = [];
  for (const r of records.filter((record) => record.kind === "dialogs")) {
    const origin = typeof r.originT === "number" ? r.originT : r.t;
    for (const e of r.events as { event: string; step: number | null; atMs: number; role: string; name: string | null; modal: boolean; focusMovedIn: boolean | null; trigger: string }[]) {
      marks.push({ t: origin + e.atMs, scope: "page", event: e.event === "dialogOpened" ? "opened" : "closed", step: e.step, name: e.name, modal: e.modal, role: e.role, focusMovedIn: e.focusMovedIn, trigger: e.trigger });
    }
  }
  for (const r of records.filter((record) => record.kind === "observe" && record.what === "frame-dialog")) marks.push({ t: r.t, scope: "frame", event: "opened", step: r.step as number | null, name: (r.name as string | null) ?? null, modal: r.modal as boolean, role: r.role as string });
  for (const r of records.filter((record) => record.kind === "observe" && record.what === "native-dialog")) marks.push({ t: r.t, scope: "native", event: "opened", step: r.step as number | null, name: null, modal: null, type: r.type as string });
  return marks.sort((a, b) => a.t - b.t);
}

/** `dialog opened at step 3: Join our list`, `dialog closed before the first Tab: Join`, `native confirm box opened at step 2`; `(in a frame)` for one inside a frame. */
export function dialogLine(m: DialogMark): string {
  const where = m.step === null ? "before the first Tab" : `at step ${m.step}`;
  if (m.scope === "native") return `native ${m.type} box ${m.event} ${where}`;
  return `dialog ${m.event} ${where}: ${m.name ?? "(unnamed)"}${m.scope === "frame" ? " (in a frame)" : ""}`;
}

const oneMore = (counts: Record<string, number> | undefined, name: string): Record<string, number> => ({ ...counts, [name]: (counts?.[name] ?? 0) + 1 });

/** The runtime's `lost` records of one test, one for each event (predictor/lost_events.py `report_lost`), added up by address and cause. */
function lossesIn(w: Window, records: RuntimeRecord[]): Loss[] {
  const losses = new Map<string, Loss>();
  for (const r of records.filter((record) => record.kind === "lost")) {
    const key = JSON.stringify([r.cause, r.url]), kind = r.event as string;
    const loss = losses.get(key) ?? { cause: r.cause as string, count: 0, byKind: {}, atMs: ms(r.t, w), url: r.url };
    loss.count += 1;
    loss.byKind = oneMore(loss.byKind, kind);
    if (typeof r.key === "string") loss.byKey = oneMore(loss.byKey, r.key);      // the lost presses by name (predictor/lost_events.py `lost_key`), which agreement/own_page.py reads
    if (Array.isArray(r.reasons)) loss.reasons = distinct([...(loss.reasons ?? []), ...(r.reasons as string[])]);
    const resolution = typeof r.resolution === "string" ? r.resolution : kind === "focusin" ? "none" : undefined;      // a focus move recorded without one (an old recording, the extension's) is `none`
    if (resolution) loss.byResolution = { ...loss.byResolution, [resolution]: (loss.byResolution?.[resolution] ?? 0) + 1 };
    const element = elementOf(r.element);
    if (element) loss.elements = distinct([...(loss.elements ?? []), element]).slice(0, MOST_ELEMENTS);
    losses.set(key, loss);
  }
  return [...losses.values()];
}

/** A lost focus move's element as a reader writes it: `a#more "Read more"`. */
function elementOf(element: unknown): string | undefined {
  if (typeof element !== "object" || element === null) return undefined;
  const { tag, id, name } = element as { tag?: unknown; id?: unknown; name?: unknown };
  if (typeof tag !== "string") return undefined;
  return `\`${tag}${typeof id === "string" && id ? `#${id}` : ""}${typeof name === "string" && name ? ` "${name}"` : ""}\``;
}

/** What the runtime was doing when it failed (`where` of an `error` record), in words for a reader. */
function failedWhile(where: unknown): string {
  switch (where) {
    case "page": case "page-event": return "handling a page event";
    case "snapshot": return "reading an accessibility tree";
    case "sweeper": return "making a sweep";
    case "swept": return "taking a sweep's results";
    case "idle": return "in a quiet moment";
    case "restart": return "starting again after the browser was replaced";
    case "finish": return "finishing the run";
    default: return `handling ${String(where)}`;
  }
}

/** The runtime's `error` records of one test, in time order: what the predictor raised while it ran (A11-656). */
function errorsIn(w: Window, records: RuntimeRecord[]) {
  return records.filter((r) => r.kind === "error").map((r) => ({ atMs: typeof r.t === "number" ? ms(r.t, w) : 0, where: r.where as string, message: r.message as string, ...(typeof r.url === "string" ? { url: r.url } : {}) }));
}

const errorLine = (e: ReturnType<typeof errorsIn>[number]) =>
  `+${(e.atMs / 1000).toFixed(2)}s  the runtime failed while ${failedWhile(e.where)} (${e.message}): speech for what this test did around then may be missing, and may not be counted among the events not told.`;

export interface Output { text: string; json: Record<string, unknown>; flags: { flag: string; detail: string }[] }

/** How a report says the measured rate of an announcement's shape: `NAME + ROLE: 86.0% of 57`, with `, low confidence` where the list marks the shape weak, or `shape not measured`. */
export const shapeNote = (rate: ShapeRate): string => rate.measured ? `${rate.shape}: ${percent(rate.agreement!)} of ${rate.units}${rate.lowConfidence ? ", low confidence" : ""}` : "shape not measured";

/** The speech records with what the runtime learnt of a stop after it was told: the page took the focus away again (a `focus-left` record, agreement mode only), so NVDA+Tab says the document there. The phrase of the move is kept as `repeatFocusAtMove`. */
function withFocusLeft(records: RuntimeRecord[]): RuntimeRecord[] {
  const key = (page: unknown, t: unknown) => `${page} ${t}`;
  const left = new Map(records.filter((r) => r.kind === "focus-left").map((r) => [key(r.page, r.stopAt), r]));
  return records.filter((r) => r.kind === "speech").map((r) => {
    const later = r.cause === "focus" ? left.get(key(r.page, r.t)) : undefined;
    return later ? { ...r, repeatFocus: later.repeatFocus, repeatFocusShape: later.repeatFocusShape, repeatFocusAtMove: r.repeatFocus } : r;
  });
}

/**
 * The speech records with each focus the walk did not stop at marked `passed-focus`, which the agreement measure does not count as a stop (a `focus-passed` record, agreement mode only): a script passed it on within one Tab press, before the fleet can have asked
 * (predictor/keys.py `passed_focus_moves`). Where the move the focus went on to has the same millisecond (`sameMs`), the last move told at that time is that one, and stays.
 */
function withFocusPassed(records: RuntimeRecord[], speech: RuntimeRecord[]): RuntimeRecord[] {
  const passed = new Set<RuntimeRecord>();
  for (const mark of records.filter((r) => r.kind === "focus-passed")) {
    const told = speech.filter((r) => r.cause === "focus" && r.page === mark.page && r.t === mark.stopAt);
    for (const r of mark.sameMs ? told.slice(0, -1) : told) passed.add(r);
  }
  return speech.map((r) => passed.has(r) ? { ...r, cause: "passed-focus" } : r);
}

/** The output for one test, from the records `assign` gave it. */
export function describe(w: Window, records: RuntimeRecord[], emulator: BundleManifest | null, note: RunNote = {}): Output {
  const mine = [...records].sort((a, b) => a.t - b.t);
  const speech = withFocusPassed(mine, withFocusLeft(mine));
  const sweeps = mine.filter((r) => r.kind === "sweep");
  const flags = mine.filter((r) => r.kind === "flag");
  const predicted = speech.map((r) => {
    const rate = shapeRateFor(note.agreement, r.shape);
    return { atMs: ms(r.t, w), cause: r.cause, text: r.text, utterances: r.utterances, shape: r.shape, ...(rate ? { shapeRate: rate } : {}), ...(rate?.lowConfidence ? { lowConfidence: true } : {}), node: r.node, runtimeMs: r.ms, ...(r.treeAt === undefined ? {} : { treeAtMs: ms(r.treeAt as number, w) }), ...(r.repeatFocus === undefined ? {} : { repeatFocus: r.repeatFocus, repeatFocusShape: r.repeatFocusShape }), ...(r.repeatFocusAtMove === undefined ? {} : { repeatFocusAtMove: r.repeatFocusAtMove }), ...(r.focusGeometry === undefined ? {} : { focusGeometry: focusGeometry(r.focusGeometry, w) }) };
  });
  const sweepRows = sweeps.map((r) => {
    const cut = cutShort(r);
    return { atMs: ms(r.t, w), trigger: r.trigger, url: r.url, lists: r.lists, counts: r.counts, census: r.census, keysSent: r.keys, notDelivered: r.notDelivered, runtimeMs: r.ms, ...treeFields(r, w), ...(cut.length ? { cutShort: cut } : {}), ...(r.readThrough ? { readThrough: r.readThrough } : {}), ...(r.planned ? { planned: r.planned } : {}) };
  });
  const sweepsNotMade = mine.filter((r) => r.kind === "sweep-skipped").map((r) => ({ atMs: ms(r.t, w), trigger: r.trigger, url: r.url, reason: r.reason }));
  const flagRows = flags.map((r) => ({ flag: r.flag as string, atMs: ms(r.t, w), detail: r.detail as string, node: r.node }));
  const lostEvents = lossesIn(w, mine);
  const dialogs = dialogMarksIn(mine).map(({ t, ...rest }) => ({ atMs: ms(t, w), ...rest }));
  const tabDifferences = tabDifferencesIn(mine).map(({ t, nvda, browser }) => ({ atMs: ms(t, w), nvda, browser }));
  const focusFollowed = focusFollowedIn(mine).map(({ t, node }) => ({ atMs: ms(t, w), node }));
  const pageFacts = pageFactsOf(w, mine);
  const runtimeErrors = errorsIn(w, mine);
  const json = {
    label: LABEL, test: w.title, emulator, treeSource: "devtools", ...(note.agreement ? { agreement: note.agreement } : {}),
    notes: [TREE_NOTE],
    predictedSpeech: predicted, sweeps: sweepRows, sweepsNotMade, flags: flagRows, lostEvents,
    ...(dialogs.length ? { dialogs } : {}),
    ...(tabDifferences.length ? { tabDifferences } : {}),
    ...(focusFollowed.length ? { focusFollowed } : {}),
    ...(pageFacts.length ? { pageFacts } : {}),
    ...(runtimeErrors.length ? { runtimeErrors } : {}),
    ...(note.runtimeFailure ? { runtimeFailure: note.runtimeFailure } : {}),
  };
  return { text: textOf(w, mine, emulator, note), json, flags: flagRows.map(({ flag, detail }) => ({ flag, detail })) };
}

function textOf(w: Window, mine: RuntimeRecord[], emulator: BundleManifest | null, note: RunNote): string {
  const lines = [LABEL.toUpperCase(), `test: ${w.title}`];
  if (emulator) lines.push(`emulator: NVDA ${emulator.nvda.release} (${emulator.nvda.commit.slice(0, 8)}), Chromium ${emulator.chromiumTables} mapping tables, bundle ${emulator.name}`);
  if (note.agreement) lines.push(note.agreement.line);
  lines.push("");
  const speech = mine.filter((r) => r.kind === "speech");
  const losses = lossesIn(w, mine);
  const errors = errorsIn(w, mine);
  if (!speech.length) lines.push(losses.length ? "(no speech was predicted for this test: its events were lost, see below)" : errors.length ? "(no speech was predicted for this test: the runtime failed while it ran, see below)" : "(no speech was predicted while this test ran)");
  lines.push(...timelineLines(w, mine, note));
  lines.push(...lossLines(losses));
  if (errors.length) lines.push("", ...errors.map((e) => errorLine(e)));
  if (note.runtimeFailure) lines.push("", `The runtime did not reach the end of the run (${note.runtimeFailure}): events of this test may be missing from the predicted speech, and they were not counted. Sweeps of its pages may be missing too.`);
  for (const r of mine) {
    if (r.kind === "sweep") lines.push("", ...sweepLines(r, w));
    else if (r.kind === "sweep-skipped") lines.push("", notMadeLine(r, w));
  }
  const flags = mine.filter((r) => r.kind === "flag");
  lines.push("", flags.length ? "Flags:" : "Flags: none");
  for (const f of flags) lines.push(`  ${seconds(f.t, w)}  ${f.flag}: ${f.detail}`);
  return `${lines.join("\n")}\n`;
}

/** An element NVDA or the browser put the focus on, as a `tab-differs` record names it (predictor/speaking.py `node_info`). */
interface TabTarget { role: string; name: string | null }

/** The keys at which NVDA's Tab lands on another element than the browser's own Tab did (predictor/tabs.py `tab_override`). A note and no flag: the test's focus is not moved. */
const tabDifferencesIn = (mine: RuntimeRecord[]) => mine.filter((r) => r.kind === "tab-differs") as (RuntimeRecord & { nvda: TabTarget; browser: TabTarget | null })[];

const targetName = ({ role, name }: TabTarget) => `${role} ${name ? `"${name}"` : "(unnamed)"}`;

/** `browser` is null where the browser's own Tab moved no focus (a page that cancels it). */
const tabDifferenceLine = ({ nvda, browser }: { nvda: TabTarget; browser: TabTarget | null }) => `note    NVDA's Tab lands on ${targetName(nvda)}, the browser's own Tab ${browser ? `went to ${targetName(browser)}` : "moved no focus"}. The test's focus was not moved.`;

/** The keys at which the test's focus was moved to where NVDA's Tab goes (the option `followNvdaFocus`, predictor/tabs.py `follow_nvdas_focus`). */
const focusFollowedIn = (mine: RuntimeRecord[]) => mine.filter((r) => r.kind === "focus-followed") as (RuntimeRecord & { node: TabTarget })[];

const focusFollowedLine = (node: TabTarget) => `note    followNvdaFocus: the test's focus was moved to ${targetName(node)}, where NVDA's Tab goes.`;

/** The predicted speech, the dialog marks and the notes of a test, one line each, in the order they happened. */
function timelineLines(w: Window, mine: RuntimeRecord[], note: RunNote): string[] {
  const timeline = [...mine.filter((r) => r.kind === "speech").map((r) => ({ t: r.t, r })), ...dialogMarksIn(mine).map((m) => ({ t: m.t, m })), ...tabDifferencesIn(mine).map((differs) => ({ t: differs.t, differs })), ...focusFollowedIn(mine).map((followed) => ({ t: followed.t, followed }))].sort((a, b) => a.t - b.t);
  return timeline.map((item) => {
    if ("differs" in item) return `${seconds(item.t, w)}  ${tabDifferenceLine(item.differs)}`;
    if ("followed" in item) return `${seconds(item.t, w)}  ${focusFollowedLine(item.followed.node)}`;
    if ("m" in item) return `${seconds(item.t, w)}  ${dialogLine(item.m)}`;
    const rate = shapeRateFor(note.agreement, item.r.shape);
    return `${seconds(item.t, w)}  ${String(item.r.cause).padEnd(6)}  ${item.r.text}${rate ? `  [${shapeNote(rate)}]` : ""}`;
  });
}

/** One line for each cause, over all the addresses it took events from. */
function lossLines(losses: Loss[]): string[] {
  const lines = [...new Set(losses.map((l) => l.cause))].map((cause) => lossLine(cause, losses.filter((l) => l.cause === cause)));
  return lines.length ? ["", ...lines] : [];
}

function lossLine(cause: string, losses: Loss[]): string {
  const count = losses.reduce((sum, l) => sum + l.count, 0);
  const [events, them] = count === 1 ? ["1 event of this test was", "it"] : [`${count} events of this test were`, "them"];
  const reasons = distinct(losses.flatMap((l) => l.reasons ?? []));
  return `${events} not told (${namedKinds(losses)}): ${LOSS_REASONS[cause] ?? cause}${reasons.length ? ` (${reasons.join(", ")})` : ""}${focusFacts(losses)}. ${ONE_MOVE_CAUSES.has(cause) ? `${count === 1 ? "It is" : "They are"} not among the predicted stops.` : `The predicted speech above is missing what came after ${them}.`}`;
}

/** ` (the browser's answer: timeout 2; elements: `a#x "Y"`)` for lost focus moves that say it, else nothing. */
function focusFacts(losses: Loss[]): string {
  const answers = new Map<string, number>();
  for (const [how, n] of losses.flatMap((l) => Object.entries(l.byResolution ?? {}))) if (how !== "none") answers.set(how, (answers.get(how) ?? 0) + n);      // `none` says nothing to a reader: it is in the JSON
  const elements = distinct(losses.flatMap((l) => l.elements ?? [])).slice(0, MOST_ELEMENTS);
  const parts = [...(answers.size ? [`the browser's answer: ${[...answers].map(([how, n]) => `${how} ${n}`).join(", ")}`] : []), ...(elements.length ? [`elements: ${elements.join(", ")}`] : [])];
  return parts.length ? ` (${parts.join("; ")})` : "";
}

/** `3 keys, 1 focus move`. */
function namedKinds(losses: Loss[]): string {
  const kinds = new Map<string, number>();
  for (const [kind, n] of losses.flatMap((l) => Object.entries(l.byKind))) kinds.set(kind, (kinds.get(kind) ?? 0) + n);
  return [...kinds].map(([kind, n]) => `${n} ${(EVENT_NAMES[kind] ?? [kind, kind])[n === 1 ? 0 : 1]}`).join(", ");
}

function notMadeLine(r: RuntimeRecord, w: Window): string {
  return `${seconds(r.t, w)}  sweep (${r.trigger}) ${r.url}: not made: ${r.reason}`;
}

/** The page's tree was a modal dialog and nothing else, as the fleet's NVDA reads it: a sweep lists the dialog, and a reader would otherwise wonder why its lists are short (A11-614). The dialog may have been there from the first read or have opened after the page, within the time the fleet's NVDA takes to read (`noticeAfterMs`, A11-686). */
const DIALOG_ONLY_NOTE = "the page was behind a modal dialog when NVDA would read it: like NVDA, only the dialog is listed";

function dialogOnlyNote(r: RuntimeRecord): string {
  const after = r.noticeAfterMs as number | undefined;
  return after === undefined ? DIALOG_ONLY_NOTE : `${DIALOG_ONLY_NOTE} (it opened ${(after / 1000).toFixed(1)} s after the page)`;
}

function sweepLines(r: RuntimeRecord, w: Window): string[] {
  const lists = r.lists as Record<string, string[]>;
  const out = [`${seconds(r.t, w)}  sweep (${r.trigger}) ${r.url}: ${Object.entries(r.counts as Record<string, number>).filter(([, n]) => n).map(([k, n]) => `${n} ${k}`).join(", ") || "nothing found"}`];
  if (r.nearlyEmpty) out.push(`    almost nothing found on a page whose tree had ${(r.nearlyEmpty as { treeNodes: number }).treeNodes} nodes: this page's lists are not a prediction of it`);
  if (r.trigger === "load" && (r.tree as { dialogOnly?: boolean } | undefined)?.dialogOnly) out.push(`    ${dialogOnlyNote(r)}`);
  if (r.late) out.push(`    the page changed after its load went quiet (it had ${(r.late as { quietNodes: number }).quietNodes} nodes then): this is its load swept again, and the one before it is of the page as it was`);
  for (const [kind, items] of Object.entries(lists)) if (items.length) out.push(`    ${kind}: ${items.join(" | ")}`);
  for (const { reason, kinds } of cutShort(r)) out.push(`    cut short, so these may be incomplete: ${kinds.join(", ")} (${reason})`);
  return out;
}

export const annotationsFor = (flags: Output["flags"]) => flags.map((f) => ({ type: ANNOTATION, description: `${f.flag}: ${f.detail}` }));
export const attachments = (o: Output) => [
  { name: ATTACH_TEXT, contentType: "text/plain", body: Buffer.from(o.text) },
  { name: ATTACH_JSON, contentType: "application/json", body: Buffer.from(JSON.stringify(o.json, null, 2)) },
];

/** Every key anywhere in `value` that is an evidence field name: there must be none. */
export function evidenceFieldsIn(value: unknown, path = ""): string[] {
  if (Array.isArray(value)) return value.flatMap((v, i) => evidenceFieldsIn(v, `${path}[${i}]`));
  if (value && typeof value === "object") {
    return Object.entries(value).flatMap(([k, v]) => [...((EVIDENCE_FIELDS as readonly string[]).includes(k) ? [`${path}.${k}`] : []), ...evidenceFieldsIn(v, `${path}.${k}`)]);
  }
  return [];
}
