/** For the tests of `foresay mcp`: sessions that stand in for a browser and an engine, and a client that speaks to the server in lines of JSON. */
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { createInterface } from "node:readline";
import { PassThrough } from "node:stream";

import type { LaunchOptions } from "../session/session.types.ts";
import { LIMITS } from "../session/settings.ts";
import { EventStream } from "../session/stream.ts";
import type { Answered, Ask, Behaviour, Call, ClientOptions, Launching, Listed, Response, StandIn, Told } from "./mcp.test.types.ts";
import type { Host } from "./mcp.types.ts";
import { serve } from "./serve.ts";

export const SHOP = "http://shop.test/";

/** A list read from `session`: its `headings`, the time `t` and its `trigger`, which is why it was read. */
export function listed(session: StandIn, { headings, t = 1, trigger = "load" }: Listed): void {
  session.stream.emit({ kind: "list", lists: { headings, links: ["Home, link"] }, counts: {}, trigger, t, page: { id: 1, url: session.open[0]?.url ?? null } });
}

/** A client of a server of its own, with the `options` of the server and of what its stand-in sessions do. */
export async function client(options: ClientOptions = {}) {
  const sessions: StandIn[] = [], launched: LaunchOptions[] = [];
  const launch = async (asking: LaunchOptions) => {
    launched.push(asking);
    if (options.launch) return await options.launch(asking);
    sessions.push(standIn(options));
    return sessions.at(-1) as StandIn;
  };
  const wire = connected({ ...options, launch });
  const hello = await greeted(wire);
  return { ...wire, ...calls(wire.ask, sessions), hello, sessions, launched };
}

export function standIn(behaviour: Behaviour = {}): StandIn {
  const id = randomUUID();
  const stream = new EventStream(id, { ...LIMITS, history: behaviour.history ?? LIMITS.history });
  const page = { id: 1, url: "about:blank" };
  const session = { id, stream, open: [page], isClosed: false } as Partial<StandIn> as StandIn;
  return Object.assign(session, asked(session, behaviour), told(session));
}

/** What the server asks of `session`, answered as `behaviour` says. */
function asked(session: StandIn, behaviour: Behaviour): Partial<StandIn> {
  return {
    history: () => session.stream.history(),
    on: (kind, listener) => session.stream.on(kind, listener as never),
    pages: () => session.open.map((page) => ({ ...page, managed: true })),
    ...done(session, behaviour),
  };
}

/** What the server has `session` do, as `behaviour` says. */
function done(session: StandIn, behaviour: Behaviour): Partial<StandIn> {
  return {
    async navigate(url) {
      for (const page of session.open) page.url = url;
      await behaviour.navigate?.(session, url);
    },
    drain: async () => ({ complete: true, incomplete: [], ...(await behaviour.drain?.(session)) }) as never,
    async close() { Object.assign(session, { isClosed: true }); },
  };
}

/** What a test makes `session` hear. */
function told(session: StandIn): Pick<StandIn, "say" | "die"> {
  return {
    say: (text, cause = "focus") => session.stream.emit({ kind: "speech", text, utterances: [text], cause, page: { id: 1, url: session.open[0]?.url ?? null }, t: Date.now() }),
    die: (reason) => { session.stream.emit({ kind: "status", status: "closed", reason }); },
  };
}

async function greeted(wire: ReturnType<typeof connected>): Promise<Response> {
  const hello = await wire.ask("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "test", version: "1" } });
  wire.send({ method: "notifications/initialized" });
  return hello;
}

/** A server over streams of its own, started as `launching` says, and the lines to and from it. */
function connected(launching: Launching) {
  const stdin = new PassThrough(), stdout = new PassThrough();
  const exit = started(launching, { stdin, stdout });
  const leave = async () => {
    stdin.end();
    return await exit;
  };
  return { ...spoken(stdin, stdout), leave, exit };
}

/** The requests written to `stdin`, numbered, each with its answer from `stdout`. */
function spoken(stdin: PassThrough, stdout: PassThrough) {
  const lines = answered(stdout);
  const send = (message: object) => { stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`); };
  let id = 0;
  const ask: Ask = async (method, parameters) => {
    const answer = lines.answerTo(id += 1);
    send({ id, method, params: parameters });
    return await answer;
  };
  return { send, ask, said: lines.said, lastId: () => id };
}

async function started({ argv = [], times, launch }: Launching, streams: Pick<Host, "stdin" | "stdout">): Promise<number> {
  return await serve(argv, { ...streams, stderr: new PassThrough(), launch, ...(times && { times }) });
}

/** The lines the server wrote on `stdout`, and the answer to each request among them. */
function answered(stdout: PassThrough) {
  const said: string[] = [], answers = new Map<number, Answered>();
  createInterface({ input: stdout }).on("line", (line) => {
    said.push(line);
    const response = JSON.parse(line) as Response;
    answers.get(response.id ?? -1)?.(response);
  });
  const answerTo = async (id: number) => await new Promise<Response>((resolve) => { answers.set(id, resolve); });
  return { said, answerTo };
}

function calls(ask: Ask, sessions: StandIn[]) {
  const call = async (name: string, values: object = {}): Promise<Told> => {
    const { result, error } = await ask("tools/call", { name, arguments: values });
    assert.ok(result?.structuredContent, JSON.stringify(error));
    return { ...result.structuredContent, isError: result.isError ?? false };
  };
  return { call, open: opening(call, sessions) };
}

/** Opens a session on a URL by `call`, and gives it, the last of `sessions`, with what the server answered for it. */
function opening(call: Call, sessions: StandIn[]) {
  return async (url = SHOP) => {
    const answer = await call("open_session", { url });
    const session = sessions.at(-1);
    assert.ok(session && answer.session === session.id, JSON.stringify(answer));
    return { session, answer };
  };
}
