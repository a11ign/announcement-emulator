/** `foresay mcp`: a stdio server for one client, started by it and ended with it. stdout is the protocol's alone, and diagnostics go to stderr. */
import { once } from "node:events";
import { parseArgs } from "node:util";

import { serveStdio, StdioServerTransport } from "@modelcontextprotocol/server/stdio";

import { foresay } from "../core.ts";
import { listenForStop } from "../open/stop.ts";
import { LIMITS } from "./limits.ts";
import type { Host, ServerSettings } from "./mcp.types.ts";
import type { Gone, Read, Serving, Streams } from "./serve.types.ts";
import { serverFor } from "./server.ts";
import { Sessions } from "./sessions.ts";

const OPTIONS = {
  browser: { type: "string" },
  "no-sandbox": { type: "boolean" },
  "max-sessions": { type: "string" },
  "idle-minutes": { type: "string" },
  "max-minutes": { type: "string" },
} as const;

const MINUTE_MS = 60_000;
/** The longest a timer holds, in minutes. */
const MOST_MINUTES = 35_000;

/**
 * Runs the server over `commandLine` until its client goes or a signal comes, and gives the exit code once its sessions are closed. It speaks over the `host`'s
 * streams.
 */
export async function serve(commandLine: string[], host: Host = ownProcess()): Promise<number> {
  const { settings, problem } = read(commandLine);
  if (settings) return await served(settings, host);
  host.stderr.write(`foresay: ${problem}\n`);
  return 2;
}

function ownProcess(): Host {
  const { stdin, stdout, stderr } = process;
  return { stdin, stdout, stderr, launch: foresay.launch };
}

function read(commandLine: string[]): Read {
  try {
    return { settings: settingsFrom(commandLine), problem: null };
  } catch (error) {
    return { settings: null, problem: (error as Error).message };
  }
}

function settingsFrom(commandLine: string[]): ServerSettings {
  const { values } = parseArgs({ args: commandLine, options: OPTIONS, strict: true });
  return {
    ...(values.browser !== undefined && { executablePath: values.browser }),
    sandbox: !values["no-sandbox"],
    maxSessions: counted(values["max-sessions"], "max-sessions", LIMITS.sessions),
    idleMs: counted(values["idle-minutes"], "idle-minutes", LIMITS.idleMinutes) * MINUTE_MS,
    lifeMs: counted(values["max-minutes"], "max-minutes", LIMITS.lifeMinutes) * MINUTE_MS,
    firstListMs: LIMITS.firstListMs,
    loadMs: LIMITS.loadMs,
  };
}

/** The whole number of at least 1 that `given` is for the option `name`, or `otherwise` where it is not given. */
function counted(given: string | undefined, name: string, otherwise: number): number {
  if (given === undefined) return otherwise;
  const count = Number(given);
  if (Number.isSafeInteger(count) && count >= 1 && count <= MOST_MINUTES) return count;
  throw new Error(`--${name} takes a whole number from 1 to ${MOST_MINUTES}`);
}

async function served(settings: ServerSettings, { stdin, stdout, stderr, launch, times }: Host): Promise<number> {
  const sessions = new Sessions({ launch, settings: { ...settings, ...times } });
  const stop = listenForStop();
  const gone = () => stop.readerGone(0);
  stdin.once("end", gone).once("close", gone);
  stdout.on("error", gone);
  const server = listening(sessions, { stdin, stdout, stderr }, gone);
  return await ended({ sessions, server, stop });
}

/**
 * The server of `sessions` over `stdin` and `stdout`, with what goes wrong said on `stderr`. The transport closes itself on a message too long to hold, and then
 * reads no more: `gone` is called for that too.
 */
function listening(sessions: Sessions, { stdin, stdout, stderr }: Streams, gone: Gone) {
  const transport = new StdioServerTransport(stdin, stdout);
  const onerror = (error: Error) => { stderr.write(`foresay: ${error.name}\n`); };
  const server = serveStdio(() => serverFor(sessions), { transport, onerror });
  const closeServer = transport.onclose;
  transport.onclose = () => {
    closeServer?.();
    gone();
  };
  return server;
}

/** Waits for what stops the `serving`, closes what it serves, and gives the exit code. */
async function ended(serving: Serving): Promise<number> {
  try {
    return await closedAfterStop(serving);
  } finally {
    serving.stop.release();
  }
}

async function closedAfterStop({ sessions, server, stop }: Serving): Promise<number> {
  if (!stop.first.aborted) await once(stop.first, "abort");
  await sessions.closeAll();
  await server.close();
  return stop.first.reason as number;
}
