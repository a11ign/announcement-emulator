import { fileURLToPath } from "node:url";

import { defineToolchainConfig } from "@hey-proxie/toolchain/rstest-config";

/** The source of `@a11ign/foresay`, as the tests read it, by the file `name`: no test waits for a build of it, or reads a stale one. */
const core = (name) => fileURLToPath(new URL(name, import.meta.url));

export default {
  ...defineToolchainConfig({
    root: import.meta.dirname,
    include: ["src/**/*.test.ts"],
    preloads: [core("../middleware/test-setup/core-from-source.mjs")],
  }),
  resolve: { alias: { "@a11ign/foresay$": core("../middleware/src/core.ts"), "@a11ign/foresay/integration$": core("../middleware/src/integration.ts") } },
  globalSetup: ["../middleware/test-setup/private-tmp.mjs"],
};
