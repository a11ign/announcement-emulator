import { readFileSync } from "node:fs";

import type { Manifest } from "./package-version.types.ts";

/** This package's version, as its `package.json` says it: the file is beside `src` and beside `dist`. */
export function packageVersion(): string {
  const url = new URL("../package.json", import.meta.url);
  return (JSON.parse(readFileSync(url, "utf8")) as Manifest).version;
}
