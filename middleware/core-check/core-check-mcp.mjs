/** The part of the packed package's check (core-check.mjs) that speaks to `foresay mcp` in plain lines of JSON, as no MCP library is installed with the package. */
import assert from "node:assert/strict";

/** Opens `url` over `foresay mcp`, reads the load, closes the session, and ends the server by closing its input. `check` is what core-check.mjs runs and waits with. */
export async function overMcp(url, check) {
  const server = mcpServer(check);
  await server.greet();
  await openReadClose(url, server, check);
  server.run.child.stdin.end();
  assert.equal(await server.run.ended, 0, server.run.err);
  console.log("core-check: foresay mcp opens, reads and closes with no other package");
}

async function openReadClose(url, { run, call }, { below, nothingLeft, onLoad }) {
  const { session, cursor } = await call("open_session", { url, headless: true });
  const { events } = await call("read_speech", { session, cursor, waitMs: 10_000 });
  assert.ok(events.some((event) => event.predictedText?.includes(onLoad)), JSON.stringify(events));
  const started = below(run.child.pid);
  const { closed } = await call("close_session", { session });
  assert.equal(closed, true);
  await nothingLeft(started);
}

/** `foresay mcp` as a process of its own, started and waited for as `check` does it, and what asks it. */
function mcpServer(check) {
  const run = check.processOf(["mcp", ...check.sandbox]);
  return { run, ...speaking(run, check) };
}

/** What greets the server of `run` and calls its tools, waiting as `check` does. */
function speaking(run, check) {
  const send = (message) => run.child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`);
  const ask = asking(run, send, check);
  const greet = () => greeting(ask, send);
  const call = async (name, values) => {
    const { result } = await ask("tools/call", { name, arguments: values });
    assert.ok(result && !result.isError, JSON.stringify(result));
    return result.structuredContent;
  };
  return { greet, call };
}

async function greeting(ask, send) {
  await ask("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "core-check", version: "1" } });
  send({ method: "notifications/initialized" });
}

/** Requests to the server of `run`, written by `send`, numbered, and waited for with `until` and `waitedFor`. */
function asking(run, send, { until, waitedFor }) {
  let id = 0;
  return async (method, parameters) => {
    const asked = (id += 1);
    send({ id: asked, method, params: parameters });
    return await until(() => answerTo(run, asked), () => waitedFor(method, run));
  };
}

/** The answer to the request `id` among what `run` has written, once its whole line is there. */
function answerTo(run, id) {
  const lines = run.out.split("\n").slice(0, -1);
  return lines.map((line) => JSON.parse(line)).find((message) => message.id === id);
}
