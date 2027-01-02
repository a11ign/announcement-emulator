/**
 * The errors of the tools. Each message comes from the table here, by its code, and never from what was thrown: that text can hold an address, a path or what a
 * browser printed.
 */
import { ForesayError } from "../session/errors.ts";
import type { Failed, FailureOptions, Problem } from "./mcp.types.ts";

const DOCTOR = "Ask the person to run `npx foresay doctor`, which says what Foresay finds on this machine.";

/** By code, or by `code:why` where one code has two causes. The first entry whose key starts the code is used. */
const PROBLEMS: [string, Problem][] = [
  ["unavailable:not-read", { message: "The lists of the page are not read yet.", whatToDo: "Ask again." }],
  ["unavailable:no-focus", { message: "No speech for a focus change has been predicted.", whatToDo: "Ask again after the focus has moved on the page." }],
  ["unknown-session", { message: "There is no session with that identifier.", whatToDo: "Open one with open_session." }],
  ["session-ended", { message: "The session has ended.", whatToDo: "Close it with close_session, and open another." }],
  ["too-many-sessions", { message: "There are as many sessions as the server allows.", whatToDo: "Close one with close_session." }],
  ["timeout", { message: "It took too long.", whatToDo: "Ask again." }],
  ["cancelled", { message: "The call was cancelled.", whatToDo: "Ask again if it is still wanted." }],
  ["closed", { message: "The session is closed.", whatToDo: "Open another with open_session." }],
  ["browser-timeout", { message: "The browser, or the page's server, did not answer in time.", whatToDo: "Check that the page's server answers, and ask again." }],
  ["browser-sandbox", { message: "The browser cannot make its sandbox on this machine.", whatToDo: "The person can set up the sandbox, or add --no-sandbox to the server's command for pages they trust." }],
  ["browser-", { message: "The browser could not be started, or it stopped.", whatToDo: `Without a display, ask for headless: true. ${DOCTOR}` }],
  ["engine-", { message: "Foresay's runtime could not be started, or it stopped.", whatToDo: `Ask the person to run \`npx foresay install\`. ${DOCTOR}` }],
  ["navigation-", { message: "The page could not be loaded.", whatToDo: "Check the address, and that its server is running." }],
  ["page-", { message: "The page could not be watched.", whatToDo: "Ask again." }],
];

const OTHER: Problem = { message: "The call failed.", whatToDo: DOCTOR };

/** A failure of a tool: its `code`, and `why` where one code has several causes. */
export class ToolFailureError extends Error {
  readonly code: string;
  readonly why: string | undefined;

  constructor(code: string, options: FailureOptions = {}) {
    super(options.why ? `${code}:${options.why}` : code, options);
    this.name = "ToolFailureError";
    this.code = code;
    this.why = options.why;
  }
}

/** The fields of the answer that says `error`. */
export function failureAnswer(error: unknown): Failed {
  const code = error instanceof ToolFailureError || error instanceof ForesayError ? error.code : "failed";
  const why = error instanceof ToolFailureError ? error.why : undefined;
  const key = why ? `${code}:${why}` : code;
  const problem = PROBLEMS.find(([start]) => key.startsWith(start))?.[1] ?? OTHER;
  return { code, ...(why && { why }), ...problem };
}
