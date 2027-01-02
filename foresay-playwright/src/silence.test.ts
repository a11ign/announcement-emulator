import assert from "node:assert/strict";
import { test } from "node:test";

import type { Heard, RuntimeRecord } from "@a11ign/foresay/integration";
import { ANNOTATION } from "@a11ign/foresay/integration";

import type { Output, Window } from "./format.types.ts";
import { assignHeard, heardElsewhere, judge, keysPressed, namedPresses, nearlySilentAnnotation, nearlySilentMessage, unheardOf, unheardRecords, withNearlySilent } from "./silence.ts";
import type { Judgement, StepLike } from "./silence.types.ts";

const window: Window = { title: "walk > page", start: 1000, end: 61_000 };
const press = (key: string): StepLike => ({ category: "pw:api", title: `Press "${key}"`, params: { key } });
const presses = (n: number): StepLike[] => Array.from({ length: n }, () => press("Tab"));
const heard = (keys: number, focusMoves: number, t = 1200): Heard => ({ page: 1, t, url: "http://x/", keys, focusMoves });
const focusSpeech = (n: number): RuntimeRecord[] => Array.from({ length: n }, (_, i) => ({ kind: "speech", t: 2000 + i, cause: "focus" }));
const lostFocus = (n: number): RuntimeRecord[] => Array.from({ length: n }, (_, i) => ({ kind: "lost", t: 2000 + i, event: "focusin", cause: "no-node" }));
const reached: RuntimeRecord[] = [{ kind: "start", what: "devtools", t: 1100 }];
const judged = (over: Partial<Judgement>) => judge({ window, steps: presses(162), records: [], heard: [heard(0, 0)], workerRecords: reached, runtimeFailed: false, ...over });

test("162 keys pressed and none heard is unheard", () => {
  assert.deepEqual(judged({}), { cause: "unheard", keysPressed: 162, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 });
});

test("a test that pressed 3 keys and heard none is unheard, and 2 is too few to say", () => {
  assert.equal(judged({ steps: presses(3) })?.cause, "unheard");
  assert.equal(judged({ steps: presses(2) }), null);
});

test("10 or more presses with fewer than half heard is unheard, and half or more is not", () => {
  assert.equal(judged({ steps: presses(10), heard: [heard(4, 0)] })?.cause, "unheard");
  assert.equal(judged({ steps: presses(10), heard: [heard(5, 0)] }), null);
  assert.equal(judged({ steps: presses(9), heard: [heard(1, 0)] }), null);
});

test("a page that left for another site, with 124 of 162 keys heard, is not nearly silent", () => {
  assert.equal(judged({ heard: [heard(124, 0)] }), null);
});

test("160 focus moves heard and 2 told is untold", () => {
  assert.deepEqual(judged({ heard: [heard(168, 160)], steps: presses(162), records: focusSpeech(2) }), { cause: "untold", keysPressed: 162, keysHeard: 168, focusMovesHeard: 160, focusMovesPredicted: 2 });
});

test("the same with 150 focus moves in lostEvents is neither: they are told as lost", () => {
  assert.equal(judged({ heard: [heard(168, 160)], records: [...focusSpeech(2), ...lostFocus(150)] }), null);
});

test("19 of 100 told is untold, and 20 of 100 is not", () => {
  assert.equal(judged({ heard: [heard(168, 100)], records: focusSpeech(19) })?.cause, "untold");
  assert.equal(judged({ heard: [heard(168, 100)], records: focusSpeech(20) }), null);
});

test("fewer than 10 focus moves heard is too few to say, whatever was told", () => {
  assert.equal(judged({ heard: [heard(168, 9)] }), null);
});

test("a focus trap, with 160 keys heard and 1 focus move, is neither", () => {
  assert.equal(judged({ steps: presses(160), heard: [heard(160, 1)], records: focusSpeech(1) }), null);
});

test("speech that is not a focus move, and lost events that are not, do not count as told", () => {
  const others: RuntimeRecord[] = [{ kind: "speech", t: 1500, cause: "load" }, { kind: "lost", t: 1600, event: "keydown", cause: "no-tree" }, ...Array.from({ length: 30 }, (_, i): RuntimeRecord => ({ kind: "speech", t: 2000 + i, cause: "typed" }))];
  assert.equal(judged({ heard: [heard(168, 160)], records: others })?.cause, "untold");
});

test("the keys and moves of every page of the test are added up", () => {
  assert.equal(judged({ heard: [heard(1, 4), { ...heard(0, 0), page: 2 }], steps: presses(20) })?.keysHeard, 1);
  assert.equal(judged({ heard: [heard(70, 6), { ...heard(98, 7), page: 2 }], records: focusSpeech(2) })?.focusMovesHeard, 13);
});

test("a test is not judged when the runtime never reached a page during it", () => {
  assert.equal(judged({ heard: [], records: [], workerRecords: [] }), null);
  assert.equal(judged({ heard: [], records: [], workerRecords: [{ kind: "start", what: "devtools", t: 90_000 }] }), null);
  assert.equal(judged({ heard: [], records: [], workerRecords: [{ kind: "start", what: "tree-source", t: 1100 }] }), null);
});

test("a test is judged when the runtime reached the browser in its window, or gave a page of the test", () => {
  assert.equal(judged({ heard: [], records: [] })?.cause, "unheard");
  assert.equal(judged({ heard: [heard(0, 0)], records: [], workerRecords: [] })?.cause, "unheard");
});

test("a record of another page within the lag is no sign that a page of this test reached the runtime", () => {
  assert.equal(judged({ heard: [], records: [{ kind: "speech", t: 1500, cause: "load" }], workerRecords: [] }), null);
});

test("a runtime that gave no count of what it heard, as a bundle of before, judges nothing", () => {
  assert.equal(judged({ heard: undefined }), null);
});

test("a runtime that failed judges nothing", () => {
  assert.equal(judged({ runtimeFailed: true }), null);
});

test("a test that pressed no keys is not judged for them, and reads as it did", () => {
  assert.equal(judged({ steps: [] }), null);
  assert.equal(judged({ steps: undefined }), null);
});

test("both forms of a press step are counted, and nested steps are counted", () => {
  const steps: StepLike[] = [
    { title: "Press \"Tab\"", params: { key: "Tab" } },
    { title: "keyboard.press(Tab)" },
    { title: "locator.press(Enter)" },
    { title: "Walk the page", steps: [press("Tab"), { title: "Walk it again", steps: [press("Escape"), { title: "keyboard.press(Shift+Tab)" }] }] },
  ];
  assert.equal(keysPressed(steps), 6);
});

test("typing and key down and up are not presses, and a press with steps inside it is counted once", () => {
  const steps: StepLike[] = [
    { title: "Type \"hello\"", params: { text: "hello" } }, { title: "Key down \"Shift\"", params: { key: "Shift" } }, { title: "Key up \"Shift\"", params: { key: "Shift" } },
    { title: "Fill \"x\"" }, { title: "Pressed the button" }, { title: "Expect \"toBeFocused\"" },
    { ...press("Tab"), steps: [press("Tab")] },
  ];
  assert.equal(keysPressed(steps), 1);
});

test("a heard entry belongs to the test whose window holds its time, with the lag after it, and the later test when two do", () => {
  const first: Window = { title: "a", start: 0, end: 1000 }, second: Window = { title: "b", start: 1500, end: 3000 };
  const [lag, own, none, noTime] = [heard(1, 0, 1900), { ...heard(2, 0, 1600), page: 2 }, { ...heard(3, 0, 9000), page: 3 }, { ...heard(4, 0), t: null, page: 4 }];
  const owned = assignHeard([lag!, own!, none!, noTime!], [first, second]);
  assert.deepEqual([owned.get(first)!.map((h) => h.page), owned.get(second)!.map((h) => h.page)], [[], [1, 2]]);
  assert.deepEqual(assignHeard([heard(1, 0, 1100)], [first, second]).get(first)!.map((h) => h.page), [1]);
});

test("the sentence says what is missing for each cause, and never that the page has nothing to say", () => {
  const unheard = nearlySilentMessage({ cause: "unheard", keysPressed: 162, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 });
  assert.equal(unheard, "this prediction is nearly silent. The test pressed 162 keys and Foresay heard 0 of them, so what NVDA would say is mostly missing here. Do not read this as a page with nothing to announce; run the test again.");
  const untold = nearlySilentMessage({ cause: "untold", keysPressed: 162, keysHeard: 168, focusMovesHeard: 160, focusMovesPredicted: 2 });
  assert.equal(untold, "this prediction is nearly silent. The page reported 160 focus moves and Foresay predicted speech for 2 of them, so what NVDA would say is mostly missing here. Do not read this as a page with nothing to announce; run the test again.");
  assert.match(nearlySilentMessage({ cause: "unheard", keysPressed: 1, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 }), /pressed 1 key and/);
});

test("the warning is the line directly under `test:`, the JSON has the counts, and nothing else of the output changes", () => {
  const output: Output = { text: "LABEL\ntest: walk > page\nemulator: x\n\n(no speech)\n", json: { test: "walk > page", flags: [] }, flags: [] };
  const n = { cause: "unheard", keysPressed: 162, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 } as const;
  const out = withNearlySilent(output, window, n);
  assert.deepEqual(out.text.split("\n").slice(0, 4), ["LABEL", "test: walk > page", `WARNING: ${nearlySilentMessage(n)}`, "emulator: x"]);
  assert.deepEqual(out.json, { test: "walk > page", flags: [], nearlySilent: n });
  assert.deepEqual(out.flags, []);
  assert.equal(output.text.includes("WARNING"), false);
});

test("the annotation is of the flags' type and says it is nearly silent", () => {
  const n = { cause: "untold", keysPressed: 162, keysHeard: 168, focusMovesHeard: 160, focusMovesPredicted: 2 } as const;
  assert.deepEqual(nearlySilentAnnotation(n), { type: ANNOTATION, description: `nearly-silent: ${nearlySilentMessage(n)}` });
});

/** A11-1162: a named key the test pressed and no page told of is lost, however many others were heard. */
const step = (key: string, more: Partial<StepLike> = {}): StepLike => ({ title: `Press "${key}"`, params: { key }, ...more });
const walk = [step("Control+Home"), ...presses(160)];
const named = (byKey: Record<string, number>, t = 1200): Heard => ({ ...heard(0, 0, t), byKey });
/** What one test with these steps and pages lost, its worker being this test alone. */
const lost = (steps: StepLike[], pages: Heard[], over: Partial<Judgement> = {}) =>
  unheardOf({ window, steps, records: [], heard: pages, workerRecords: reached, runtimeFailed: false, ...over }, heardElsewhere([{ window, steps }], pages));

test("160 Tabs pressed and 159 heard is one lost Tab, and a Control+Home that was not heard is named", () => {
  assert.deepEqual(lost(walk, [named({ "Control+Home": 1, Tab: 159 })]), { Tab: 1 });
  assert.deepEqual(lost(walk, [named({ Tab: 159 })]), { "Control+Home": 1, Tab: 1 });
  assert.deepEqual(lost(walk, [named({ "Control+Home": 1, Tab: 160 })]), {});
});

test("a press that failed is not counted, and neither is a character", () => {
  assert.deepEqual(lost([step("Tab"), step("Tab", { error: { message: "timed out" } })], [named({ Tab: 1 })]), {});
  assert.deepEqual(namedPresses([step("a"), step("Control+a"), step("Control++"), { title: 'Type "ab"' }]), {});
});

test("a key is named as the runtime names it, from the step's params or its title, inside any step", () => {
  const meta = process.platform === "darwin" ? "Meta" : "Control";
  assert.deepEqual(namedPresses([{ title: "a helper", steps: [step("Shift+Control+Home"), step("ControlOrMeta+End"), { title: 'Press "Shift+Tab"' }, { title: "keyboard.press(F5)" }] }]),
    { "Control+Shift+Home": 1, [`${meta}+End`]: 1, "Shift+Tab": 1, F5: 1 });
});

test("a modifier the test held down is in the name that was heard, and loses nothing", () => {
  assert.deepEqual(lost([step("Tab"), step("Tab")], [named({ Tab: 1, "Shift+Tab": 1, Shift: 1 })]), {});
  assert.deepEqual(lost([step("Tab"), step("Tab"), step("Tab")], [named({ "Shift+Tab": 2 })]), { Tab: 1 });
});

/** three tests of one worker, one after another */
const windows = [0, 1, 2].map((n) => ({ title: `t${n}`, start: 1000 + n * 100_000, end: 5000 + n * 100_000 }));
const threeTests = windows.map((each) => ({ window: each, steps: presses(3) }));

test("a page several tests share gives no false loss, and no test is blamed for the key another one lost", () => {
  // the first test's window has the shared page, which the second pressed on too; the second has a page of its own, and the third really lost a Tab
  const pages = [named({ Tab: 6 }, windows[0]!.start), named({ Tab: 0 }, windows[1]!.start), named({ Tab: 2 }, windows[2]!.start)];
  assert.deepEqual([...heardElsewhere(threeTests, pages)], ["Tab"]);
  assert.deepEqual(lost(presses(3), [pages[1]!], {}), { Tab: 3 });      // alone it would seem short of all three
  assert.deepEqual(unheardOf({ window, steps: presses(3), records: [], heard: [pages[1]!], workerRecords: reached, runtimeFailed: false }, heardElsewhere(threeTests, pages)), {});
});

test("keys of a page that is in no test's window are heard elsewhere too, and another key is not", () => {
  const steps = [step("Control+Home"), ...presses(3)];
  const alone = [{ window: windows[0]!, steps }];
  const pages = [named({ Tab: 2 }, windows[0]!.start), named({ Tab: 1 }, 90_000_000)];
  assert.deepEqual([...heardElsewhere(alone, pages)], ["Tab"]);
  assert.deepEqual(unheardOf({ window: windows[0]!, steps, records: [], heard: [pages[0]!], workerRecords: reached, runtimeFailed: false }, heardElsewhere(alone, pages)), { "Control+Home": 1 });
});

test("tests that each heard no more than they pressed share nothing", () => {
  const pages = [named({ Tab: 3 }, windows[0]!.start), named({ Tab: 2 }, windows[1]!.start), named({ Tab: 3 }, windows[2]!.start)];
  assert.deepEqual([...heardElsewhere(threeTests, pages)], []);
  assert.deepEqual([...heardElsewhere(threeTests, [heard(0, 0)])], []);
});

test("a runtime with no byKey, one that failed and a test whose browser was not reached give no claim", () => {
  assert.deepEqual(lost(walk, [heard(0, 0)]), {});
  assert.deepEqual(lost(walk, [named({})], { runtimeFailed: true }), {});
  assert.deepEqual(unheardOf({ window, steps: walk, records: [], heard: [], workerRecords: [], runtimeFailed: false }, new Set()), {});
});

test("each press that never came is a lost record of cause `unheard`", () => {
  assert.deepEqual(unheardRecords({ Tab: 2 }, 900, "http://x/"), Array.from({ length: 2 }, () => ({ kind: "lost", t: 900, url: "http://x/", event: "keydown", cause: "unheard", key: "Tab" })));
});

test("of a key pressed with and without a modifier, the loss is the one that was not heard", () => {
  assert.deepEqual(lost([step("Tab"), step("Tab"), step("Shift+Tab")], [named({ Tab: 2 })]), { "Shift+Tab": 1 });
});

test("a key none of whose presses was heard is claimed in full", () => {
  assert.deepEqual(lost([step("Enter"), step("Enter")], [named({ Tab: 1 })]), { Enter: 2 });
});

test("the runtime reaching the browser in the first millisecond of a test is reaching a page of it", () => {
  const atStart = [{ kind: "start", what: "devtools", t: window.start }];
  assert.deepEqual(unheardOf({ window, steps: presses(2), records: [], heard: [], workerRecords: atStart, runtimeFailed: false }, new Set()), { Tab: 2 });
});

test("a key heard by a test that pressed none of it is heard elsewhere", () => {
  const idle = [{ window: windows[0]!, steps: [step("Enter")] }];
  assert.deepEqual([...heardElsewhere(idle, [named({ Enter: 1, Tab: 1 }, windows[0]!.start)])], ["Tab"]);
});

const typing = (text: string): StepLike => ({ category: "pw:api", title: `Type "${text}"`, params: { text } });
const typedHeard = (characters: number, t = 1200): Heard => ({ page: 1, t, url: "http://x/", keys: characters, focusMoves: 0, byKey: characters ? { character: characters } : {} });

test("a test that typed and had no character heard is untyped, and one character heard is enough not to be (A11-1233)", () => {
  assert.deepEqual(judged({ steps: [typing("Ada")], heard: [typedHeard(0)] }), { cause: "untyped", charactersTyped: 3, keysPressed: 0, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 });
  assert.equal(judged({ steps: [typing("Ada")], heard: [] })?.cause, "untyped");
  assert.equal(judged({ steps: [typing("Ada")], heard: [typedHeard(1)] }), null);
});

test("nothing is claimed of text no key is sent for, of a step that failed, of another test's characters, or by a runtime that names no key", () => {
  for (const steps of [[typing("é日")], [typing("\n")], [{ ...typing("Ada"), error: {} }], [{ title: 'Fill "Ada"', params: { value: "Ada" } }]]) {
    assert.equal(judged({ steps, heard: [typedHeard(0)] }), null, JSON.stringify(steps));
  }
  assert.equal(judged({ steps: [typing("Ada")], heard: [typedHeard(0)], charactersElsewhere: true }), null);
  assert.equal(judged({ steps: [typing("Ada")], heard: [heard(0, 0)] }), null);
});

test("the older titles of typing are counted too", () => {
  assert.equal(judged({ steps: [{ title: 'locator.pressSequentially("ab")' }], heard: [typedHeard(0)] })?.charactersTyped, 2);
});

test("characters count as elsewhere only beyond what each test typed or pressed", () => {
  const first: Window = { title: "a", start: 0, end: 1000 }, second: Window = { title: "b", start: 5000, end: 6000 };
  const isElsewhere = (steps: StepLike[], entries: Heard[]) => heardElsewhere([{ window: first, steps }, { window: second, steps: [typing("Ada")] }], entries).has("character");
  assert.equal(isElsewhere([typing("Ada"), press("a"), press("Control+b")], [typedHeard(5, 100)]), false);
  assert.equal(isElsewhere([typing("Ada")], [typedHeard(4, 100)]), true, "a page two tests share");
  assert.equal(isElsewhere([], [typedHeard(1, 90_000)]), true, "heard for no test");
});

test("the sentence of untyped says how much was typed", () => {
  assert.equal(nearlySilentMessage({ cause: "untyped", charactersTyped: 1, keysPressed: 0, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 }), "typed speech is missing here. The test typed 1 character and Foresay heard none of them, so what NVDA would say as they are typed is not predicted. Do not read this as a field that says nothing; run the test again.");
});

test("a press or key down of any key the runtime calls a character counts as one that may have been sent, so another test's typing is still claimed (A11-1233)", () => {
  const first: Window = { title: "a", start: 0, end: 1000 };
  const down: StepLike = { category: "pw:api", title: 'Key down "a"' };
  const isElsewhere = (steps: StepLike[], characters: number) => heardElsewhere([{ window: first, steps }], [typedHeard(characters, 100)]).has("character");
  assert.equal(isElsewhere([press("Space"), press("Shift+KeyA"), press("Control++"), down], 4), false);
  assert.equal(isElsewhere([press("Tab"), press("Shift")], 1), true, "a named key is no character");
});

test("a text Playwright cut short bounds nothing, and is said as that many or more", () => {
  const long = typing(`${"a".repeat(200)}…`);
  const first: Window = { title: "a", start: 0, end: 1000 };
  assert.equal(heardElsewhere([{ window: first, steps: [long] }], [typedHeard(300, 100)]).has("character"), false);
  assert.match(nearlySilentMessage({ cause: "untyped", charactersTyped: 200, keysPressed: 0, keysHeard: 0, focusMovesHeard: 0, focusMovesPredicted: 0 }), /typed 200 characters or more and/);
});

test("an expect's message types nothing", () => {
  assert.equal(judged({ steps: [{ category: "expect", title: 'Type "Ada"' }], heard: [typedHeard(0)] }), null);
});

test("a page that told almost none of its focus moves says that, over the typing it also lost", () => {
  assert.equal(judged({ steps: [typing("Ada")], heard: [{ ...typedHeard(0), focusMoves: 160 }] })?.cause, "untold");
});

test("an expect's message presses nothing, whatever it starts with (A11-1233)", () => {
  const message: StepLike = { category: "expect", title: 'Press "Tab"' };
  assert.equal(keysPressed([message]), 0);
  assert.deepEqual(namedPresses([message]), {});
});

test("a text of just the 200 characters Playwright keeps is whole, and bounds what was typed", () => {
  const first: Window = { title: "a", start: 0, end: 1000 };
  const steps = [typing("a".repeat(200))];
  assert.equal(heardElsewhere([{ window: first, steps }], [typedHeard(201, 100)]).has("character"), true);
});

test("the keys inside a team's step are counted", () => {
  const first: Window = { title: "a", start: 0, end: 1000 };
  const steps: StepLike[] = [{ category: "test.step", title: "sign in", steps: [press("a")] }];
  const elsewhere = heardElsewhere([{ window: first, steps }], [typedHeard(1, 100)]);
  assert.equal(elsewhere.has("character"), false);
});

test("a step with no params is read by its title, and one that typed nothing adds no character", () => {
  const first: Window = { title: "a", start: 0, end: 1000 };
  const isElsewhere = (title: string, characters: number) => {
    const steps: StepLike[] = [{ category: "pw:api", title }];
    return heardElsewhere([{ window: first, steps }], [typedHeard(characters, 100)]).has("character");
  };
  assert.equal(isElsewhere('keyboard.type("Ada")', 3), false);
  assert.equal(isElsewhere('Type ""', 1), true);
});
