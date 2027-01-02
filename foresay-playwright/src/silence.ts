import type { Heard, RuntimeRecord } from "@a11ign/foresay/integration";
import { ANNOTATION } from "@a11ign/foresay/integration";

import { LAG_MS } from "./format.ts";
import type { Output, Window } from "./format.types.ts";
import type { Found, HeardElsewhereTest, Judgement, NearlySilent, ReachedAPageOptions, StepLike, Typing, WithKey, WithText } from "./silence.types.ts";

/** At least this many presses with none heard, or `MANY_PRESSES` with fewer than half heard: the page's events did not reach the runtime. */
const SOME_PRESSES = 3;
const MANY_PRESSES = 10;
/** At least this many focus moves heard, and fewer than `TOLD_SHARE` of them told or lost: the runtime heard the page and told almost none of it. */
const MANY_FOCUS_MOVES = 10;
const TOLD_SHARE = 0.2;

/** `Press "Tab"` (Playwright 1.65 and 1.66, for `keyboard.press` and `locator.press`), and the older `keyboard.press(Tab)`. `Type`, `Key down` and `Key up` are not presses, so the count is a lower bound. */
const PRESS_TITLE = /^(?:Press\b|(?:keyboard|locator|page|frameLocator)\.press\()/;

/** The keys whose presses are compared by name: ones that type nothing, so a test presses them with `press`. A character can come from `type`, `fill` or a key code, and no loss of one is claimed. */
const NAMED_KEYS = /^(?:Tab|Enter|Escape|Home|End|PageUp|PageDown|Arrow(?:Up|Down|Left|Right)|F(?:[1-9]|1[0-2]))$/;
/** A step's key where Playwright gives no `params.key`. */
const PRESS_KEY = /^(?:Press "(.+)"$|(?:keyboard|locator|page|frameLocator)\.press\(([^)]+)\))/;
/** The modifiers in the order the runtime names them (predictor/lost_events.py `MODIFIERS`). */
const MODIFIERS = ["Control", "Alt", "Meta", "Shift"];

/** How often a test pressed each named key. */
export const namedPresses = (steps: readonly StepLike[] | undefined): Record<string, number> => added(pressedNames(steps).map((name) => ({ [name]: 1 })));

/** The names of the named keys a test pressed, one for each press, by its Playwright steps. A press that failed is not counted: it may have sent no key. */
function pressedNames(steps: readonly StepLike[] | undefined): string[] {
  return (steps ?? []).flatMap((step) => {
    const key = pressedKey(step);
    if (key === null) return pressedNames(step.steps);
    const name = step.error ? null : namedPress(key);
    return name ? [name] : [];
  });
}

/** The key the press step `step` names, as the test wrote it, or null where it is no press. */
function pressedKey(step: StepLike): string | null {
  const written = typeof step.title === "string" && !isTeamTitled(step) ? PRESS_KEY.exec(step.title) : null;
  if (!written) return null;
  const given = (step.params as WithKey | undefined)?.key;
  return typeof given === "string" ? given : written[1] ?? written[2]!;
}

/** The runtime's name (`lost_key`) of a key as a test writes it (`Shift+Control+Home` is `Control+Shift+Home`), or null where it is not compared. */
function namedPress(written: string): string | null {
  const parts = written.split("+");
  const key = parts.pop()!;
  if (!NAMED_KEYS.test(key)) return null;
  const held = new Set(parts.map((part) => part === "ControlOrMeta" ? (process.platform === "darwin" ? "Meta" : "Control") : part));
  return [...MODIFIERS.filter((modifier) => held.has(modifier)), key].join("+");
}

/** A key's name without its modifiers. */
const baseOf = (name: string) => name.slice(name.lastIndexOf("+") + 1);

const added = (counts: readonly Readonly<Record<string, number>>[]): Record<string, number> => {
  const sum: Record<string, number> = {};
  for (const [name, n] of counts.flatMap((each) => Object.entries(each))) sum[name] = (sum[name] ?? 0) + n;
  return sum;
};

/** The sum of each key's counts whatever modifiers it had. */
const byBase = (counts: Readonly<Record<string, number>>) => added(Object.entries(counts).map(([name, n]) => ({ [baseOf(name)]: n })));

/** `heard`, where every entry says its keys by name. A runtime of before gives no `byKey`, and no claim can be made of what it did not hear. */
const namedIn = (heard: readonly Heard[]) => heard.every((h) => h.byKey) ? heard.map((h) => h.byKey!) : null;

/**
 * The keys (without their modifiers) of which a worker heard more somewhere than was pressed there: by a test beyond its own presses, or for no test at all (a page whose first time is in no window). Such a page is
 * shared by tests, or its keys went to another test's window, so of that key no test can be said to be the one that lost it. `character` is the runtime's name for any key that types.
 */
export function heardElsewhere(tests: readonly HeardElsewhereTest[], heard: readonly Heard[] | undefined): Set<string> {
  const all = heard && namedIn(heard);
  if (!all) return new Set();
  const owned = assignHeard(heard, tests.map((t) => t.window));
  const unowned = byBase(added(all));
  const elsewhere = new Set<string>();
  for (const { window, steps } of tests) {
    const pressed: Record<string, number> = { ...byBase(namedPresses(steps)), character: mostCharacters(steps) };
    for (const [base, n] of Object.entries(byBase(added(namedIn(owned.get(window)!)!)))) {
      unowned[base]! -= n;
      if (n > (pressed[base] ?? 0)) elsewhere.add(base);
    }
  }
  for (const [base, n] of Object.entries(unowned)) if (n > 0) elsewhere.add(base);
  return elsewhere;
}

/** The named keys one test lost on their way to Foresay: what it pressed and its own pages did not tell, of the keys that were not heard elsewhere. */
export function unheardOf({ window, steps, heard, workerRecords, runtimeFailed }: Judgement, elsewhere: ReadonlySet<string>): Record<string, number> {
  const mine = heard && namedIn(heard);
  if (runtimeFailed || !mine || !reachedAPage({ window, heard: heard!, workerRecords })) return {};
  return Object.fromEntries(Object.entries(shortOf(namedPresses(steps), added(mine))).filter(([name]) => !elsewhere.has(baseOf(name))));
}

/**
 * The presses of each named key that were pressed and not heard. No more of a key than is short of it whatever its modifiers: a modifier the test held down (`keyboard.down`) is in the name that was heard and not in
 * the one that was pressed.
 */
function shortOf(pressed: Readonly<Record<string, number>>, heard: Readonly<Record<string, number>>): Record<string, number> {
  const heardOfBase = byBase(heard);
  const left = Object.fromEntries(Object.entries(byBase(pressed)).map(([base, n]) => [base, n - (heardOfBase[base] ?? 0)]));
  const short: Record<string, number> = {};
  for (const [name, n] of Object.entries(pressed)) {
    const base = baseOf(name), lost = Math.min(n - (heard[name] ?? 0), left[base]!);      // `left` has every base that was pressed
    if (lost <= 0) continue;
    short[name] = lost;
    left[base]! -= lost;
  }
  return short;
}

/** One `lost` record, as the runtime's own (predictor/lost_events.py), for each press that never came to Foresay. Dated `t`, the test's end, which is when it is known. */
export const unheardRecords = (byKey: Readonly<Record<string, number>>, t: number, url: unknown): RuntimeRecord[] =>
  Object.entries(byKey).flatMap(([key, n]) => Array.from({ length: n }, () => ({ kind: "lost", t, url, event: "keydown", cause: "unheard", key })));

/** Whether the runtime reached a page during the test: without that, nothing is said of what was not heard. */
function reachedAPage({ window, heard, workerRecords }: Pick<Judgement, "window" | "workerRecords"> & ReachedAPageOptions): boolean {
  // a record of another page that came within the lag is no sign that a page of this test reached the runtime
  return heard.length > 0 || workerRecords.some((r) => r.kind === "start" && r.what === "devtools" && r.t >= window.start && r.t <= window.end + LAG_MS);
}

/** The entries of `heard` that each window owns, by the rule `assign` gives a page: the window that holds the page's first time, with the lag after it. An entry with no time belongs to none. */
export function assignHeard(heard: readonly Heard[], windows: readonly Window[]): Map<Window, Heard[]> {
  const byWindow = new Map<Window, Heard[]>(windows.map((w) => [w, []]));
  for (const entry of heard) {
    const t = entry.t;
    if (typeof t !== "number") continue;
    const owner = windows.filter((w) => t >= w.start && t <= w.end + LAG_MS).sort((a, b) => b.start - a.start)[0];
    if (owner) byWindow.get(owner)!.push(entry);
  }
  return byWindow;
}

/**
 * Whether a test's prediction is nearly silent: the test pressed keys that the runtime did not hear (`unheard`), it typed and no character was heard (`untyped`), or the runtime heard the page's focus moves and told almost none of them (`untold`; a move
 * that is in `lostEvents` is told as lost). The page's own counts cannot vouch for themselves, since a deaf page counts nothing, so the presses come from Playwright's steps.
 * A page that keeps the focus in one place on purpose raises neither: its keys are heard, and it reports no focus moves.
 * `charactersElsewhere` leaves `untyped` unsaid.
 * A test is judged only when the runtime reached a page during it, said how much it heard, and did not fail; otherwise nothing is said, as before.
 */
export function judge({ window, steps, records, heard, workerRecords, runtimeFailed, charactersElsewhere }: Judgement): NearlySilent | null {
  if (runtimeFailed || heard === undefined || !reachedAPage({ window, heard, workerRecords })) return null;
  const pressed = keysPressed(steps);
  const keysHeard = heard.reduce((sum, h) => sum + h.keys, 0);
  const focusMovesHeard = heard.reduce((sum, h) => sum + h.focusMoves, 0);
  const told = records.filter((r) => r.kind === "speech" && r.cause === "focus").length;
  const lost = records.filter((r) => r.kind === "lost" && r.event === "focusin").length;
  const found = { keysPressed: pressed, keysHeard, focusMovesHeard, focusMovesPredicted: told };
  if ((pressed >= SOME_PRESSES && keysHeard === 0) || (pressed >= MANY_PRESSES && keysHeard < pressed / 2)) return { cause: "unheard", ...found };
  const isUntold = focusMovesHeard >= MANY_FOCUS_MOVES && told + lost < TOLD_SHARE * focusMovesHeard;
  return isUntold ? { cause: "untold", ...found } : lostTyping({ steps, heard, isElsewhere: charactersElsewhere }, found);
}

/** The `untyped` of a test, with what else was `found` of it, where it typed and no character was heard on its pages; null where that cannot be claimed of `steps`: by a runtime that names no key of what was `heard`, or where characters were heard that no test can be said to have typed (`isElsewhere`). */
function lostTyping({ steps, heard, isElsewhere }: Typing, found: Found): NearlySilent | null {
  const isNoneHeard = !isElsewhere && heard.every((h) => h.byKey && !h.byKey.character);
  const typed = isNoneHeard ? charactersTyped(steps) : 0;
  return typed > 0 ? { cause: "untyped", ...found, charactersTyped: typed } : null;
}

/** `Type "Ada"` (`keyboard.type`, `locator.pressSequentially`), and the older forms. */
const TYPE_TITLE = /^(?:Type\b|(?:keyboard|locator|page|frameLocator)\.(?:type|pressSequentially)\()/;
/** `Key down "a"` (`keyboard.down`), and the older form. */
const KEY_DOWN_TITLE = /^(?:Key down "(.+)"$|keyboard\.down\(([^)]+)\))/;
/** Playwright keeps this many characters of a longer text in a step, and ends it with `…`. */
const TEXT_KEPT = 200;
/** A character that `type` sends as a key; any other (an accented letter, an emoji) it inserts with no key, and a line end is `Enter`. */
const SENT_AS_A_KEY = /[ -~]/g;

/** How many characters a test typed as keys, by its Playwright `steps`: of a text Playwright cut short, those it kept. */
function charactersTyped(steps: readonly StepLike[] = []): number {
  let count = 0;
  for (const step of steps) count += isTyping(step) ? keysOfTyping(step) : charactersTyped(step.steps);
  return count;
}

/** Whether the team titled `step`, as it does a `test.step` and an `expect` with a message: its title is then no call's. */
const isTeamTitled = (step: StepLike) => step.category === "expect" || step.category === "test.step";

/** Whether `step` is a call that types. */
const isTyping = (step: StepLike) => !isTeamTitled(step) && TYPE_TITLE.test(step.title ?? "");

/** What a typing step's title says was typed: `("Ada")` of the older form, `"Ada"` of the newer. */
const TYPED_IN_TITLE = /\("?(.*?)"?\)$|"(.*)"$/;

/** How many characters the typing step `step` sent as keys. One that failed is not counted: it may have sent none. */
function keysOfTyping(step: StepLike): number {
  if (step.error) return 0;
  const given = (step.params as WithText | undefined)?.text;
  const written = TYPED_IN_TITLE.exec(step.title ?? "")?.slice(1).find(Boolean) ?? "";
  return (typeof given === "string" ? given : written).match(SENT_AS_A_KEY)?.length ?? 0;
}

/**
 * The most keys that type that a test can have sent by its Playwright `steps`, which is how the runtime counts them all together (`character`): what it typed, and each press or key down of a key that is not one it names
 * (`press("a")`, `press("Space")`). There is no most where Playwright cut a typed text short.
 */
function mostCharacters(steps: readonly StepLike[] = []): number {
  let most = 0;
  for (const step of steps) most += isTyping(step) ? mostOfTyping(step) : mostOfKey(step);
  return most;
}

/** The most keys that type of the typing step `step`. */
function mostOfTyping(step: StepLike): number {
  const given = (step.params as WithText | undefined)?.text;
  return typeof given === "string" && given.length > TEXT_KEPT ? Infinity : keysOfTyping(step);
}

/** The most keys that type of `step`: 1 for a press or key down of a key that types, and of any other step those inside it. */
function mostOfKey(step: StepLike): number {
  const key = pressedKey(step) ?? keyPutDown(step);
  if (key === null) return mostCharacters(step.steps);
  const base = String(key.split(/(?<=.)\+/).at(-1));
  return Number(!step.error && !NAMED_KEYS.test(base) && !MODIFIERS.includes(base));
}

/** The key the `keyboard.down` step `step` names, or null where it is none. */
function keyPutDown(step: StepLike): string | null {
  const written = KEY_DOWN_TITLE.exec(step.title ?? "");
  return written ? written[1] ?? written[2] ?? null : null;
}

/**
 * How many keys a test pressed, from its Playwright steps and not from anything the page or the runtime kept: those are what is lost when the page's events are. A press with steps inside it is counted once, and
 * the steps inside a step that is no press (a `test.step`, a helper's) are counted. A step is a press by its title; its `params.key`, where Playwright gives one, is a string.
 */
export function keysPressed(steps: readonly StepLike[] | undefined): number {
  let count = 0;
  for (const step of steps ?? []) {
    const key = (step.params as WithKey | undefined)?.key;
    if (typeof step.title === "string" && !isTeamTitled(step) && PRESS_TITLE.test(step.title) && (key === undefined || typeof key === "string")) count += 1;
    else count += keysPressed(step.steps);
  }
  return count;
}

const count = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

export const withNearlySilent = (output: Output, w: Window, n: NearlySilent): Output => withWarning(output, w, nearlySilentMessage(n), { nearlySilent: n });

/** A test's output with a warning of Foresay's own: a line directly under `test:`, so that it is read first, and `field` in the JSON. The test's result is not changed: Foresay is advisory, and a fault of its own is not the page's. */
export function withWarning(output: Output, w: Window, message: string, field: Record<string, unknown>): Output {
  const head = `test: ${w.title}\n`;
  const at = output.text.indexOf(head);
  const after = at === -1 ? 0 : at + head.length;
  return { ...output, text: `${output.text.slice(0, after)}WARNING: ${message}\n${output.text.slice(after)}`, json: { ...output.json, ...field } };
}

/** What a reader is told, in the text, the annotation and the terminal: what is missing and what to do, and not that the page has nothing to announce. */
export function nearlySilentMessage(n: NearlySilent): string {
  if (n.cause === "untyped") return `typed speech is missing here. The test typed ${count(n.charactersTyped ?? 0, "character", "characters")}${(n.charactersTyped ?? 0) >= TEXT_KEPT ? " or more" : ""} and Foresay heard none of them, so what NVDA would say as they are typed is not predicted. Do not read this as a field that says nothing; run the test again.`;
  const middle = n.cause === "unheard"
    ? `The test pressed ${count(n.keysPressed, "key", "keys")} and Foresay heard ${n.keysHeard} of them`
    : `The page reported ${count(n.focusMovesHeard, "focus move", "focus moves")} and Foresay predicted speech for ${n.focusMovesPredicted} of them`;
  return `this prediction is nearly silent. ${middle}, so what NVDA would say is mostly missing here. Do not read this as a page with nothing to announce; run the test again.`;
}

/** The annotation of a nearly silent test: of the type the flags have, and not counted among them, which are about the page and not about Foresay. */
export const nearlySilentAnnotation = (n: NearlySilent) => ({ type: ANNOTATION, description: `nearly-silent: ${nearlySilentMessage(n)}` });
