import { basename } from "node:path";

import type { Viewport } from "./viewport.types.ts";

/**
 * The route with no line to add: a config that imports yours and wraps it, beside it so that every relative path in yours still means what it did.
 * With no `viewport` the wrapper leaves the window size to Foresay's default; a size is written into it, and `null` (`--viewport none`) leaves Playwright's own.
 */
export function wrapperSource(configFile: string, viewport?: Viewport | null): string {
  const extension = configFile.endsWith(".ts") || configFile.endsWith(".mts") ? "" : configFile.slice(configFile.lastIndexOf("."));
  const base = basename(configFile).replace(/\.[cm]?[jt]s$/, "");
  const options = viewport === undefined ? "" : `, { viewport: ${JSON.stringify(viewport)} }`;
  return `import config from "./${base}${extension}";\nimport { withAnnouncements } from "@a11ign/foresay";\nexport default withAnnouncements(config${options});\n`;
}
