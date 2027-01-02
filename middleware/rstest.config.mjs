import { fileURLToPath } from "node:url";

import { defineToolchainConfig } from "@hey-proxie/toolchain/rstest-config";

/** The source of `@a11ign/foresay`, as the tests read it, by the file `name`: no test waits for a build of it, or reads a stale one. */
const core = (name) => fileURLToPath(new URL(name, import.meta.url));

export default {
  ...defineToolchainConfig({
    root: import.meta.dirname,
    include: ["src/**/*.test.ts", "test-setup/**/*.test.ts", "agreement/**/*.test.ts"],
    preloads: [core("./test-setup/core-from-source.mjs")],
  }),
  resolve: { alias: { "@a11ign/foresay$": core("./src/core.ts"), "@a11ign/foresay/integration$": core("./src/integration.ts") } },
  // A11-279: one private TMPDIR per run, removed at its end, so the tests' `ae-*` folders never reach /tmp.
  globalSetup: ["./test-setup/private-tmp.mjs"],
};
