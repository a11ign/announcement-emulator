import { fileURLToPath } from "node:url";

/** Where the setup leaves what the browser remembers of the dismissals, and the walk's project reads it (../../base.config.ts). */
export const STATE = fileURLToPath(new URL("../../test-results/banner-state.json", import.meta.url));
