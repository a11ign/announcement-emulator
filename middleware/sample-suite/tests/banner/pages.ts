import { readFileSync } from "node:fs";

import type { Listed, WithSample } from "./pages.types.ts";

/** The pages whose consent banner this project presses away, each with the accessible name of the site's own button that does it (./dismiss.json). CORPUS_PAGES narrows them, as in ../corpus. */
const dismiss = JSON.parse(readFileSync(new URL("dismiss.json", import.meta.url), "utf8")) as Record<string, string>;

const narrowed = (): string[] => {
  if (!process.env.CORPUS_PAGES) return Object.keys(dismiss);
  const listed = JSON.parse(readFileSync(process.env.CORPUS_PAGES, "utf8")) as Listed[] | WithSample;
  return (Array.isArray(listed) ? listed : listed.sample).map((page) => page.address).filter((address) => address in dismiss);
};

export const pages = narrowed().map((address) => ({ address, button: dismiss[address]! }));
