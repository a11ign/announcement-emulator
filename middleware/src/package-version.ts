import { readFileSync } from "node:fs";

import type { Manifest } from "./package-version.types.ts";

/** This package's version, as the `package.json` at `url` says it: the file is beside `src` and beside `dist`. */
export function packageVersion(url = new URL("../package.json", import.meta.url)): string {
  return (JSON.parse(readFileSync(url, "utf8")) as Manifest).version;
}
