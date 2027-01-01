import assert from "node:assert/strict";
import { chmodSync, mkdirSync, mkdtempSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";

import type { SupportedVersions } from "../supported.types.ts";
import { browserVersion, findBrowser, hostLookup } from "./browsers.ts";
import type { BrowserLookup, Check, FindBrowserOptions } from "./browsers.types.ts";

const supported: SupportedVersions = { builds: [{ chromium: "160.0.8195.19", playwright: ["1.66.0"], measured: {} }, { chromium: "153.0.8010.12", playwright: ["1.63.0"], measured: {} }] };
const CHROME = "/opt/google/chrome/chrome", EDGE = "/opt/microsoft/msedge/msedge";

const mac = (files: Record<string, string>) => machine(files, { platform: "darwin", arch: "arm64" });
const find = (lookup: BrowserLookup, over: FindBrowserOptions = {}) => findBrowser({ lookup, supported, ...over });

/** A made-up machine holding `files`, each path with what `--version` says of it, and differing as `over` says. */
function machine(files: Record<string, string>, over: Partial<BrowserLookup> = {}): BrowserLookup {
  return {
    platform: "linux", arch: "x64", env: { PATH: "/usr/local/bin:/usr/bin" }, home: "/home/dev",
    isFile: (path) => Object.hasOwn(files, path), realPath: (path) => path, head: () => "ELF",
    version: (path) => ({ status: 0, out: files[path] ?? "" }),
    ...over,
  };
}

test("with none named, Chrome comes before Chromium and Chromium before Edge, from the PATH and then /opt", () => {
  const all = { "/usr/bin/microsoft-edge": "Microsoft Edge 156.0.3179.54", "/usr/bin/chromium": "Chromium 158.0.1.2 built on Debian", "/usr/local/bin/google-chrome": "Google Chrome 161.0.8219.4" };
  assert.deepEqual(find(machine(all)).browser, { path: "/usr/local/bin/google-chrome", name: "Google Chrome", build: "161.0.8219.4", chosenBy: "search" });
  const withoutChrome = { "/usr/bin/microsoft-edge": all["/usr/bin/microsoft-edge"], "/usr/bin/chromium": all["/usr/bin/chromium"] };
  assert.equal(find(machine(withoutChrome)).browser?.path, "/usr/bin/chromium");
  assert.equal(find(machine({ [EDGE]: "Microsoft Edge 156.0.3179.54" })).browser?.path, EDGE);
  assert.equal(find(machine({ [CHROME]: "Google Chrome 161.0.8219.4" })).browser?.path, CHROME);
});

test("macOS looks in /Applications and ~/Applications, and not on the PATH", () => {
  const home = "/home/dev/Applications/Chromium.app/Contents/MacOS/Chromium";
  assert.equal(find(mac({ [home]: "Chromium 160.0.8195.19", "/usr/bin/google-chrome": "Google Chrome 161.0.8219.4" })).browser?.path, home);
  const edge = "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge";
  assert.equal(find(mac({ [edge]: "Microsoft Edge 156.0.3179.54" })).browser?.path, edge);
  assert.match(find(mac({})).problem ?? "", /\(\/Applications and ~\/Applications\)\. Install Google Chrome, or give the path of Chrome, Chromium or Edge in FORESAY_BROWSER \(or to `foresay open` with --browser\)\.$/);
});

test("a named browser comes before a search: --browser, then FORESAY_BROWSER", () => {
  const files = { [CHROME]: "Google Chrome 161.0.8219.4", "/x/one": "Chromium 160.0.8195.19", "/x/two": "Chromium 159.0.8154.6" };
  const named = machine(files, { env: { FORESAY_BROWSER: "/x/two" } });
  assert.deepEqual([find(named, { browser: "/x/one" }).browser?.path, find(named, { browser: "/x/one" }).browser?.chosenBy], ["/x/one", "--browser"]);
  assert.deepEqual([find(named).browser?.path, find(named).browser?.chosenBy], ["/x/two", "FORESAY_BROWSER"]);
  assert.equal(find(machine(files, { env: { FORESAY_BROWSER: "" } })).browser?.path, CHROME);
});

test("a relative path is read against the working directory", () => {
  const path = resolve("rel/chrome");
  assert.equal(find(machine({ [path]: "Chromium 160.0.8195.19" }), { browser: "rel/chrome" }).browser?.path, path);
});

test("a named browser that cannot be used is refused, and no other is taken in its place", () => {
  const lookup = machine({ [CHROME]: "Google Chrome 161.0.8219.4" });
  const search = find(lookup, { browser: "/no/such" });
  assert.equal(search.browser, null);
  assert.equal(search.problem, "/no/such (from --browser) is not a file: give the path of Chrome, Chromium or Edge in FORESAY_BROWSER (or to `foresay open` with --browser) (on macOS it is inside the application, in Contents/MacOS).");
});

test("a build older than the oldest measured is unsupported, and the oldest itself is not", () => {
  const old = find(machine({ [CHROME]: "Google Chrome 152.9.1.2" }));
  assert.match(old.problem ?? "", /is an unsupported build, Google Chrome 152\.9\.1\.2: Foresay needs Chromium 153 or later\. Update it, or give the path/);
  assert.equal(find(machine({ [CHROME]: "Google Chrome 153.0.1.2" })).browser?.build, "153.0.1.2");
  assert.equal(findBrowser({ lookup: machine({ [CHROME]: "Google Chrome 100.0.1.2" }), supported: { builds: [] } }).browser?.build, "100.0.1.2", "no list, no floor");
});

test("an older browser found first is passed over for a compatible one", () => {
  assert.equal(find(machine({ [CHROME]: "Google Chrome 120.0.1.2", [EDGE]: "Microsoft Edge 156.0.3179.54" })).browser?.path, EDGE);
});

test("a path that is not a browser, and one that does not start, say what to do", () => {
  assert.match(find(machine({ "/usr/bin/firefox": "Mozilla Firefox 140.0.1" }), { browser: "/usr/bin/firefox" }).problem ?? "", /is not Chrome, Chromium or Edge: --version says "Mozilla Firefox 140\.0\.1"\. Give the path of Chrome/);
  const broken = machine({ [CHROME]: "" }, { version: () => ({ status: 127, out: "error while loading shared libraries: libnss3.so" }) });
  assert.match(find(broken).problem ?? "", /^no installed browser can be used\. \/opt\/google\/chrome\/chrome does not start: error while loading shared libraries: libnss3\.so\. Install the libraries it needs, or give the path/);
});

test("a snap is refused by name and never started, however it is reached", () => {
  const started: string[] = [];
  const version = (path: string) => { started.push(path); return { status: 0, out: "Chromium 161.0.1.2" }; };
  const ways: Partial<BrowserLookup>[] = [
    { realPath: () => "/usr/bin/snap" },
    { realPath: () => "/snap/chromium/1/usr/lib/chromium-browser/chrome" },
    { head: () => '#!/bin/sh\nif ! [ -x /snap/bin/chromium ]; then exit 1; fi\nexec /snap/bin/chromium "$@"\n' },
  ];
  for (const way of ways) assert.match(find(machine({ "/usr/bin/chromium-browser": "" }, { version, ...way })).problem ?? "", /\/usr\/bin\/chromium-browser is a snap, .*Install Google Chrome's own package, or give the path/);
  assert.match(find(machine({ "/snap/bin/chromium": "" }, { version }), { browser: "/snap/bin/chromium" }).problem ?? "", /is a snap/);
  assert.deepEqual(started, []);
});

test("a wrapper that only adds the snap folder to its PATH is not a snap", () => {
  const lookup = machine({ [CHROME]: "Google Chrome 161.0.8219.4" }, { head: () => '#!/bin/sh\nexport PATH="$PATH:/snap/bin/"\nexec /opt/google/chrome/chrome-bin "$@"\n' });
  assert.equal(find(lookup).browser?.path, CHROME);
});

test("a relative entry of the PATH gives an absolute path, so that what is started is what was found", () => {
  const path = resolve("chromium");
  assert.equal(find(machine({ [path]: "Chromium 160.0.8195.19" }, { env: { PATH: "." } })).browser?.path, path);
});

test("a browser that does not answer in the time given is stopped", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-browsers-slow-"));
  const slow = join(folder, "slow");
  writeFileSync(slow, "#!/bin/sh\nexec sleep 30\n", { mode: 0o755 });
  assert.equal(browserVersion(slow, 200).status, null);
});

test("a host with no prediction runtime is told which hosts have one", () => {
  for (const [platform, arch] of [["win32", "x64"], ["darwin", "x64"]] as const) {
    assert.equal(find(machine({}, { platform, arch })).problem, `there is no prediction runtime for ${platform}-${arch}. Run Foresay on linux-x64, linux-arm64, darwin-arm64.`);
  }
});

test("Playwright's browser cache is not searched", () => {
  const cached = "/home/dev/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome";
  assert.match(find(machine({ [cached]: "Chromium 160.0.8195.19" })).problem ?? "", /^no Chrome, Chromium or Edge is installed where Foresay looks \(the PATH and \/opt\)/);
});

test("this machine's lookup follows links, reads a wrapper's start and asks a real executable its version", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-browsers-"));
  const script = join(folder, "bin", "chrome-wrapper");
  mkdirSync(dirname(script));
  writeFileSync(script, "#!/bin/sh\necho 'Google Chrome 161.0.8219.4 '\n");
  chmodSync(script, 0o755);
  const link = join(folder, "google-chrome");
  symlinkSync(script, link);
  const lookup = hostLookup({ FORESAY_BROWSER: link }, "linux", "x64");
  assert.deepEqual(findBrowser({ lookup }).browser, { path: link, name: "Google Chrome", build: "161.0.8219.4", chosenBy: "FORESAY_BROWSER" });
  assert.equal(lookup.isFile(folder), false);
  assert.equal(lookup.realPath(link).endsWith("chrome-wrapper"), true);
  assert.match(lookup.head(link), /^#!\/bin\/sh/);
});

test("this machine's lookup takes from the environment the two variables a search reads, and no other", () => {
  const lookup = hostLookup({ PATH: "/usr/bin", FORESAY_BROWSER: "/x/chrome", API_TOKEN: "s3cret" }, "linux", "x64");
  assert.deepEqual(lookup.env, { PATH: "/usr/bin", FORESAY_BROWSER: "/x/chrome" });
});

test("a folder that may not be entered and a browser that may not be read stop nothing", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-browsers-shut-"));
  const shut = join(folder, "shut"), sealed = join(folder, "sealed");
  mkdirSync(shut, { mode: 0o000 });
  writeFileSync(sealed, "#!/bin/sh\n", { mode: 0o111 });
  const lookup = hostLookup({}, "linux", "x64");
  reopening(shut, () => {
    assert.equal(lookup.isFile(join(shut, "chromium")), false);
    assert.equal(lookup.isFile(join(sealed, "chromium")), false);
    assert.equal(lookup.head(sealed), "");
  });
});

/** Runs `check` and then lets `shut` be entered again, so that the run's temporary folder can be removed. */
function reopening(shut: string, check: Check): void {
  try { check(); } finally { chmodSync(shut, 0o700); }
}
