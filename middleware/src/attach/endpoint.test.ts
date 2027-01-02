import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { createServer } from "node:http";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

import { ForesayError } from "../session/errors.ts";
import type { ForesayErrorCode } from "../session/errors.types.ts";
import type { AddressAt, Answers, BadAnswer, Reply } from "./endpoint.test.types.ts";
import { pageAtEndpoint } from "./endpoint.ts";
import type { NamedAddress, PageChoice } from "./endpoint.types.ts";
import { browserAt, endpoint, listening, listOf, page, shut, version } from "./stand-in-endpoint.ts";

const BOUND = { ms: 2000 };

const named = (...addresses: string[]) => (): Promise<NamedAddress[]> => Promise.resolve(addresses.map((address) => ({ address })));

test("one page open: it is chosen, by the browser's own path on the literal address, after two questions", async () => {
  using given = await endpoint({ "/json/version": (port) => version(`ws://localhost:${port}/devtools/browser/abc-1`) });
  const chosen = await pageAtEndpoint(given.url, BOUND);
  assert.deepEqual(chosen, { address: browserAt(given.port), page: { id: "AA11", url: "https://one.example/" } });
  assert.deepEqual(given.asked, ["/json/version", "/json/list"]);
});

/** Addresses of the port `port` that are not taken. */
const notTaken = (port: number) => [
  `http://example.com:${port}`, `http://10.0.0.1:${port}`, `http://0.0.0.0:${port}`, `http://127.0.0.1.example.com:${port}`, `http://127.1:${port}`,
  `http://user@127.0.0.1:${port}`, `http://user:secret@127.0.0.1:${port}`, `http://127.0.0.1:1@example.com:${port}`, "http://127.0.0.1", "127.0.0.1:9222",
  `https://127.0.0.1:${port}`, "http://127.0.0.1:0", "http://127.0.0.1:65536", `http://127.0.0.1:${port}/json/list`, `http://127.0.0.1:${port}?a=b`,
  `http://127.0.0.1:${port}/devtools/browser/abc-1`, `ws://127.0.0.1:${port}/devtools/page/abc-1`,
];

test("an address that is not local, or not one with a port, is refused before anything is asked", async () => {
  using given = await endpoint();
  for (const other of notTaken(given.port)) await assertRefused(pageAtEndpoint(other, BOUND), "endpoint-not-local");
  assert.deepEqual(given.asked, []);
});

test("port 1 is a port: it is asked, not refused", async () => {
  await assertRefused(pageAtEndpoint("http://127.0.0.1:1", BOUND), "endpoint-failed");
});

test("localhost is asked at the loopback address it stands for", async () => {
  using given = await endpoint();
  const chosen = await pageAtEndpoint(`http://localhost:${given.port}`, { ...BOUND, resolve: named("::1", "127.0.0.1") });
  assert.equal(chosen.address, browserAt(given.port));
});

test("localhost that stands for anything else, for both or for nothing is refused before anything is asked", async () => {
  using given = await endpoint();
  const url = `http://localhost:${given.port}`;
  for (const addresses of [["192.168.1.4"], ["127.0.0.1", "192.168.1.4"], []]) {
    await assertRefused(pageAtEndpoint(url, { ...BOUND, resolve: named(...addresses) }), "endpoint-not-local", /localhost/);
  }
  await assertRefused(pageAtEndpoint(url, { ...BOUND, resolve: () => Promise.reject(new Error("no such name")) }), "endpoint-failed", /could not be resolved/);
  assert.deepEqual(given.asked, []);
});

async function assertRedirectRefused(path: string, location: string): Promise<void> {
  using given = await endpoint({ [path]: () => ({ status: 302, headers: { location } }) });
  await assertRefused(pageAtEndpoint(given.url, BOUND), "endpoint-failed", /redirect/);
}

async function assertRefused(work: Promise<unknown>, code: ForesayErrorCode, message: RegExp = /^foresay: /): Promise<void> {
  await assert.rejects(work, (error) => error instanceof ForesayError && error.code === code && message.test(error.message));
}

test("a redirect is not followed, to this machine or away from it, on either question", async () => {
  using there = await endpoint();
  await assertRedirectRefused("/json/version", `${there.url}/json/version`);
  await assertRedirectRefused("/json/version", "https://example.com/");
  await assertRedirectRefused("/json/list", `${there.url}/json/list`);
  assert.deepEqual(there.asked, []);
});

const elsewhere: AddressAt[] = [
  (port) => `ws://example.com:${port}/devtools/browser/a`, (port) => `ws://10.0.0.1:${port}/devtools/browser/a`, (port) => `ws://127.0.0.1:${port + 1}/devtools/browser/a`,
  (port) => `wss://127.0.0.1:${port}/devtools/browser/a`, (port) => `ws://127.0.0.1:${port}/devtools/page/a`, (port) => `ws://user@127.0.0.1:${port}/devtools/browser/a`,
  (port) => `ws://127.0.0.1:${port}/devtools/browser/a?to=b`,
];

async function assertNotOpened(address: AddressAt): Promise<void> {
  using given = await endpoint({ "/json/version": (port) => version(address(port)) });
  await assertRefused(pageAtEndpoint(given.url, BOUND), "endpoint-failed", /not opened/);
  assert.deepEqual(given.asked, ["/json/version"]);
}

test("a WebSocket address on another host or port, with another path or with more in it, is not taken", async () => {
  for (const address of elsewhere) await assertNotOpened(address);
  assert.equal(elsewhere.length, 7);
});

test("a ws:// address of a browser is taken only where it is the browser that has the port", async () => {
  using given = await endpoint();
  const chosen = await pageAtEndpoint(browserAt(given.port), BOUND);
  assert.equal(chosen.address, browserAt(given.port));
  await assertRefused(pageAtEndpoint(`ws://127.0.0.1:${given.port}/devtools/browser/the-one-before`, BOUND), "endpoint-failed", /stale/);
});

const BAD_ANSWERS: BadAnswer[] = [
  { path: "/json/version", reply: { body: "x".repeat(4 * 1024 * 1024 + 1) }, message: /larger than/ },
  { path: "/json/version", reply: { body: "<html>" }, message: /not JSON/ },
  { path: "/json/version", reply: { body: "{}" }, message: /names no WebSocket address/ },
  { path: "/json/version", reply: { body: "null" }, message: /names no WebSocket address/ },
  { path: "/json/version", reply: { status: 404 }, message: /answered 404/ },
  { path: "/json/list", reply: { body: "{}" }, message: /no list of pages/ },
];

async function assertBadAnswer({ path, reply, message }: BadAnswer, ms = 5000): Promise<void> {
  using given = await endpoint({ [path]: () => reply });
  await assertRefused(pageAtEndpoint(given.url, { ms }), "endpoint-failed", message);
}

test("an answer that is too large, that is no JSON or no browser's, fails", async () => {
  for (const bad of BAD_ANSWERS) await assertBadAnswer(bad);
  assert.equal(BAD_ANSWERS.length, 6);
});

test("a server that switches protocols instead of answering fails, and does not hang", async () => {
  const server = createServer();
  server.on("request", (request, response) => { response.socket?.end("HTTP/1.1 101 Switching Protocols\r\nUpgrade: x\r\nConnection: Upgrade\r\n\r\n"); });
  const port = await listening(server);
  await assertRefused(pageAtEndpoint(`http://127.0.0.1:${port}`, { ms: Infinity }), "endpoint-failed", /closed/);
  shut(server);
});

test("an answer that never ends is given up after the time of a question", async () => {
  const endless: Reply = { body: "{", isEndless: true };
  await assert.doesNotReject(assertBadAnswer({ path: "/json/version", reply: endless, message: /did not answer within 300 ms/ }, 300));
});

test("a time limit of Infinity is no limit", async () => {
  using given = await endpoint();
  const chosen = await pageAtEndpoint(given.url, { ms: Infinity });
  assert.equal(chosen.page.id, "AA11");
});

test("a time limit past what a timer holds does not end the question at once", async () => {
  using given = await endpoint();
  const chosen = await pageAtEndpoint(given.url, { ms: 2 ** 40 });
  assert.equal(chosen.page.id, "AA11");
});

test("nobody listening fails", async () => {
  const gone = await endpoint();
  gone[Symbol.dispose]();
  await assertRefused(pageAtEndpoint(gone.url, BOUND), "endpoint-failed", /nobody answers/);
});

test("a cancelled question says it was cancelled", async () => {
  using given = await endpoint({ "/json/version": () => ({ isEndless: true }) });
  const stop = new AbortController();
  const asked = pageAtEndpoint(given.url, { ms: 30_000, signal: stop.signal });
  setTimeout(() => stop.abort(), 50);
  await assertRefused(asked, "cancelled");
});

const SEVERAL = [
  page("AA11", "https://one.example/a?token=secret#part"), page("BB22", "https://two.example/"), page("CC33", "data:text/html,<p>private</p>"),
  page("DD44", "devtools://devtools/inspector.html"), page("EE55", "chrome-extension://abc/page.html"), page("FF66", "https://frame.example/", "iframe"),
  page("GG77", "https://worker.example/", "service_worker"), page("HH88", "https://two.example/"), page("not an id", "https://odd.example/"), null,
];
const several: Answers = { "/json/list": () => listOf(SEVERAL) };
const CHOICES: PageChoice[] = [
  { id: "AA11", url: "https://one.example/a" }, { id: "BB22", url: "https://two.example/" }, { id: "CC33", url: "data:" }, { id: "HH88", url: "https://two.example/" },
];

function assertAmbiguous(error: ForesayError): true {
  assert.deepEqual([error.code, error.pages], ["page-ambiguous", CHOICES]);
  assert.doesNotMatch(error.message, /secret|private/);
  return true;
}

test("several pages and none named: none is chosen, and each is listed without its query, fragment or title", async () => {
  using given = await endpoint(several);
  await assert.rejects(pageAtEndpoint(given.url, BOUND), assertAmbiguous);
});

async function chosenId(url: string, wanted: string): Promise<string> {
  const chosen = await pageAtEndpoint(url, { ...BOUND, page: wanted });
  return chosen.page.id;
}

test("a page is named by its identifier, or by an address that one page has", async () => {
  using given = await endpoint(several);
  assert.equal(await chosenId(given.url, "BB22"), "BB22");
  assert.equal(await chosenId(given.url, "https://one.example/a?token=secret#part"), "AA11");
  await assertRefused(chosenId(given.url, "https://two.example"), "page-ambiguous");
});

test("a page that is not there, or cannot be chosen, is missing", async () => {
  using given = await endpoint(several);
  for (const wanted of ["ZZ99", "DD44", "https://one.example/a", "not an id"]) await assertRefused(chosenId(given.url, wanted), "page-missing", /no such page/);
  assert.equal(given.asked.length, 8);
});

test("no page open is said", async () => {
  using given = await endpoint({ "/json/list": () => listOf([page("DD44", "devtools://devtools/inspector.html")]) });
  await assertRefused(pageAtEndpoint(given.url, BOUND), "page-missing", /no page is open/);
});

/** What a program run with `through` as its proxy says: the page it chose at `url`, and what a request of the global agent's got. */
async function askedBehindProxy(url: string, through: string): Promise<string> {
  const script = `
    import { get } from "node:http";
    import { pageAtEndpoint } from ${JSON.stringify(new URL("endpoint.ts", import.meta.url).href)};
    const chosen = await pageAtEndpoint(${JSON.stringify(url)}, { ms: 5000 });
    const control = await new Promise((done) => get(${JSON.stringify(`${url}/control`)}, (answer) => { answer.resume(); done(answer.statusCode); }));
    console.log(chosen.page.id, control);`;
  const environment = { ...process.env, NODE_USE_ENV_PROXY: "1", HTTP_PROXY: through, http_proxy: through, NO_PROXY: "", no_proxy: "" };
  const { stdout } = await promisify(execFile)(process.execPath, ["--input-type=module", "--eval", script], { env: environment, cwd: fileURLToPath(new URL(".", import.meta.url)) });
  return stdout.trim();
}

test("a proxy named in the environment never sees the questions", async () => {
  const seen: string[] = [];
  const proxy = createServer((request, response) => { seen.push(request.url ?? ""); response.writeHead(502).end(); });
  const port = await listening(proxy);
  using given = await endpoint();
  const said = await askedBehindProxy(given.url, `http://127.0.0.1:${port}`);
  shut(proxy);
  assert.deepEqual([said, seen], ["AA11 502", [`${given.url}/control`]]);
});
