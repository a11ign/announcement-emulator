import { tmpdir } from "node:os";

import { findBrowser } from "../browsers/browsers.ts";
import { BundleMissing, findBundle } from "../bundle.ts";
import { readPins } from "../pins.ts";
import { checkViewport, FLEET_VIEWPORT } from "../viewport.ts";
import type { Viewport } from "../viewport.types.ts";
import { cancelled } from "./deadline.ts";
import { ForesayError } from "./errors.ts";
import type { ExpectSettings } from "./expect/expect.types.ts";
import type { Settings } from "./launch.types.ts";
import type { ExpectOptions, LaunchOptions, Limits, SessionOptions, Timeouts } from "./session.types.ts";
import type { ConnectSettings } from "./settings.types.ts";

export const LIMITS: Limits = { history: 1000, queue: 10_000 };

const TIMEOUTS: Timeouts = { engine: 30_000, browser: 30_000, page: 30_000, navigate: 30_000, drain: 60_000, close: 5000 };

/** What the `options` of a launch come to, refused before anything is started. */
export function settingsOf(options: LaunchOptions): Settings {
  mustBeChromium(options.browser);
  mustNotBeCancelled(options);
  const { headless = false, sandbox = true } = options;
  const found = { executable: executableOf(options), viewport: viewportOf(options) };
  return { ...found, headless, sandbox, recording: options.recording, ...shared(options) };
}

/** What the `options` for a browser that is open already come to, refused before anything is asked or started. */
export function connectSettingsOf(options: SessionOptions): ConnectSettings {
  mustNotBeCancelled(options);
  return shared(options);
}

/** What the `options` for a browser somebody else launches come to, refused before anything is started. */
export function expectSettingsOf(options: ExpectOptions): ExpectSettings {
  mustNotBeCancelled(options);
  return { profiles: options.profiles ?? tmpdir(), ...shared(options) };
}

function mustNotBeCancelled({ signal }: SessionOptions): void {
  if (signal?.aborted) throw cancelled(signal);
}

function shared(options: SessionOptions): Pick<Settings, "bundle" | "sweeps" | "signal" | "limits" | "timeouts"> {
  const { sweeps = true, signal } = options;
  return { bundle: bundleOf(options), sweeps, signal, limits: { ...LIMITS, ...options.limits }, timeouts: { ...TIMEOUTS, ...options.timeouts } };
}

function mustBeChromium(browser = "chromium"): void {
  if (browser !== "chromium") throw new ForesayError("browser-missing", `${browser} is not supported: Foresay runs in Chromium`);
}

/** The browser `executablePath` names; else the one `foresay doctor` would say: `FORESAY_BROWSER`, or the first compatible one installed. */
function executableOf({ executablePath }: LaunchOptions): string {
  if (executablePath) return executablePath;
  const { browser, problem } = findBrowser();
  if (browser) return browser.path;
  throw new ForesayError("browser-missing", problem);
}

export function bundleOf({ bundle }: SessionOptions): string {
  const { version } = readPins();
  const found = bundle ?? findBundle(version);
  if (found) return found;
  throw new ForesayError("engine-missing", new BundleMissing(version).message.replace(/^foresay: /, ""));
}

/** The size `options` ask for; without one, the measured size where there is no window, and else the window's own. */
function viewportOf(options: LaunchOptions): Viewport | null {
  if (options.viewport) return checkViewport(options.viewport);
  return options.headless ? FLEET_VIEWPORT : null;
}
