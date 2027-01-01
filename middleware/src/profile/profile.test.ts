import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, statSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join } from "node:path";
import { test } from "node:test";

import { makeProfile, OWNER_FILE, PROFILE_PREFIX, removeDeadProfiles } from "./profile.ts";
import type { ProfileOwner, Work } from "./profile.types.ts";

/** A profile folder called `name` under `folder` whose owner file says `owner`, or that has none. */
function profile(folder: string, name: string, owner?: unknown): string {
  const made = join(folder, `${PROFILE_PREFIX}${name}`);
  mkdirSync(made);
  if (owner !== undefined) writeFileSync(join(made, OWNER_FILE), typeof owner === "string" ? owner : JSON.stringify(owner));
  return made;
}

/** The number of a process that has ended. */
const ended = (): number => spawnSync(process.execPath, ["-e", ""]).pid;

test("a new profile is this user's alone and names this process and when it started", () => {
  const made = makeProfile();
  assert.ok(basename(made).startsWith("foresay-profile-"));
  assert.equal(statSync(made).mode & 0o777, 0o700);
  const owner = JSON.parse(readFileSync(join(made, OWNER_FILE), "utf8")) as ProfileOwner;
  assert.equal(owner.pid, process.pid);
  assert.match(String(owner.started), /\S/);
  removeDeadProfiles();
  assert.ok(existsSync(made), "a profile of a process that runs stays");
});

test("a start removes the profiles whose owner is gone, and only those", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-profiles-"));
  const gone = profile(folder, "gone", { pid: ended(), started: "1" });
  const reused = profile(folder, "reused", { pid: process.pid, started: "0" });
  const kept = [
    profile(folder, "live", { pid: process.pid, started: null }),
    profile(folder, "unowned"),
    profile(folder, "garbled", "{"),
    profile(folder, "nobody", { pid: 0, started: "1" }),
    profile(folder, "null", null),
  ];
  const other = join(folder, "somebody-else");
  mkdirSync(other);
  writeFileSync(join(other, OWNER_FILE), JSON.stringify({ pid: ended(), started: "1" }));
  const link = join(folder, `${PROFILE_PREFIX}link`);
  symlinkSync(other, link);

  removeDeadProfiles(folder);

  assert.deepEqual([gone, reused].filter((path) => existsSync(path)), []);
  assert.deepEqual([...kept, other, link].filter((path) => !existsSync(path)), []);
});

test("without /proc, an owner in another time zone is still the process that runs", { skip: process.platform === "win32" }, () => {
  asOnAMacInItsZone(() => {
    process.env.TZ = "UTC";
    const made = makeProfile();
    assert.match(readFileSync(join(made, OWNER_FILE), "utf8"), /"started":"[^"]+"/);
    process.env.TZ = "Pacific/Auckland";
    removeDeadProfiles();
    assert.ok(existsSync(made), "a profile of a process that runs stays");
  });
});

/** What `work` does where there is no `/proc` to read and the zone is its own to set; both are put back. */
function asOnAMacInItsZone(work: Work): void {
  const restore = asMac();
  try { work(); } finally { restore(); }
}

function asMac(): Work {
  const { platform } = process, zone = process.env.TZ;
  Object.defineProperty(process, "platform", { value: "darwin" });
  return () => {
    Object.defineProperty(process, "platform", { value: platform });
    if (zone === undefined) Reflect.deleteProperty(process.env, "TZ");
    else process.env.TZ = zone;
  };
}
