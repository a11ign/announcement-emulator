import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { readPins } from "@a11ign/foresay/integration";
import type { PlaywrightTestConfig } from "@playwright/test";

import { withAnnouncements as announce } from "./config.ts";
import type { WithEnvironmentBody } from "./config.types.ts";
import { RUN_ENV } from "./run.ts";

/** `withAnnouncements` keeps the type of the config it is given; these tests look inside the result, so they ask for the general one. */
const withAnnouncements = (config: PlaywrightTestConfig) => announce(config);

const run = (bundle: string) => JSON.stringify({ bundle, dir: "/tmp/x", marks: ["mark-of-slot-0"], verify: false, sweeps: true });

test("without a bundle the one line says what to run", () => {
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: join(tmpdir(), "no-such-bundle") }, () => {
    assert.throws(() => withAnnouncements({}), /npx foresay install/);
  });
});

test("the config gets a reporter first, and keeps the reporters it had", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle }, () => {
    const config = withAnnouncements({ reporter: [["html", { open: "never" }], ["json"]] });
    const reporters = config.reporter as unknown as [string, unknown?][];
    assert.match(reporters[0]![0], /reporter\.mjs$/);
    assert.deepEqual(reporters.slice(1), [["html", { open: "never" }], ["json"]]);
  });
});

test("a config with no reporter keeps the one Playwright would have used", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, CI: undefined }, () => {
    const reporters = withAnnouncements({}).reporter as unknown as [string][];
    assert.deepEqual(reporters.slice(1), [["list"]]);
  });
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, CI: "1" }, () => {
    const reporters = withAnnouncements({}).reporter as unknown as [string][];
    assert.deepEqual(reporters.slice(1), [["dot"]]);
  });
});

test("a single reporter given as a name or as a pair is kept", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle }, () => {
    assert.deepEqual((withAnnouncements({ reporter: "dot" }).reporter as unknown as unknown[]).slice(1), [["dot"]]);
    assert.deepEqual((withAnnouncements({ reporter: ["html", { open: "never" }] } as unknown as PlaywrightTestConfig).reporter as unknown as unknown[]).slice(1), [["html", { open: "never" }]]);
  });
});

test("the reporter is given the bundle and the options, and nothing about an extension", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle }, () => {
    const options = ((announce({}, { sweeps: false, verify: true }) as PlaywrightTestConfig).reporter as unknown as [string, Record<string, unknown>][])[0]![1];
    assert.deepEqual(options, { bundle, sweeps: false, verify: true });
    const following = ((announce({}, { followNvdaFocus: true }) as PlaywrightTestConfig).reporter as unknown as [string, Record<string, unknown>][])[0]![1];
    assert.equal(following.followNvdaFocus, true);
    const scrolling = ((announce({}, { scrollAsNvda: true }) as PlaywrightTestConfig).reporter as unknown as [string, Record<string, unknown>][])[0]![1];
    assert.equal(scrolling.scrollAsNvda, true);
  });
});

test("in a worker a chromium project is launched with its slot's mark, a port of its own choosing and the accessibility flag, and nothing else is added: no extension, no channel", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: run(bundle), TEST_PARALLEL_INDEX: "0" }, () => {
    const config = withAnnouncements({ use: { launchOptions: { args: ["--mine"] } }, projects: [{ name: "a", use: { browserName: "chromium" } }] });
    const launch = config.use!.launchOptions!;
    assert.deepEqual(launch.args, ["--mine", "--force-renderer-accessibility", "--remote-debugging-port=0", "--foresay-browser=mark-of-slot-0", "--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty"]);
    assert.equal(launch.ignoreDefaultArgs, undefined);
    assert.equal(launch.executablePath, undefined);
    assert.equal(config.use!.channel, undefined);
    assert.equal(config.projects![0]!.use!.launchOptions!.executablePath, undefined);
    assert.deepEqual(config.projects![0]!.use!.launchOptions!.args, ["--force-renderer-accessibility", "--remote-debugging-port=0", "--foresay-browser=mark-of-slot-0", "--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty"]);
  });
});

test("the browser is Playwright's: no launch option names an executablePath or a library path, and the team's own env is kept as it was", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: run(bundle), TEST_PARALLEL_INDEX: "0" }, () => {
    const use = withAnnouncements({ use: { launchOptions: { env: { MINE: "1" } } } }).use!;
    assert.equal(use.launchOptions!.executablePath, undefined);
    assert.deepEqual(use.launchOptions!.env, { MINE: "1" });
    assert.equal(JSON.stringify(use).includes(bundle), false, "nothing in the launch names the bundle");
    assert.equal(JSON.stringify(use).includes("LD_LIBRARY_PATH"), false);
  });
});

/** The `use` a config with the given `use` comes out with in a worker. */
function inWorker(use: NonNullable<PlaywrightTestConfig["use"]>, projects?: PlaywrightTestConfig["projects"]) {
  const bundle = fakeBundle();
  return withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: run(bundle), TEST_PARALLEL_INDEX: "0" }, () => withAnnouncements({ use, projects }));
}

function withEnvironment<T>(environment: Record<string, string | undefined>, body: WithEnvironmentBody<T>): T {
  const before = Object.fromEntries(Object.keys(environment).map((k) => [k, process.env[k]]));
  for (const [k, v] of Object.entries(environment)) { if (v === undefined) delete process.env[k]; else process.env[k] = v; }
  try { return body(); } finally { for (const [k, v] of Object.entries(before)) { if (v === undefined) delete process.env[k]; else process.env[k] = v; } }
}

/** A bundle as `findBundle` knows one: a directory with the manifest. */
function fakeBundle(): string {
  const directory = mkdtempSync(join(tmpdir(), "ae-bundle-"));
  writeFileSync(join(directory, "bundle.json"), "{}");
  return directory;
}

test("a launch is left to the browser the team chose: a headless launch left to Playwright keeps the headless shell, a headed one and a channel or an executablePath are not changed", () => {
  assert.equal(inWorker({}).use!.channel, undefined);
  assert.equal(inWorker({ headless: true }).use!.channel, undefined);
  assert.equal(inWorker({ headless: false }).use!.channel, undefined);
  assert.equal(inWorker({ channel: "chromium" }).use!.channel, "chromium");
  assert.equal(inWorker({ channel: "chrome" }).use!.channel, "chrome");
  const own = inWorker({ launchOptions: { executablePath: "/team/chrome" } });
  assert.equal(own.use!.launchOptions!.executablePath, "/team/chrome");
  assert.equal(own.use!.channel, undefined);
  assert.ok(own.use!.launchOptions!.args!.includes("--foresay-browser=mark-of-slot-0"));
});

test("a channel the team set at the top is seen from a project that sets none, and the project is not given another", () => {
  const config = inWorker({ channel: "msedge" }, [{ name: "a", use: { browserName: "chromium", viewport: { width: 1, height: 1 } } }]);
  assert.equal(config.projects![0]!.use!.channel, undefined);
  assert.equal(config.use!.channel, "msedge");
});

test("a chromium project is given the flags whether or not it shares the config's use with a firefox project, and the firefox project is not", () => {
  const config = inWorker({}, [{ name: "plain" }, { name: "ff", use: { browserName: "firefox" } }, { name: "c", use: { browserName: "chromium" } }]);
  assert.ok(config.use!.launchOptions!.args!.includes("--foresay-browser=mark-of-slot-0"));
  assert.ok(config.projects![2]!.use!.launchOptions!.args!.includes("--foresay-browser=mark-of-slot-0"));
  assert.deepEqual(config.projects![1]!.use, { browserName: "firefox" });
});

test("a config with no `use`, and a project with none in it, are given the flags: without them nothing is predicted and nothing says so", () => {
  const bundle = fakeBundle();
  const flags = ["--force-renderer-accessibility", "--remote-debugging-port=0", "--foresay-browser=mark-of-slot-0", "--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty"];
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: run(bundle), TEST_PARALLEL_INDEX: "0" }, () => {
    assert.deepEqual(withAnnouncements({}).use!.launchOptions!.args, flags);
    const config = withAnnouncements({ projects: [{ name: "plain" }, { name: "ff", use: { browserName: "firefox" } }] });
    assert.deepEqual(config.projects![0]!.use!.launchOptions!.args, flags);
    assert.equal(config.use, undefined, "the firefox project inherits no chromium flag");
    assert.deepEqual(config.projects![1]!.use, { browserName: "firefox" });
  });
});

test("firefox and webkit projects are left as they were", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: run(bundle), TEST_PARALLEL_INDEX: "0" }, () => {
    const config = withAnnouncements({ projects: [{ name: "ff", use: { browserName: "firefox" } }, { name: "wk", use: { browserName: "webkit" } }] });
    assert.deepEqual(config.projects!.map((p) => p.use), [{ browserName: "firefox" }, { browserName: "webkit" }]);
  });
});

test("a project made of a firefox or webkit device is left alone: it is given no chromium flag", () => {
  const firefox = { defaultBrowserType: "firefox" } as NonNullable<PlaywrightTestConfig["use"]>;
  const config = inWorker({}, [{ name: "c", use: { browserName: "chromium" } }, { name: "ff", use: firefox }]);
  assert.ok(config.projects![0]!.use!.launchOptions!.args!.includes("--force-renderer-accessibility"));
  assert.deepEqual(config.projects![1]!.use, firefox);
});

test("outside a worker the launch options are not touched", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: undefined, TEST_PARALLEL_INDEX: undefined }, () => {
    const use = { baseURL: "http://x" };
    assert.deepEqual(withAnnouncements({ use }).use, use);
  });
});

test("the package's pins name the version the bundle is looked up by", () => {
  assert.match(readPins().version, /^\d+\.\d+\.\d+/);
});

test("a project's launchOptions replace the config's, as Playwright merges them: the flags are put on the project's own", () => {
  const config = inWorker({ launchOptions: { executablePath: "/team/chrome" } }, [{ name: "a", use: { browserName: "chromium", launchOptions: { slowMo: 50 } } }]);
  assert.equal(config.projects![0]!.use!.launchOptions!.slowMo, 50);
  assert.deepEqual(config.projects![0]!.use!.launchOptions!.args, ["--force-renderer-accessibility", "--remote-debugging-port=0", "--foresay-browser=mark-of-slot-0", "--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty"]);
});

const FLEET = { width: 1920, height: 1009 };

test("a chromium project that says nothing of its window is given the fleet's", () => {
  const config = inWorker({}, [{ name: "a", use: { browserName: "chromium" } }, { name: "plain" }]);
  assert.deepEqual(config.projects![0]!.use!.viewport, FLEET);
  assert.deepEqual(config.projects![1]!.use!.viewport, FLEET);
  assert.equal(config.use!.viewport, undefined, "a config with projects keeps the size on the projects, where a firefox project does not inherit it");
});

test("a config with no projects is given the fleet's window on its `use`", () => {
  assert.deepEqual(inWorker({}).use!.viewport, FLEET);
  assert.deepEqual(inWorker({ baseURL: "http://x" }).use!.viewport, FLEET);
});

test("the window is the one asked for, and `null` leaves Playwright's own", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: run(bundle), TEST_PARALLEL_INDEX: "0" }, () => {
    const asked = announce({ projects: [{ name: "a" }] } as PlaywrightTestConfig, { viewport: { width: 1280, height: 720 } });
    assert.deepEqual(asked.projects![0]!.use!.viewport, { width: 1280, height: 720 });
    const none = announce({ projects: [{ name: "a" }] } as PlaywrightTestConfig, { viewport: null });
    assert.equal(none.projects![0]!.use!.viewport, undefined);
    assert.equal("viewport" in none.projects![0]!.use!, false);
  });
});

test("a viewport the team wrote down is kept: a project's, the config's, a device's, and `null`", () => {
  const own = { width: 375, height: 667 };
  assert.deepEqual(inWorker({}, [{ name: "a", use: { viewport: own } }]).projects![0]!.use!.viewport, own);
  assert.equal(inWorker({ viewport: own }).use!.viewport, own);
  const device = { defaultBrowserType: "chromium", viewport: { width: 412, height: 915 } } as NonNullable<PlaywrightTestConfig["use"]>;
  assert.deepEqual(inWorker({}, [{ name: "phone", use: device }]).projects![0]!.use!.viewport, { width: 412, height: 915 });
  const off = inWorker({ viewport: null }, [{ name: "a", use: { browserName: "chromium" } }]);
  assert.equal(off.use!.viewport, null, "a team that turned the emulation off at the top is kept off");
  assert.equal(off.projects![0]!.use!.viewport, undefined, "and the project is given no size to put over it");
  assert.equal(inWorker({}, [{ name: "a", use: { viewport: null } }]).projects![0]!.use!.viewport, null);
});

test("a project that reads the config's `use` whole keeps the config's viewport and launch options, and is given the window only where the config has none", () => {
  const withOwn = inWorker({ viewport: { width: 800, height: 600 }, launchOptions: { slowMo: 5 } }, [{ name: "a" }]);
  assert.deepEqual(withOwn.projects![0], { name: "a" });
  const without = inWorker({ launchOptions: { slowMo: 5 } }, [{ name: "a" }]);
  assert.deepEqual(without.projects![0]!.use, { viewport: FLEET });
  assert.equal(without.use!.launchOptions!.slowMo, 5, "the config's launch options still reach the project: the project's `use` holds only the window");
});

test("firefox and webkit projects get no window, and nor does a project that inherits the config's firefox", () => {
  const config = inWorker({}, [{ name: "ff", use: { browserName: "firefox" } }, { name: "wk", use: { browserName: "webkit" } }]);
  assert.deepEqual(config.projects!.map((p) => p.use), [{ browserName: "firefox" }, { browserName: "webkit" }]);
  const inherited = inWorker({ browserName: "firefox" }, [{ name: "a" }]);
  assert.equal(inherited.projects![0]!.use, undefined);
  assert.equal(inherited.use!.viewport, undefined);
});

test("outside a worker no window is set either", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle, [RUN_ENV]: undefined, TEST_PARALLEL_INDEX: undefined }, () => {
    const config = withAnnouncements({ use: { baseURL: "http://x" }, projects: [{ name: "a" }, { name: "b", use: {} }] });
    assert.deepEqual(config.use, { baseURL: "http://x" });
    assert.deepEqual(config.projects!.map((p) => p.use), [undefined, {}]);
  });
});

test("a window that is not a size is refused when the config is wrapped, and the viewport is not passed to the reporter", () => {
  const bundle = fakeBundle();
  withEnvironment({ ANNOUNCEMENT_EMULATOR_BUNDLE: bundle }, () => {
    assert.throws(() => announce({}, { viewport: { width: 0, height: 5 } }), /is not a window size/);
    const options = ((announce({}, { viewport: { width: 1280, height: 720 }, sweeps: false }) as PlaywrightTestConfig).reporter as unknown as [string, Record<string, unknown>][])[0]![1];
    assert.deepEqual(options, { bundle, sweeps: false });
  });
});
