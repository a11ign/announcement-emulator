/** The failed state: one sentence for what failed, and one for what to do. */
import { printable } from "../printable/printable.ts";
import type { ForesayError } from "../session/errors.ts";
import type { Output } from "./open.types.ts";

export const DOCTOR = "`npx foresay doctor` says what Foresay finds on this machine.";

/** What to do about each family of failure, by the start of its code. The first that fits is used. */
const REMEDIES: [string, string][] = [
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
