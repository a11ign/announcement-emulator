import { basename } from "node:path";

import type { Viewport } from "@a11ign/foresay/integration";

/**
 * The route with no line to add: a config that imports yours and wraps it, beside it so that every relative path in yours still means what it did.
 * `packageName` is the package the project installed, which the config it writes imports from.
 * With no `viewport` the wrapper leaves the window size to Foresay's default; a size is written into it, and `null` (`--viewport none`) leaves Playwright's own.
 */
export function wrapperSource(configFile: string, packageName: string, viewport?: Viewport | null): string {
  const extension = configFile.endsWith(".ts") || configFile.endsWith(".mts") ? "" : configFile.slice(configFile.lastIndexOf("."));
  const base = basename(configFile).replace(/\.[cm]?[jt]s$/, "");
  const options = viewport === undefined ? "" : `, { viewport: ${JSON.stringify(viewport)} }`;
  return `import config from "./${base}${extension}";\nimport { withAnnouncements } from "${packageName}";\nexport default withAnnouncements(config${options});\n`;
}
