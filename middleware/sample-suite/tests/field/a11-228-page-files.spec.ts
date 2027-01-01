import { type CDPSession, expect, test } from "@playwright/test";

import { withOneBlinkSettings } from "../corpus/clock/blink-settings.ts";
import { HEARD_MS, PageFiles } from "../corpus/clock/page-files.ts";
import { unlessRefused } from "../corpus/clock/unless-refused.ts";
import type { Asking, FilesOptions, Listener, Sent, StandInFiles } from "./a11-228-page-clock.types.ts";

test("a held file that nothing waits for any longer is let go, so that the page has it", async () => {
  const page = await files({ answerGuardMs: 50 });
  await askAndAnswer(page, { id: "one", type: "XHR", url: "http://a/basket?1" });
  page.tell("Network.loadingFinished", { requestId: "one" });
  await askAndAnswer(page, { id: "two", type: "XHR", url: "http://a/basket?2" });
  expect(page.given("two"), "held until a step that does not come").toEqual([]);
  await expect.poll(() => page.given("two")).toEqual(["two"]);
  expect(page.held.coming()).toEqual([]);
});

/**
 * The files of a page whose session is a stand-in, held for `answerGuardMs` at most, with what a test tells of them. `given` says which of some files the page has been given:
 * a file is let go once as it is asked for, and again as it is given.
 */
async function files({ answerGuardMs = 60_000 }: FilesOptions = {}) {
  const { cdp, sent, tell } = standIn();
  const held = new PageFiles(cdp, answerGuardMs, (work, ...passed) => work(...passed));
  await held.start();
  const paused = ({ id, type = "Script", frame = "main", url = `http://a/${id}`, priority = "High", accept = "*/*" }: Asking, answered = {}) =>
    tell("Fetch.requestPaused", { requestId: `r-${id}`, networkId: id, resourceType: type, frameId: frame, request: { url, initialPriority: priority, headers: { Accept: accept } }, ...answered });
  const answer = async (asking: Asking) => {
    paused(asking, { responseStatusCode: 200 });
    await new Promise((resolve) => setImmediate(resolve));
  };
  const timesLetGo = (id: string) => sent.filter(([method, parameters]) => method === "Fetch.continueRequest" && parameters?.requestId === `r-${id}`).length;
  const given = (...ids: string[]) => ids.filter((id) => timesLetGo(id) === 2);
  return { held, sent, tell, paused, answer, given };
}

/** A DevTools session that notes what is sent to it and is told what a test says. */
function standIn() {
  const sent: Sent[] = [];
  const listeners = new Map<string, Listener>();
  const cdp = {
    on: (name: string, listener: Listener) => listeners.set(name, listener),
    send: async (method: string, parameters?: Record<string, unknown>) => {
      sent.push([method, parameters]);
      return method === "Page.getFrameTree" ? { frameTree: { frame: { id: "main" } } } : undefined;
    },
  } as unknown as CDPSession;
  const tell = (name: string, event: unknown) => listeners.get(name)?.(event);
  return { cdp, sent, tell };
}

/** Asks for each of `askings`, by `paused`, and then has each answered, by `answer`, in this order. */
async function askAndAnswer({ paused, answer }: StandInFiles, ...askings: Asking[]): Promise<void> {
  for (const asking of askings) paused(asking);
  for (const asking of askings) await answer(asking);
}

test("what may go on for as long as the page stands is not waited for", async () => {
  const page = await files();
  page.paused({ id: "media", type: "Media" });
  page.paused({ id: "events", type: "XHR", accept: "text/event-stream" });
  await askAndAnswer(page, { id: "after" });
  expect(page.held.coming()).toEqual(["given: Script http://a/after"]);
});

test("a request the network is told nothing of goes on, and is not waited for", async () => {
  const page = await files();
  page.tell("Fetch.requestPaused", { requestId: "r-own", resourceType: "Other", frameId: "main", request: { url: "http://a/own", initialPriority: "Low", headers: {} } });
  expect(page.sent.at(-1)).toEqual(["Fetch.continueRequest", { requestId: "r-own" }]);
  expect(page.held.coming()).toEqual([]);
});

test("a frame that goes on to another document keeps what else it asked for", async () => {
  const page = await files();
  page.paused({ id: "script", frame: "f" });
  page.paused({ id: "next", type: "Document", frame: "f" });
  expect(page.held.coming()).toEqual(["not here: Script http://a/script", "not here: Document http://a/next"]);
});

test("what the browser refuses is told as not done", async () => {
  const refused = Promise.reject(new Error("gone"));
  expect([await unlessRefused(refused), await unlessRefused(Promise.resolve())]).toEqual([false, true]);
});

test("a command line with no blink setting is given none", () => {
  expect(withOneBlinkSettings(["--a"])).toEqual(["--a"]);
});

test("a beacon is answered at once, and not waited for", async () => {
  const page = await files();
  page.paused({ id: "beacon", type: "Ping" });
  expect(page.sent.at(-1)).toEqual(["Fetch.fulfillRequest", { requestId: "r-beacon", responseCode: 204 }]);
  expect(page.held.coming()).toEqual([]);
});

test("a file of a frame the page has removed is not waited for, whether it was held then or is heard of after", async () => {
  const page = await files();
  page.paused({ id: "held", frame: "removed" });
  page.tell("Page.frameDetached", { frameId: "removed", reason: "remove" });
  page.paused({ id: "late", frame: "removed" });
  await askAndAnswer(page, { id: "after" });
  expect(page.held.coming()).toEqual(["given: Script http://a/after"]);
});

test("a frame that changes process is still the page's, and its file is waited for", async () => {
  const page = await files();
  page.paused({ id: "moving", frame: "swapped" });
  page.tell("Page.frameDetached", { frameId: "swapped", reason: "swap" });
  await askAndAnswer(page, { id: "after" });
  expect(page.held.coming()).toEqual(["not here: Script http://a/moving", "here, waits for those before it: Script http://a/after"]);
});

test("a frame that goes on to another document is not held up by the one it left, which never answers", async () => {
  const page = await files();
  page.paused({ id: "never", type: "Document", frame: "f" });
  page.paused({ id: "elsewhere", type: "Document", frame: "other" });
  await askAndAnswer(page, { id: "next", type: "Document", frame: "f" });
  expect(page.held.coming()).toEqual(["not here: Document http://a/elsewhere", "here, waits for those before it: Document http://a/next"]);
});

test("a request that a script waits for where it stands ends the rest, so that what is before it is given", async () => {
  const page = await files();
  await askAndAnswer(page, { id: "one", type: "XHR", url: "http://a/basket?1" });
  page.tell("Network.loadingFinished", { requestId: "one" });
  await askAndAnswer(page, { id: "two", type: "XHR", url: "http://a/basket?2" });
  page.paused({ id: "sync", type: "XHR", priority: "VeryHigh" });
  expect([page.given("two"), page.held.areHeld()]).toEqual([["two"], false]);
});

test("the page's own document on its way ends the rest and starts none: the browser answers nothing of a step while it is held (A11-1233)", async () => {
  const page = await files();
  await askAndAnswer(page, { id: "one", type: "XHR", url: "http://a/basket?1" });
  page.tell("Network.loadingFinished", { requestId: "one" });
  await askAndAnswer(page, { id: "two", type: "XHR", url: "http://a/basket?2" });
  page.paused({ id: "next", type: "Document" });
  expect([page.given("two"), page.held.areHeld()]).toEqual([["two"], false]);
  page.tell("Network.loadingFinished", { requestId: "two" });
  await askAndAnswer(page, { id: "three", type: "XHR", url: "http://a/basket?3" });
  await page.answer({ id: "next", type: "Document" });
  expect([page.held.areHeld(), page.given("three")]).toEqual([false, []]);
  page.tell("Network.loadingFinished", { requestId: "next" });
  expect([page.held.areHeld(), page.given("three")], "with the document here, the rest is as before").toEqual([true, []]);
});

test("a frame's document neither ends a rest nor keeps one from starting", async () => {
  const page = await files();
  await askAndAnswer(page, { id: "one", type: "XHR", url: "http://a/basket?1" });
  page.tell("Network.loadingFinished", { requestId: "one" });
  await askAndAnswer(page, { id: "two", type: "XHR", url: "http://a/basket?2" });
  page.paused({ id: "framed", type: "Document", frame: "inner" });
  expect([page.given("two"), page.held.areHeld()]).toEqual([[], true]);
});

test("a file asked for again after a redirect is waited for as long as it was at first", async () => {
  const page = await files();
  await askAndAnswer(page, { id: "moved" });
  page.paused({ id: "moved" });
  await new Promise((resolve) => setTimeout(resolve, HEARD_MS + 50));
  expect(page.held.coming()).toEqual(["not here: Script http://a/moved"]);
});

test("what a frame asked for before it showed another document is not waited for, where nothing more is told of it", async () => {
  const page = await files();
  askedBy(page, "old", { id: "dead", type: "XHR" });
  askedBy(page, "old", { id: "framed", frame: "inner" });
  await askAndAnswer(page, { id: "next", type: "Document" });
  askedBy(page, "new", { id: "its-own" });
  page.paused({ id: "preloaded" });
  page.tell("Page.frameNavigated", { frame: { id: "main", loaderId: "new" } });
  expect(page.held.coming()).toEqual(["not here: Script http://a/framed", "here, waits for those before it: Document http://a/next", "not here: Script http://a/its-own", "not here: Script http://a/preloaded"]);
});

test("the document a frame is on its way to is kept when the frame shows an earlier one, whose files are not", async () => {
  const page = await files();
  askedBy(page, "old", { id: "dead", type: "XHR" });
  askedBy(page, "later", { id: "later", type: "Document" });
  page.tell("Page.frameNavigated", { frame: { id: "main", loaderId: "new" } });
  expect(page.held.coming()).toEqual(["not here: Document http://a/later"]);
});

test("two files of a left document that are taken out together start no rest", async () => {
  const page = await files();
  await askAndAnswer(page, { id: "one", type: "XHR", url: "http://a/basket?1" });
  page.tell("Network.loadingFinished", { requestId: "one" });
  askedBy(page, "old", { id: "dead", type: "XHR" });
  askedBy(page, "old", { id: "two", type: "XHR", url: "http://a/basket?2" });
  await page.answer({ id: "two", type: "XHR", url: "http://a/basket?2" });
  page.tell("Page.frameNavigated", { frame: { id: "main", loaderId: "new" } });
  expect([page.held.areHeld(), page.held.coming(), page.given("two")]).toEqual([false, [], ["two"]]);
});

/** Has the document `loaderId` ask for `asking`, of the files of `page`. */
function askedBy(page: StandInFiles, loaderId: string, asking: Asking): void {
  page.paused(asking);
  page.tell("Network.requestWillBeSent", { requestId: asking.id, loaderId });
}

test("a file another process reads, of whose end nothing is told, holds the next one up for HEARD_MS", async () => {
  const page = await files();
  const began = Date.now();
  await askAndAnswer(page, { id: "first" }, { id: "second" });
  expect(page.given("first", "second")).toEqual(["first"]);
  await expect.poll(() => page.given("second")).toEqual(["second"]);
  expect(Date.now() - began).toBeGreaterThanOrEqual(HEARD_MS - 5);
});

test("what a script asks for again in one step is given in the next", async () => {
  const page = await files();
  let rested = 0;
  page.held.rests = () => { rested += 1; };
  await askAndAnswer(page, { id: "one", type: "XHR", url: "http://a/basket?1" });
  page.tell("Network.loadingFinished", { requestId: "one" });
  await askAndAnswer(page, { id: "two", type: "Fetch", url: "http://a/basket?2" });
  expect([page.given("two"), page.held.areHeld(), rested]).toEqual([[], true, 1]);
  page.held.nextStep();
  expect([page.given("two"), page.held.areHeld()]).toEqual([["two"], false]);
});
