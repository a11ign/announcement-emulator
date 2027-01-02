/**
 * A folder of this process's alone (mode 0700) for the engine's rows, removed as its user is done with it and as the process ends. A process that was killed leaves
 * its folder, and the next one removes it.
 */
import { mkdtempSync, readdirSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { printable } from "../printable/printable.ts";
import { atProcessEnd } from "../session/at-process-end.ts";
import type { PrivateFolder } from "./private-folder.types.ts";

export const FOLDER_PREFIX = "foresay-recording-";

export function privateFolder(): PrivateFolder {
  removeDeadFolders();
  const path = mkdtempSync(join(tmpdir(), `${FOLDER_PREFIX}${process.pid}-`));
  const remove = () => { rmSync(path, { recursive: true, force: true }); };
  const forget = atProcessEnd(remove);
  return { path, remove: () => { forget(); remove(); } };
}

/** Removes the folders of this user under `folder` whose process is gone. One that cannot be removed does not stop a start. */
export function removeDeadFolders(folder = tmpdir()): void {
  for (const name of readdirSync(folder)) {
    const pid = Number(new RegExp(`^${FOLDER_PREFIX}(\\d+)-`).exec(name)?.[1]);
    if (pid && isOurs(join(folder, name)) && !isAlive(pid)) removeLeft(join(folder, name));
  }
}

const isOurs = (path: string): boolean => statSync(path, { throwIfNoEntry: false })?.uid === process.getuid?.();

function isAlive(pid: number): boolean {
  try { return process.kill(pid, 0); } catch (error) { return (error as NodeJS.ErrnoException).code !== "ESRCH"; }
}

function removeLeft(path: string): void {
  try {
    rmSync(path, { recursive: true, force: true });
  } catch (error) {
    process.stderr.write(`foresay: an old recording folder at ${printable(path)} could not be removed: ${printable(String(error))}\n`);
  }
}
