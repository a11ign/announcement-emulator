/**
 * The endpoint a person gives, resolved once to one browser and one page (A11-1209). Attaching is privileged: only a literal loopback address or `localhost` is asked, no redirect is followed, no proxy
 * is used, and the browser's WebSocket address is built again from that literal address and the path the browser answers with. Two questions are asked, and no more: everything after comes from the engine.
 */
import { lookup } from "node:dns/promises";
import type { ClientRequest, IncomingMessage } from "node:http";

import { cancelled } from "../session/deadline.ts";
import { ForesayError } from "../session/errors.ts";
import type { At, Chosen, Endpoint, ListEntry, Lookup, NamedAddress, PageChoice, QuestionBound, Version, Wanted } from "./endpoint.types.ts";

/** The whole of an address that is taken: anything else, credentials and other hosts among it, does not match. */
const GIVEN = /^(http|ws):\/\/(127\.0\.0\.1|\[::1\]|localhost):(\d{1,5})(\/[^?#]*)?$/i;
const BROWSER_PATH = /^\/devtools\/browser\/[\w-]+$/;
const TARGET_ID = /^[\w-]+$/;
const LOOPBACK = /^(127\.\d{1,3}\.\d{1,3}\.\d{1,3}|::1|\[::1\]|localhost)$/;
const BROWSERS_OWN = /^(devtools|chrome-extension):/i;
const HIGHEST_PORT = 65_535;
const LONGEST_TIMER = 2_147_483_647;
/** The most of an answer that is read: a list of many tabs, their icons in it, is well within it. */
const ANSWER_BYTES = 4 * 1024 * 1024;

const TAKEN = "give http://127.0.0.1:<port>, http://[::1]:<port> or http://localhost:<port> (ws:// too)";

const notLocal = (message: string) => new ForesayError("endpoint-not-local", message);
const failed = (message: string, cause?: unknown) => new ForesayError("endpoint-failed", message, { cause });

/** `address` read as a URL, or null where it is none (`URL.parse` is not in the oldest Node of `engines`). */
const urlOf = (address: string): URL | null => (URL.canParse(address) ? new URL(address) : null);

const everyAddress: Lookup = async (name) => await lookup(name, { all: true });

/** The browser at the endpoint `given`, and its page that `wanted` names. */
export async function pageAtEndpoint(given: string, wanted: Wanted): Promise<Chosen> {
  const endpoint = parseEndpoint(given);
  const at = { host: await literalHost(endpoint.host, wanted.resolve ?? everyAddress), port: endpoint.port };
  const path = browserPath(await question(at, "/json/version", wanted), endpoint);
  const page = choose(choosable(await question(at, "/json/list", wanted)), wanted.page);
  const host = at.host.includes(":") ? `[${at.host}]` : at.host;
  return { address: `ws://${host}:${at.port}${path}`, page };
}

function parseEndpoint(given: string): Endpoint {
  const [, scheme = "", host = "", digits = "", rest = ""] = GIVEN.exec(given) ?? [];
  const port = Number(digits);
  if (!host || port < 1 || port > HIGHEST_PORT) throw notLocal(`the endpoint is not a local one with a port: ${TAKEN}`);
  return { host: host.toLowerCase(), port, path: namedBrowser(scheme.toLowerCase(), rest) };
}

/** The browser that an address of `scheme` with the path `rest` names: none, or the one of a `ws://` address. */
function namedBrowser(scheme: string, rest: string): string | null {
  if (rest === "" || rest === "/") return null;
  if (scheme === "ws" && BROWSER_PATH.test(rest)) return rest;
  throw notLocal(`the endpoint has a path that is not taken: ${TAKEN}`);
}

/** The literal address that `host` is asked at. `localhost`, which `resolve` answers for, must stand for loopback addresses only; its IPv4 one is taken where it has one, where a browser listens. */
async function literalHost(host: string, resolve: Lookup): Promise<string> {
  if (host !== "localhost") return host.replaceAll(/[[\]]/g, "");
  return loopbackAmong(await namesOf(host, resolve));
}

function loopbackAmong(named: NamedAddress[]): string {
  const found = named.map(({ address }) => address);
  const isElsewhere = found.some((address) => !LOOPBACK.test(address));
  if (isElsewhere || found.length === 0) throw notLocal(`localhost does not stand for this machine alone here (${found.join(", ")}): give 127.0.0.1 or [::1]`);
  return found.find((address) => address.includes(".")) ?? "::1";
}

async function namesOf(host: string, resolve: Lookup): Promise<NamedAddress[]> {
  try {
    return await resolve(host);
  } catch (error) {
    throw failed(`${host} could not be resolved`, error);
  }
}

/** What the browser at `at` answers to `path`, read as JSON, within the time of `bound` and unless it is cancelled. */
async function question(at: At, path: string, bound: QuestionBound): Promise<unknown> {
  const late = lateAfter(bound.ms);
  const ends = bound.signal ? AbortSignal.any([bound.signal, late]) : late;
  try {
    return parsed(await answerOf(at, path, ends));
  } catch (error) {
    throw unanswered(error, bound, late);
  }
}

/** Aborted once `ms` have gone, or the longest a timer holds: one asked for longer fires at once, and `Infinity` is no number a timer takes. */
const lateAfter = (ms: number): AbortSignal => AbortSignal.timeout(Math.min(ms, LONGEST_TIMER));

/** What a question that failed with `error` is said to have failed by: its cancel (`signal`), its time of `ms` (`late`), or the answer. */
function unanswered(error: unknown, { ms, signal }: QuestionBound, late: AbortSignal): unknown {
  if (signal?.aborted) return cancelled(signal);
  if (late.aborted) return failed(`the endpoint did not answer within ${ms} ms`);
  return error instanceof ForesayError ? error : failed("nobody answers at the endpoint", error);
}

/** The body of the answer to `path` at `at`. The agent is this question's own, so that a proxy named in the environment never sees it; `signal` gives it up. */
async function answerOf(at: At, path: string, signal: AbortSignal): Promise<string> {
  const { Agent, request } = await import("node:http");
  const asked = request({ host: at.host, port: at.port, path, agent: new Agent(), signal });
  try {
    return await read(await answered(asked));
  } finally {
    asked.destroy();
  }
}

/** Sends `asked` and resolves with its answer as its head comes. A connection that closes with neither an answer nor an error, as after an upgrade nobody asked for, fails. */
function answered(asked: ClientRequest): Promise<IncomingMessage> {
  return new Promise((resolve, reject) => {
    asked.on("response", resolve).on("error", reject).on("close", () => reject(failed("the endpoint closed the connection with no answer")));
    asked.end();
  });
}

/** The body of `answer`, which must be the answer itself: a redirect is an error and is not followed. */
async function read(answer: IncomingMessage): Promise<string> {
  mustBeTheAnswer(answer.statusCode ?? 0);
  const parts: Buffer[] = [];
  let size = 0;
  for await (const part of answer as AsyncIterable<Buffer>) {
    size = within(size + part.length);
    parts.push(part);
  }
  return Buffer.concat(parts).toString("utf8");
}

function mustBeTheAnswer(status: number): void {
  if (status >= 300 && status < 400) throw failed("the endpoint redirects, and a redirect is not followed");
  if (status !== 200) throw failed(`the endpoint is not a browser's: it answered ${status}`);
}

function within(size: number): number {
  if (size > ANSWER_BYTES) throw failed(`the endpoint's answer is larger than ${ANSWER_BYTES} bytes`);
  return size;
}

function parsed(body: string): unknown {
  try {
    return JSON.parse(body);
  } catch (error) {
    throw failed("the endpoint is not a browser's: its answer is not JSON", error);
  }
}

/** The path of the browser that `version` (`/json/version`) names, whose WebSocket address must be on this machine and on the port of `endpoint`, and be the browser that `endpoint` names where it names one. */
function browserPath(version: unknown, endpoint: Endpoint): string {
  const url = webSocketOf(version as Version | null);
  if (!isThatBrowsers(url, endpoint.port)) throw failed("the endpoint names a WebSocket address that is not its own browser's on this machine, and it is not opened");
  if (endpoint.path !== null && endpoint.path !== url.pathname) throw failed("another browser than the one named has this port: the address is a stale one");
  return url.pathname;
}

function isThatBrowsers(url: URL, port: number): boolean {
  const isHere = url.protocol === "ws:" && LOOPBACK.test(url.hostname) && Number(url.port || 80) === port;
  const isBare = !url.username && !url.password && !url.search && !url.hash;
  return isHere && isBare && BROWSER_PATH.test(url.pathname);
}

function webSocketOf(version: Version | null): URL {
  const address = version?.webSocketDebuggerUrl;
  const url = typeof address === "string" ? urlOf(address) : null;
  if (!url) throw failed("the endpoint is not a browser's: it names no WebSocket address");
  return url;
}

/** The pages of `list` (`/json/list`) that can be chosen, of each its identifier and address and nothing else: no frame or worker, and no DevTools window or page of an extension. */
function choosable(list: unknown): PageChoice[] {
  if (!Array.isArray(list)) throw failed("the endpoint is not a browser's: it gives no list of pages");
  return (list as (ListEntry | null)[]).map((entry) => pageOf(entry)).filter((page) => page !== null);
}

function pageOf(entry: ListEntry | null): PageChoice | null {
  const { type, id, url } = entry ?? {};
  const isPage = type === "page" && typeof id === "string" && TARGET_ID.test(id) && typeof url === "string";
  return isPage && !BROWSERS_OWN.test(url) ? { id, url } : null;
}

/** The one page of `pages` that `wanted` names, by identifier or by its whole address; with none wanted, the only one there is. */
function choose(pages: PageChoice[], wanted: string | undefined): PageChoice {
  const named = wanted === undefined ? pages : matching(pages, wanted);
  const [only, second] = named;
  if (only && !second) return only;
  if (only) throw ambiguous(pages);
  throw new ForesayError("page-missing", wanted === undefined ? "no page is open in the browser" : "the browser has no such page");
}

function matching(pages: PageChoice[], wanted: string): PageChoice[] {
  const byId = pages.filter((page) => page.id === wanted);
  const address = urlOf(wanted)?.href;
  return byId.length > 0 ? byId : pages.filter((page) => page.url === wanted || page.url === address);
}

function ambiguous(pages: PageChoice[]): ForesayError {
  const choices = pages.map(({ id, url }) => ({ id, url: shown(url) }));
  const listed = choices.map(({ id, url }) => `${id} ${url}`).join(", ");
  return new ForesayError("page-ambiguous", `several pages are open, and one has to be named by its identifier: ${listed}`, { pages: choices });
}

/** `address` as it is listed to choose by: without credentials, query or fragment, which can hold a secret, and of a `data:` address, which is the page itself, its scheme alone. */
function shown(address: string): string {
  const url = urlOf(address);
  if (!url) return address.split(/[?#]/, 1)[0] ?? "";
  if (url.protocol === "data:") return "data:";
  Object.assign(url, { username: "", password: "", search: "", hash: "" });
  return url.href;
}
