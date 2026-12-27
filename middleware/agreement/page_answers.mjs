// A11-1052: what the checks that load one page after another share (frozen_join.mjs, exam_page_check.mjs, the login check of production_exam.py). Such a check mostly waits for its page, so how many run at once is bounded
// by free memory and not by the cores the board leases. Each answer is saved as it ends, so that a stopped run goes on where it was.
import { existsSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { freemem } from "node:os";

export const MOST_PAGES_AT_ONCE = 8;
const PAGE_BYTES = 1.5 * 1024 ** 3;      // a browser and its page at its worst: the join check refuses a renderer past 1200 MB

export function pagesAtOnce(freeBytes = freemem()) { return Math.max(1, Math.min(MOST_PAGES_AT_ONCE, Math.floor(freeBytes / PAGE_BYTES))); }

/** The answers `file` holds of an earlier, stopped run, or none where it is older than `source`, the file the pages were named in: they are of other pages. */
export function savedAnswers(file, source) {
  if (!file || !existsSync(file) || (source && statSync(file).mtimeMs < statSync(source).mtimeMs)) return {};
  return JSON.parse(readFileSync(file, "utf8"));
}

/** Writes the answers whole, so that a run stopped here leaves the last whole file. */
export function saveAnswers(file, answers) {
  if (!file) return;
  writeFileSync(`${file}.partial`, `${JSON.stringify(answers, null, 1)}\n`);
  renameSync(`${file}.partial`, file);
}
