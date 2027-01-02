/** The failed state: one sentence for what failed, and one for what to do. */
import { printable } from "../printable/printable.ts";
import type { ForesayError } from "../session/errors.ts";
import type { Output } from "./open.types.ts";

export const DOCTOR = "`npx foresay doctor` says what Foresay finds on this machine.";

/** What to do about each family of failure, by the start of its code. The first that fits is used. */
const REMEDIES: [string, string][] = [
  ["endpoint-not-local", "Give --cdp an address of this machine with its port, such as --cdp http://127.0.0.1:9222."],
  ["endpoint-", "Check that the browser was started with --remote-debugging-port and a profile folder of its own, and that --cdp names that port."],
  ["page-missing", "Open the page in that browser, or name one that is open with --page."],
  ["browser-sandbox", "Set up the sandbox, or run with --no-sandbox for pages you trust."],
  ["browser-", `Name another browser with --browser. ${DOCTOR}`],
  ["engine-", `Run \`npx foresay install\`. ${DOCTOR}`],
  ["navigation-", "Check the address, and that its server is running."],
  ["recording-", "Name another file with --output, or replace the file with --force."],
];

export function failure(output: Output, error: ForesayError): number {
  const { code: thrown = "" } = error;
  const remedy = REMEDIES.find(([code]) => thrown.startsWith(code))?.[1] ?? DOCTOR;
  return failed(output, error.message, remedy);
}

/** Says on `output` `what` failed and its `remedy`, and gives the exit code of a failure. */
export function failed(output: Output, what: string, remedy: string): number {
  output.say(printable(what));
  output.say(`foresay: ${remedy}`);
  return 1;
}
