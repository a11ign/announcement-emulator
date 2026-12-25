// The one reading of a process's resident memory, for the corpus walk's probe (memory.ts, A11-940) and the join check of saved pages (agreement/frozen_join.mjs, A11-838).
// It is here because the suite is copied elsewhere to be run (agreement/dev_loop.sh, production_exam.sh), and a copy holds nothing of agreement/.
import { readFileSync } from "node:fs";
import path from "node:path";

const KB_PER_MB = 1024;

/**
 * The resident memory of a process in MB, which is what the worker's own limit reads (its working set), or null where the process has gone.
 * `root` is where the processes are listed, `/proc` but in a test.
 */
export function residentMb(pid, root = "/proc") {
  try { return Math.round(Number(/^VmRSS:\s+(\d+) kB/m.exec(readFileSync(path.join(root, String(pid), "status"), "utf8"))[1]) / KB_PER_MB); } catch { return null; }
}
