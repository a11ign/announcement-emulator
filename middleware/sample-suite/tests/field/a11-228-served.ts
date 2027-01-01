import { createServer, type RequestListener, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";

import { type Browser, type BrowserContext, expect } from "@playwright/test";

import { drawnPage } from "../corpus/clock/drawn-page.ts";
import { DRAWN_BY_THE_WALK, letGo } from "../corpus/clock/page-clock.ts";
import type { Answers, DrawnRun, OnPage, Printing, Served } from "./a11-228-page-clock.types.ts";

/** The route that gives each path of `answers`, by its name without the query, and leaves any other unanswered. */
export const from = (answers: Answers): RequestListener => (request, response) => {
  const answer = answers[(request.url ?? "").slice(1).split("?", 1)[0] ?? ""];
  if (answer) send(response, answer);
};

export const html = (body: string): [string, string] => ["text/html", `<!doctype html><title>clock</title>${body}`];

export const script = (body: string): [string, string] => ["text/javascript", body];

/** Answers `response` with an `answer`: its type and its body. */
export function send(response: ServerResponse, answer: [string, string | Buffer]): void {
  const [type, body] = answer;
  response.writeHead(200, { "content-type": type }).end(body);
}

/**
 * Runs `work` on a page the walk draws, in a browser of its own, started by `playwright` with `commandLine`, with a server that answers by `route`.
 */
export async function onDrawnPage({ playwright, route, commandLine = DRAWN_BY_THE_WALK }: DrawnRun, work: OnPage): Promise<void> {
  const served = await serve(route);
  const browser = await playwright.chromium.launch({ args: commandLine });
  const context = await browser.newContext();
  try {
    await work({ browser, context, url: served.url, page: await drawnPage(context) });
  } finally {
    await close(context, browser, served);
  }
}

/** A server on the loopback that answers each request by `route`. */
export async function serve(route: RequestListener): Promise<Served> {
  const server = createServer(route);
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const close_ = () => {
    server.closeAllConnections();
    server.close();
  };
  return { url: `http://127.0.0.1:${(server.address() as AddressInfo).port}/`, close: close_ };
}

/** Lets the clock of `context` go, and closes its `browser` and what is `served`. */
async function close(context: BrowserContext, browser: Browser, served: Served): Promise<void> {
  await letGo(context);
  await browser.close();
  served.close();
}

/** What `work` printed with `console.log`. */
export async function printedBy(work: Printing): Promise<string[]> {
  const printed: string[] = [];
  const { log } = console;
  console.log = (line: string) => { printed.push(line); };
  const [outcome] = await Promise.allSettled([work()]);
  console.log = log;
  expect(outcome.status).toBe("fulfilled");
  return printed;
}
