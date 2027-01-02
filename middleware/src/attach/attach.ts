/**
 * `foresay attach --cdp <endpoint>`: watches one page of a browser that is open already. A consumer of the public session and nothing more, printed and stopped as
 * `foresay open` is. Ending it detaches: the browser, its profile and its tabs stay.
 */
import { parseArgs } from "node:util";

import { foresay } from "../core.ts";
import { announce, asCommand, drive } from "../open/drive.ts";
import { failure } from "../open/failures.ts";
import type { Command, Ending, Manner, Output, Streams } from "../open/open.types.ts";
import { printable } from "../printable/printable.ts";
import type { ForesayError } from "../session/errors.ts";
import type { EndReason, EventOf, Session } from "../session/session.types.ts";
import type { AttachArguments, AttachLine, ParsedAttach } from "./attach.types.ts";

export const ATTACH_OPTIONS = {
  cdp: { type: "string" },
  page: { type: "string" },
  "no-sweeps": { type: "boolean" },
  lists: { type: "boolean" },
  jsonl: { type: "boolean" },
} as const;

const DETACHED = "detached: the browser, its profile, its tabs and the page are left as they were";

/** What the last line says of a session that ended for another reason than being told to. */
const ENDED: Partial<Record<EndReason, string>> = {
  "page-closed": "the page was closed, so the session has ended. The browser is left as it is",
  "browser-closed": "the browser is gone or cannot be reached, so the session has ended",
};

/**
 * Runs `foresay attach` over `commandLine`, writing to `streams`, and gives the exit code: 0 when the page was closed, 130 after Ctrl+C, 1 for a failure or a browser
 * that is gone, 2 for a wrong command line, an endpoint that is not local, or several pages with none named.
 */
export async function attach(commandLine: string[], streams: Streams = process): Promise<number> {
  return await asCommand(streams, (command) => run(commandLine, command));
}

async function run(commandLine: string[], command: Command): Promise<number> {
  const { asked, problem } = attachArgumentsOf(commandLine);
  if (asked) return await attached(asked, command);
  command.output.say(`foresay: ${printable(problem)}`);
  return 2;
}

/** What `commandLine` asks for, or what is wrong with it. */
function attachArgumentsOf(commandLine: string[]): ParsedAttach {
  try {
    return { asked: read(commandLine), problem: null };
  } catch (error) {
    return { asked: null, problem: (error as Error).message };
  }
}

function read(commandLine: string[]): AttachArguments {
  const { values } = parseArgs({ args: commandLine, options: ATTACH_OPTIONS, strict: true }) as AttachLine;
  const { cdp: endpoint, page, lists = false, jsonl = false } = values;
  if (endpoint === undefined) throw new Error("attach needs --cdp <endpoint>, such as --cdp http://127.0.0.1:9222");
  return { endpoint, page, sweeps: !values["no-sweeps"], lists, jsonl };
}

/** A session on the page `asked` for, driven to its end by `command`. A start that the command's own stop cancelled is no failure, but what it says it left is said. */
async function attached(asked: AttachArguments, command: Command): Promise<number> {
  try {
    return await driven(asked, command);
  } catch (error) {
    return startEnding(command, error as ForesayError);
  }
}

async function driven(asked: AttachArguments, { stop, output }: Command): Promise<number> {
  const { endpoint, page, sweeps } = asked;
  const session = await foresay.connect({ endpoint, page, sweeps, signal: stop.first });
  announceAttached(session, output);
  const code = await drive({ session, asked, stop, output }, MANNER);
  const isBrowserLost = code === 0 && endReason(session) === "browser-closed";
  return isBrowserLost ? 1 : code;
}

function startEnding({ stop, output }: Command, error: ForesayError): number {
  if (!stop.first.aborted) return connectFailure(output, error);
  output.say(printable(error.message));
  return stop.first.reason as number;
}

/** Says on `output` why `error` left nothing watched, and what to do, and gives the exit code. */
function connectFailure(output: Output, error: ForesayError): number {
  if (error.code === "page-ambiguous") return choices(output, error);
  const code = failure(output, error);
  return error.code === "endpoint-not-local" ? 2 : code;
}

/** Lists on `output` the `pages` to choose from, one on each line: their addresses are already without what could hold a secret. */
function choices(output: Output, { pages = [] }: ForesayError): number {
  output.say("foresay: several pages are open, so none is watched:");
  for (const { id, url } of pages) output.say(`  ${printable(id)}  ${printable(url)}`);
  output.say("foresay: Add --page <identifier> to watch one.");
  return 2;
}

/** Says first on `output` which page of `session` is watched, and what is limited in what is heard of it. */
function announceAttached(session: Session, output: Output): void {
  const provenance = session.history().find((event): event is EventOf<"session"> => event.kind === "session");
  const watched = `watching ${session.pages()[0]?.url ?? "a page"}, in a browser of build ${provenance?.browserBuild ?? "unknown"} that was open already`;
  const limited = (provenance?.limitations ?? []).map((limit) => `limited: ${limit}`);
  announce(session, output, { about: [watched, ...limited], toEnd: "press Ctrl+C to detach; the browser stays open" });
}

/** `attach` opens nothing: it only waits for the events. */
const MANNER: Manner = { first: () => new Promise<Ending>(() => {}), since: "Foresay came", keepsBlank: true, last: lastLine };

/** The last line of `session`: why it ended, and whether anything of Foresay's may be left in the page. */
function lastLine(session: Session): string {
  const left = session.history().find((event): event is EventOf<"error"> => event.kind === "error" && event.where === "detach");
  if (left) return `detached, but ${left.message}`;
  return ENDED[endReason(session) ?? "closed"] ?? DETACHED;
}

function endReason(session: Session): EndReason | undefined {
  return session.history().find((event): event is EventOf<"status"> => event.kind === "status" && event.status === "closed")?.reason;
}
