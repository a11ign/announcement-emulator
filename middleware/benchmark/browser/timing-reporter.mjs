/**
 * Placed after Foresay's reporter (A11-1202): by the time its `onEnd` runs, the reports are made. It keeps when each test ran, when the reports were finished and what Foresay predicted for each test.
 */
import { readFileSync, writeFileSync } from "node:fs";

/** The words of the predictions `attachment` holds, or none where it is not Foresay's report. */
function predicted(attachment) {
  if (attachment.contentType !== "application/json") return [];
  const text = attachment.body ?? (attachment.path ? readFileSync(attachment.path) : "{}");
  return (JSON.parse(String(text)).predictedSpeech ?? []).map((each) => each.text);
}

export default class TimingReporter {
  #out;
  #tests = [];

  /** `options` holds `out`, the file written at the end. */
  constructor(options) { this.#out = options.out; }

  printsToStdio() { return false; }

  onTestEnd(test, result) { this.#tests.push({ test, result }); }

  onEnd() {
    const reportedAt = Date.now();
    const tests = this.#tests.map(({ test, result }) => {
      const start = result.startTime.getTime();
      return { title: test.title, start, end: start + result.duration, status: result.status, words: result.attachments.flatMap(predicted) };
    });
    writeFileSync(this.#out, JSON.stringify({ reportedAt, tests }));
  }
}
