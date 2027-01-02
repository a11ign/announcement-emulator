import { libraryPreset } from "@hey-proxie/toolchain/rslib-presets";
import { defineConfig } from "@rslib/core";

import manifest from "./package.json" with { type: "json" };

const [library] = libraryPreset(manifest, { dir: import.meta.dirname }).lib;

/** `cli` is built beside the `exports` entries because `bin` names it and is not an `exports` key, so the preset cannot see it. */
export default defineConfig({
  lib: [{ ...library, source: { tsconfigPath: "./tsconfig.build.json", entry: { ...library.source.entry, cli: "./src/cli.ts" } } }],
  /** named chunks, so that what the entries share (`run`, the reporter) reads as itself in `dist` and not as `6.mjs` */
  tools: { rspack: { optimization: { chunkIds: "named" } } },
});
