/**
 * The made pages of the browser half, each under its case's name (A11-1202). `PORT` says where.
 */
import { createServer } from "node:http";

import { SECOND_PAGE } from "../made-pages.mjs";
import { BROWSER_CASES } from "./cases.mjs";

const named = { second: () => SECOND_PAGE, ready: () => "ready" };

createServer((request, response) => {
  const [, name = "", part = "page"] = new URL(request.url ?? "/", "http://made").pathname.split("/", 3);
  const page = named[name] ?? BROWSER_CASES[name]?.[part];
  response.writeHead(page ? 200 : 404, { "content-type": "text/html; charset=utf-8" });
  response.end(page ? page() : "");
}).listen(Number(process.env.PORT), "127.0.0.1");
