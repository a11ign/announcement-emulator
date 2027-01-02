import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { pathToFileURL } from "node:url";

import { doctorCommand } from "./commands/doctor.ts";
import { testCommandOf } from "./commands/test.ts";

/**
 * `@a11ign/foresay-playwright/facade`: everything the earlier version line of `@a11ign/foresay` gave, for that line's facade (`facade/`) alone to re-export (A11-1208). The facade bears core's name,
 * so it cannot import core itself, and reaches it through here. Every name is core's or this add-on's own object: none is a stand-in.
 * A program of your own imports `@a11ign/foresay` or `@a11ign/foresay-playwright`, not this.
 */
export { withAnnouncements } from "./config.ts";
export type { Options } from "./config.types.ts";
export { readListsAsNvda } from "./lists-as-nvda.ts";
export type { DrainCounts, DrainOptions, DrainResult, EndReason, EventBase, EventDetails, EventKind, EventListener, EventOf, EventPage, EventsOptions, ExpectedSession, ExpectOptions, ForesayErrorCode, GapReason, IncompleteReason, LaunchOptions, Limits, NavigateOptions, Ownership, Provenance, Readiness, Session, SessionEvent, SessionOptions, SessionPage, SessionViewport, StatusName, StopListening, Timeouts, Viewport } from "@a11ign/foresay";
export { EVENT_SCHEMA_VERSION, FLEET_VIEWPORT, foresay, ForesayError, LABEL, parseEvent } from "@a11ign/foresay";
export type { Agreement, BrowserLookup, BundleManifest, DoctorOptions, DrainStats, Figure, Heard, Log, ProjectCheck, RuntimeRecord, ShapeRate, SupportedBuild, SupportedVersions, Where, WorkerOptions, WorkerSession } from "@a11ign/foresay/integration";
export { agreementFor, ANNOTATION, ATTACH_JSON, ATTACH_TEXT, browserArgs, browserVersion, buildFor, BundleMissing, checkViewport, doctor, EVENT_KINDS, evidenceFieldsIn, findBundle, install, loadSupported, observeWorker, parseViewport, percent, readManifest, readPins, shapeRateFor, SOURCE_KEYS, treeSettingNote, withListError } from "@a11ign/foresay/integration";

/** The two commands of the earlier line's `foresay` that are about Playwright. `test` writes a wrapper config that imports from `@a11ign/foresay`, the name such a project installed: with pnpm it cannot resolve the add-on. */
const PLAYWRIGHT_COMMANDS = [testCommandOf("@a11ign/foresay"), doctorCommand];

/**
 * The `foresay` command of the facade, over `argv`, the arguments after the command's name. `test` and `doctor` are the add-on's and give their exit code. `command` is core's command file, which a test replaces.
 * Every other command is core's, run in this process by importing its command file, which reads `process.argv` itself and exits: a signal, such as the Ctrl+C that ends `open`, then reaches it as it does on its own.
 */
export async function runForesay(argv: string[], command: string = coreCommand()): Promise<number | undefined> {
  const [name, ...rest] = argv;
  const own = PLAYWRIGHT_COMMANDS.find((known) => known.name === name);
  if (own) return own.run(rest);
  await import(pathToFileURL(command).href);
  return undefined;
}

/** Core's `foresay` command, as the file Node runs: of the core this add-on depends on, which is installed beneath the facade that has core's name. */
function coreCommand(): string {
  const manifest = createRequire(import.meta.url).resolve("@a11ign/foresay/package.json");
  const { bin } = JSON.parse(readFileSync(manifest, "utf8")) as Record<"bin", Record<"foresay", string>>;
  return join(dirname(manifest), bin.foresay);
}
