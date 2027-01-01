import { type CDPSession, expect, test } from "@playwright/test";

import { HEARD_MS, PageFiles } from "../corpus/clock/page-files.ts";
import type { Asking, FilesOptions, Listener, Sent, StandInFiles } from "./a11-228-page-clock.types.ts";

/** The files of a page, told by a stand-in for its DevTools session what the browser would (tests/corpus/clock/page-files.ts). */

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
    send: async (method: string, parameters?: Record<string, unknown>) => { sent.push([method, parameters]); },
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
