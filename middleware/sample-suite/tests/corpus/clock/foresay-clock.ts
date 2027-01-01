import net from "node:net";
import { createInterface } from "node:readline";

import type { Answered, Foresay } from "./foresay-clock.types.ts";

/** The socket on which the runtime of the worker marked `mark` listens for the page's time (runtime/page_clock.py). Each line sent is answered by one, once the runtime has nothing left to do at that time. */
export function reachForesay(mark: string): Promise<Foresay> {
  return new Promise((resolve, reject) => {
    const socket = net.connect(`/tmp/ae-clock-${mark}.sock`);
    socket.once("error", reject);
    socket.once("connect", () => resolve(overSocket(socket)));
  });
}

/** Foresay as it is reached by `socket`. */
function overSocket(socket: net.Socket): Foresay {
  const waiting: Answered[] = [];
  createInterface({ input: socket }).on("line", () => waiting.shift()?.done()).on("error", ignore);
  socket.on("error", ignore).once("close", () => { for (const each of waiting.splice(0)) each.failed(closed()); });
  const tell = (time: number | null) => new Promise<void>((done, failed) => {
    if (socket.destroyed) return failed(closed());
    waiting.push({ done, failed });
    socket.write(`${JSON.stringify({ now: time })}\n`);
  });
  return { tell, end: () => socket.destroy() };
}

/** A runtime that has gone answers nothing: what waits for it fails, as does all that is told after. */
const closed = () => new Error("Foresay's clock socket closed");

/** An error of the socket is told as its close. */
const ignore = () => {};
