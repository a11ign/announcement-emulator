/**
 * `@a11ign/foresay/integration`: what an integration with a test runner uses beside the package's root, and no more. The Playwright files use core through this entry and `core.ts` alone (A11-1208).
 * Nothing reachable from here imports Playwright, types included. It is for integrations: a program that only reads predicted speech has the root.
 * `observeWorker` is the session of one test worker, and `EVENT_KINDS` what it can be listened to for.
 */
export { browserVersion } from "./browsers/browsers.ts";
export type { BrowserLookup } from "./browsers/browsers.types.ts";
export { BundleMissing, findBundle, readManifest } from "./bundle.ts";
export type { BundleManifest } from "./bundle.types.ts";
export { doctor } from "./doctor.ts";
export type { DoctorOptions, Log, ProjectCheck, Where } from "./doctor.types.ts";
export { evidenceFieldsIn } from "./evidence-fields.ts";
export { install } from "./install.ts";
export { ANNOTATION, ATTACH_JSON, ATTACH_TEXT, LABEL } from "./label.ts";
export { browserArgs, treeSettingNote } from "./launch.ts";
export { readPins } from "./pins.ts";
export type { DrainStats, Heard, RuntimeRecord } from "./runtime.types.ts";
export { EVENT_KINDS } from "./session/events.ts";
export { observeWorker } from "./session/expect/worker.ts";
export type { WorkerOptions, WorkerSession } from "./session/expect/worker.types.ts";
export type { Figure } from "./supported.ts";
export { agreementFor, buildFor, loadSupported, percent, shapeRateFor, SOURCE_KEYS, withListError } from "./supported.ts";
export type { Agreement, ShapeRate, SupportedBuild, SupportedVersions } from "./supported.types.ts";
export { checkViewport, FLEET_VIEWPORT, parseViewport } from "./viewport.ts";
export type { Viewport } from "./viewport.types.ts";
