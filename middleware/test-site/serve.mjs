/** The local website the session's tests open, on a free port of this machine: `await serve()`, or `node serve.mjs` to print its address. */
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { pathToFileURL } from "node:url";

const PAGES = new Set(["index.html", "second.html"]);

/** Serves the site; resolves with its address and what closes it. */
export async function serve() {
  const server = createServer((request, response) => { void answer(request, response); });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const close = () => new Promise((resolve) => { server.close(resolve); server.closeAllConnections(); });
  return { url: `http://127.0.0.1:${server.address().port}/`, close };
}

async function answer(request, response) {
  const name = new URL(request.url, "http://localhost").pathname.slice(1) || "index.html";
  if (!PAGES.has(name)) {
    response.writeHead(404, { "content-type": "text/plain" }).end("not found");
    return;
  }
  response.writeHead(200, { "content-type": "text/html; charset=utf-8" }).end(await readFile(new URL(name, import.meta.url)));
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) {
  const { url } = await serve();
  console.log(url);
}
