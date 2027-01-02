import assert from "node:assert/strict";
import { test } from "node:test";

import { LABEL } from "../label.ts";
import type { Recording } from "../recording/recording.types.ts";
import { END, EVENT, HEADER } from "../recording/stand-ins.ts";
import type { SessionEvent } from "../session/session.types.ts";
import { aligned, MOST_CELLS } from "./align.ts";
import type { Said } from "./compare.test.types.ts";
import { compareRecordings } from "./compare.ts";
import { pagesOf } from "./pages.ts";

const said = ({ words, url = "http://127.0.0.1:1000/", cause = "focus", node }: Said): SessionEvent =>
  ({ ...EVENT, text: words, utterances: [words], cause, page: { id: 0, url }, ...(node && { source: { kind: "speech", node } }) }) as unknown as SessionEvent;

const speech = (...words: string[]): SessionEvent[] => words.map((each) => said({ words: each }));

const list = (headings: string[]): SessionEvent =>
  ({ ...EVENT, kind: "list", trigger: "load", page: { id: 0, url: "http://127.0.0.1:1000/" }, lists: { headings, links: [] }, counts: { headings: headings.length } }) as unknown as SessionEvent;

const recording = (events: SessionEvent[], header: object = {}): Recording =>
  ({ header: { ...HEADER, ...header }, events, end: { ...END, events: events.length } }) as unknown as Recording;

/** Each difference from `before` to `after` as its change and words, under the path of its page. */
function differences(before: SessionEvent[], after: SessionEvent[]): unknown {
  return compareRecordings(recording(before), recording(after)).pages.map((page) => [page.path, page.in, page.differences.map(({ change, text }) => `${change} ${text}`)]);
}

test("an addition, an omission and a changed order are each told as what they are", () => {
  assert.deepEqual(differences(speech("A", "B", "C"), speech("A", "new", "B", "C")), [["/", "both", ["added new"]]]);
  assert.deepEqual(differences(speech("A", "B", "C"), speech("A", "C")), [["/", "both", ["omitted B"]]]);
  assert.deepEqual(differences(speech("A", "B", "C", "D"), speech("A", "C", "B", "D")), [["/", "both", ["moved B"]]]);
  const { added, omitted, moved } = compareRecordings(recording(speech("A", "B", "C", "D")), recording(speech("C", "A", "B", "E")));
  assert.deepEqual({ added, omitted, moved }, { added: 1, omitted: 1, moved: 1 });
});

test("one of two equal lines that goes is one omission, and one that is put in is one addition", () => {
  assert.deepEqual(differences(speech("A", "Buy", "Buy", "C"), speech("A", "Buy", "C")), [["/", "both", ["omitted Buy"]]]);
  assert.deepEqual(differences(speech("Buy"), speech("Buy", "Buy")), [["/", "both", ["added Buy"]]]);
});

test("a move takes one line from where it was: a second line of the same words is still added or left out", () => {
  assert.deepEqual(differences(speech("X", "A", "B"), speech("A", "B", "X", "X")), [["/", "both", ["moved X", "added X"]]]);
  assert.deepEqual(differences(speech("X", "X", "A", "B"), speech("A", "B", "X")), [["/", "both", ["omitted X", "moved X"]]]);
});

test("the same words with another cause, or said of another element, are not the same line", () => {
  const byCause = (cause: string) => [said({ words: "Saved", cause })];
  assert.deepEqual(differences(byCause("focus"), byCause("live")), [["/", "both", ["moved Saved"]]]);
  const of = (role: string, name: string) => [said({ words: "Save", node: { role, name, uid: role.length } })];
  assert.deepEqual(differences(of("button", "Save"), of("link", "Save")), [["/", "both", ["moved Save"]]]);
  assert.deepEqual(differences(of("button", "Save"), of("button", "Keep")), [["/", "both", ["moved Save"]]]);
  assert.deepEqual(differences([said({ words: "Save", node: { role: "button", name: "Save", uid: 1 } })], [said({ words: "Save", node: { role: "button", name: "Save", uid: 9 } })]), []);
});

const onSite = (origin: string) => [said({ words: "A", url: `${origin}/shop?q=one#here` })];

test("another port or host is the same page, and the sites are named", () => {
  const comparison = compareRecordings(recording(onSite("http://127.0.0.1:1000")), recording(onSite("https://example.com")));
  assert.deepEqual([comparison.pages, comparison.before.sites, comparison.after.sites], [[], ["http://127.0.0.1:1000"], ["https://example.com"]]);
});

const inFolder = (folder: string) => [said({ words: "A", url: `file:///${folder}/shop.html` })];

test("of a file: address the file's name is compared, as its folder is a code of each recording", () => {
  assert.deepEqual(differences(inFolder("abcd"), inFolder("wxyz")), []);
  const [one, other] = [recording(inFolder("abcd")), recording(inFolder("wxyz"))];
  assert.deepEqual(compareRecordings(one, other).before.sites, []);
});

const on = (path: string, words: string) => said({ words, url: `http://127.0.0.1:1000/${path}` });

test("a page missing in the middle is told as one, and the pages round it are still aligned", () => {
  const [first, middle, last] = [on("a", "one"), on("b", "two"), on("c", "three")];
  assert.deepEqual(differences([first, middle, last], [first, last]), [["/b", "before", ["omitted two"]]]);
  assert.deepEqual(differences([first, last], [first, middle, last]), [["/b", "after", ["added two"]]]);
});

test("a list is compared item by item, apart from the speech, so that when it was read changes nothing", () => {
  const early = [list(["One", "Two"]), ...speech("A", "B")], late = [...speech("A", "B"), list(["One", "Two"])];
  assert.deepEqual(differences(early, late), []);
  assert.deepEqual(differences([...speech("A"), list(["One", "Two", "Three"])], [...speech("A"), list(["Two", "One", "Four"])]),
    [["/", "both", ["omitted headings (load): Three", "moved headings (load): One", "added headings (load): Four"]]]);
});

test("a list read after the next page is there joins its own page", () => {
  const pages = pagesOf([...speech("A"), on("second", "B"), list(["One"])]);
  assert.deepEqual(pages.map((page) => [page.path, page.lines.map((line) => line.text)]), [["/", ["A", "headings (load): One"]], ["/second", ["B"]]]);
});

test("a page shown again is a page of its own", () => {
  const pages = pagesOf([...speech("A"), on("second", "B"), ...speech("C")]);
  assert.deepEqual(pages.map((page) => page.path), ["/", "/second", "/"]);
});

test("a flag is compared, and what the blank page said before the first page is not", () => {
  const flag = { ...EVENT, kind: "flag", flag: "focus-without-name", detail: "a button" } as unknown as SessionEvent;
  const blank = { ...said({ words: "blank", url: "about:blank" }), t: 1 } as SessionEvent;
  assert.deepEqual(differences(speech("A"), [blank, ...speech("A"), flag]), [["/", "both", ["added focus-without-name: a button"]]]);
});

for (const [what, header] of [
  ["viewport", { viewport: { width: 1280, height: 720, measured: false } }],
  ["lists", { options: { sweeps: false, headless: true } }],
  ["recording format version", { v: 2 }],
] as const) {
  test(`two recordings that differ in ${what} are not compared`, () => {
    const one = recording(speech("A")), other = recording(speech("A"), header);
    for (const [first, second] of [[one, other], [other, one]] as const) assert.throws(() => compareRecordings(first, second), { code: "recording-incompatible", message: new RegExp(`cannot be compared: ${what} is `) });
  });
}

test("a comparison says that it is of predictions", () => {
  const one = recording(speech("A"));
  assert.equal(compareRecordings(one, one).label, LABEL);
});

test("another engine, NVDA, browser or window is compared", () => {
  const other = { engine: "other", nvda: "release-2", browserBuild: "162.0.0.1", options: { sweeps: true, headless: false } };
  const [one, changed] = [recording(speech("A")), recording(speech("A"), other)];
  assert.deepEqual(compareRecordings(one, changed).pages, []);
});

test("pages shown in another order are told as moved, with each of their lines", () => {
  const [home, basket, extra] = [on("a", "Home"), on("b", "Basket"), on("a", "Extra")];
  assert.deepEqual(differences([home, basket], [basket, home]), [["/a", "moved", ["moved Home"]]]);
  assert.deepEqual(differences([home, basket], [basket, home, extra]), [["/a", "moved", ["added Extra", "moved Home"]]]);
});

/** An event of a page that nothing is predicted for. */
const SILENT = { ...EVENT, kind: "status", status: "page-ready", page: { id: 0, url: "http://127.0.0.1:1000/b" } } as unknown as SessionEvent;

test("a page that was shown and said nothing is a page all the same", () => {
  const [first, second] = [on("a", "A"), on("b", "B")];
  assert.deepEqual(differences([first, second], [first, SILENT]), [["/b", "both", ["omitted B"]]]);
  assert.deepEqual(differences([first], [first, SILENT]), [["/b", "after", []]]);
});

const many = (word: string) => Array.from({ length: Math.ceil(Math.sqrt(MOST_CELLS)) }, () => word);

test("sequences keep the most they can, and a part too large to align is refused", () => {
  assert.deepEqual(aligned({ before: ["a", "b", "c"], after: ["a", "c", "d"] }), [[0, 0], [1, null], [2, 1], [null, 2]]);
  assert.throws(() => aligned({ before: many("a"), after: many("b") }), { code: "recording-incompatible", message: /too many lines/ });
  assert.equal(aligned({ before: many("a"), after: many("a") }).length, many("a").length);
  assert.equal(aligned({ before: many("a"), after: [] }).length, many("a").length);
  assert.equal(aligned({ before: ["x", ...many("a")], after: ["y", ...many("a")] }).length, many("a").length + 2, "what both end with takes no room");
});
