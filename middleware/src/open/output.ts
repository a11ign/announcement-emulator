/** The two streams of the command: what is predicted on stdout, and everything for a person on stderr where stdout is events. */
import { setTimeout as sleep } from "node:timers/promises";

import type { Output, StdoutClosed, Streams } from "./open.types.ts";

/** How long the end waits for a reader that takes nothing. */
const FLUSH_MS = 2000;

/** The command's two streams; `closed` is told when stdout takes no more, and whether that is a failure and not only a reader that went. A write after the reader of stdout has gone (`foresay open ... | head`) is dropped. */
class TwoStreams implements Output {
  private isGone = false;
  private readonly streams: Streams;

  constructor(streams: Streams, closed: StdoutClosed) {
    this.streams = streams;
    streams.stdout.on("error", (error: NodeJS.ErrnoException) => {
      this.isGone = true;
      const isFailure = error.code !== "EPIPE";
      if (isFailure) this.say(`foresay: stdout could not be written: ${error.message}`);
      closed(isFailure);
    });
    streams.stderr.on("error", () => {});
  }

  write(line: string): Promise<void> {
    return this.isGone ? Promise.resolve() : written(this.streams.stdout, `${line}\n`);
  }

  say(line: string): void {
    this.streams.stderr.write(`${line}\n`);
  }

  async flush(): Promise<void> {
    const out = this.isGone ? Promise.resolve() : written(this.streams.stdout, "");
    const both = Promise.all([out, written(this.streams.stderr, "")]);
    await Promise.race([both, sleep(FLUSH_MS, undefined, { ref: false })]);
  }
}

/** Resolves once `text`, and what was written to `stream` before it, has been handed on or refused. */
function written(stream: NodeJS.WritableStream, text: string): Promise<void> {
  return new Promise((resolve) => { stream.write(text, () => resolve()); });
}

/** The output to `streams`; `closed` is called when the reader of stdout has gone. */
export function outputTo(streams: Streams, closed: StdoutClosed): Output {
  return new TwoStreams(streams, closed);
}
