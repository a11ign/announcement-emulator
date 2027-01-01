/**
 * `foresay open <address>`: a consumer of the public session and nothing more. It finds a browser, launches a session, prints its events, navigates and closes.
 */
import { findBrowser } from "../browsers/browsers.ts";
import type { Browser } from "../browsers/browsers.types.ts";
import { foresay } from "../core.ts";
import { LABEL } from "../label.ts";
import { printable } from "../printable/printable.ts";
import type { ForesayError } from "../session/errors.ts";
import type { EventOf, Session } from "../session/session.types.ts";
import { argumentsOf } from "./arguments.ts";
import { drive } from "./drive.ts";
import { DOCTOR, failed, failure } from "./failures.ts";
import type { Command, OpenArguments, Output, Streams } from "./open.types.ts";
import { outputTo } from "./output.ts";
import { listenForStop } from "./stop.ts";

/** Runs `foresay open` over `commandLine`, writing to `streams`, and gives the exit code: 0 when the browser was closed, 130 after Ctrl+C, 1 for a failure, 2 for a wrong command line. */
export async function open(commandLine: string[], streams: Streams = process): Promise<number> {
  const stop = listenForStop();
  const output = outputTo(streams, stop.readerGone);
  try {
    return await run(commandLine, { stop, output });
  } finally {
    await output.flush();
    stop.release();
  }
}

async function run(commandLine: string[], command: Command): Promise<number> {
  const { asked, problem } = argumentsOf(commandLine);
  if (asked) return await browse(asked, command);
  command.output.say(`foresay: ${printable(problem)}`);
  return 2;
}

async function browse(asked: OpenArguments, command: Command): Promise<number> {
  const { browser, problem } = findBrowser({ browser: asked.browser });
  if (!browser) return failed(command.output, `foresay: ${problem}`, DOCTOR);
  if (!asked.browsing.sandbox) command.output.say("foresay: warning: the browser runs without its sandbox. Open only pages you trust.");
  return await launched(asked, browser, command);
}

/** A session in `browser` for what was `asked`, driven to its end. A start that the `command`'s own stop cancelled is no failure. */
async function launched(asked: OpenArguments, browser: Browser, command: Command): Promise<number> {
  try {
    return await driven(asked, browser, command);
  } catch (error) {
    return startEnding(command, error as ForesayError);
  }
}

async function driven(asked: OpenArguments, browser: Browser, { stop, output }: Command): Promise<number> {
  const session = await foresay.launch({ ...asked.browsing, executablePath: browser.path, signal: stop.first });
  announce(session, browser, output);
  return await drive({ session, asked, stop, output });
}

function startEnding({ stop, output }: Command, error: ForesayError): number {
  return stop.first.aborted ? stop.first.reason as number : failure(output, error);
}

/** What the person is told first of `session` and its `browser`, on the stderr of `output`. */
function announce(session: Session, browser: Browser, output: Output): void {
  const provenance = session.history().find((event): event is EventOf<"session"> => event.kind === "session");
  output.say(`foresay: ${LABEL}`);
  output.say(`foresay: browser ${printable(`${browser.name} ${browser.build} at ${browser.path}`)} (chosen by ${browser.chosenBy})`);
  output.say(`foresay: runtime with NVDA ${provenance?.nvda ?? "unknown"}, engine ${provenance?.engine ?? "unknown"}`);
  output.say(`foresay: ${printable(String(provenance?.agreement))}`);
  output.say("foresay: close the browser or press Ctrl+C to end");
}
