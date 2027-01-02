/** A stand-in for a browser's debugging endpoint, for the tests of `connect`: the two questions it is asked, and what was asked. */
import { once } from "node:events";
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";

import type { Answers, Endpoint, Reply } from "./endpoint.test.types.ts";

export const page = (id: string, url: string, type = "page") => ({ id, url, type, title: "a secret title" });
const ONE = [page("AA11", "https://one.example/")];
export const version = (url: unknown): Reply => ({ body: JSON.stringify({ webSocketDebuggerUrl: url }) });
export const listOf = (entries: unknown): Reply => ({ body: JSON.stringify(entries) });
export const browserAt = (port: number) => `ws://127.0.0.1:${port}/devtools/browser/abc-1`;

const portOf = (server: Server): number => (server.address() as AddressInfo).port;

/** A stand-in endpoint: `answers` says what it answers to each path, knowing its own port, and `asked` keeps what it was asked. */
export async function endpoint(answers: Answers = {}): Promise<Endpoint> {
  const asked: string[] = [];
  const server: Server = createServer((request, response) => {
    asked.push(request.url ?? "");
    reply(response, replyTo(request, portOf(server), answers));
  });
  const port = await listening(server);
  return { port, asked, url: `http://127.0.0.1:${port}`, [Symbol.dispose]: () => { shut(server); } };
}

export async function listening(server: Server): Promise<number> {
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  return portOf(server);
}

/** What the endpoint on `port` answers to the request's `url`, from `answers` where they say: the request picks one of the two questions, and never names what is called. */
function replyTo({ url }: IncomingMessage, port: number, answers: Answers): Reply {
  if (url === "/json/version") return answers["/json/version"]?.(port) ?? version(browserAt(port));
  return answers["/json/list"]?.(port) ?? listOf(ONE);
}

function reply(response: ServerResponse, { status = 200, headers = {}, body = "", isEndless }: Reply): void {
  response.writeHead(status, headers);
  if (isEndless) response.write(body);
  else response.end(body);
}

export function shut(server: Server): void {
  server.closeAllConnections();
  server.close();
}
