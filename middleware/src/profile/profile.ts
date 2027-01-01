/**
 * The browser profile of a session: a folder of its own under the temporary folder, with a file naming the process that owns it. A start removes the folders whose
 * owner is gone, as a command that was killed leaves one. A folder without the owner file, or of another user, is left alone.
 */
import { spawnSync } from "node:child_process";
import { lstatSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import type { ProfileOwner } from "./profile.types.ts";

export const PROFILE_PREFIX = "foresay-profile-";
export const OWNER_FILE = "foresay-owner.json";

/** A new profile, mode 0700, owned by this process. The dead ones are removed first. */
export function makeProfile(): string {
  removeDeadProfiles();
  const profile = mkdtempSync(join(tmpdir(), PROFILE_PREFIX));
  const owner: ProfileOwner = { pid: process.pid, started: startOf(process.pid) };
  writeFileSync(join(profile, OWNER_FILE), JSON.stringify(owner), { mode: 0o600 });
  return profile;
}

/** Removes the profiles under `folder` whose owner is gone. */
export function removeDeadProfiles(folder = tmpdir()): void {
  const names = readdirSync(folder).filter((name) => name.startsWith(PROFILE_PREFIX));
  for (const name of names) removeIfDead(join(folder, name));
}

/** One at `profile` that cannot be removed does not stop a start. */
function removeIfDead(profile: string): void {
  try {
    const owner = ownerOf(profile);
    if (owner && isGone(owner)) removeProfile(profile);
  } catch (error) {
    process.stderr.write(`foresay: an old profile at ${profile} could not be removed: ${String(error)}\n`);
  }
}

export function removeProfile(profile: string): void {
  rmSync(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 });
}

/** The owner that the folder at `profile` names, where it is a folder of this user and not a link, and names one. */
function ownerOf(profile: string): ProfileOwner | null {
  const found = lstatSync(profile, { throwIfNoEntry: false });
  const isOurs = found?.isDirectory() === true && found.uid === process.getuid?.();
  return isOurs ? ownerIn(join(profile, OWNER_FILE)) : null;
}

/** The owner the file at `path` names, or null where there is no such file or it names none. */
function ownerIn(path: string): ProfileOwner | null {
  try {
    return asOwner(JSON.parse(readFileSync(path, "utf8")));
  } catch {
    return null;
  }
}

function asOwner(value: unknown): ProfileOwner | null {
  const owner = value as ProfileOwner | null;
  return Number.isSafeInteger(owner?.pid) && Number(owner?.pid) > 0 ? owner : null;
}

/** Whether the process `pid` that was started at `started` has ended: none has its number, or another one, started at another time, does. */
function isGone({ pid, started }: ProfileOwner): boolean {
  if (!exists(pid)) return true;
  const now = startOf(pid);
  return now !== null && started !== null && now !== started;
}

function exists(pid: number): boolean {
  try { return process.kill(pid, 0); } catch (error) { return (error as NodeJS.ErrnoException).code !== "ESRCH"; }
}

/** When the process numbered `pid` started, as this system says it, or null where it does not say. */
function startOf(pid: number): string | null {
  return process.platform === "linux" ? startInProc(pid) : startByPs(pid);
}

/** The 22nd field of `/proc/<pid>/stat`, of the process `pid`. The second is the command's name in brackets, which may hold spaces, so the fields are counted from its end. */
function startInProc(pid: number): string | null {
  try {
    const stat = readFileSync(`/proc/${pid}/stat`, "utf8");
    return stat.slice(stat.lastIndexOf(")") + 2).split(" ", 20)[19] ?? null;
  } catch {
    return null;
  }
}

function startByPs(pid: number): string | null {
  const said = spawnSync("ps", ["-o", "lstart=", "-p", String(pid)], { encoding: "utf8", env: sameForEveryCaller() });
  return said.status === 0 && said.stdout.trim() ? said.stdout.trim() : null;
}

/** The environment in which `ps` writes a time the same for every caller, whatever their zone and language. */
function sameForEveryCaller(): NodeJS.ProcessEnv {
  return { ...process.env, TZ: "UTC", LC_ALL: "C" };
}
