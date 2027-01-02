/**
 * Points the names `@a11ign/foresay` and `@a11ign/foresay/integration` at the source of this package, so that the Playwright add-on's source runs with plain Node where no package is installed or built
 * (agreement/replay_report.mjs, some tests in runtime/, and the tests). Import it first, and what imports the add-on with a dynamic import.
 */
import { registerHooks } from "node:module";

const SOURCES = new Map([
  ["@a11ign/foresay", "../src/core.ts"],
  ["@a11ign/foresay/integration", "../src/integration.ts"],
]);

registerHooks({
  resolve: (specifier, context, next) => {
    const source = SOURCES.get(specifier);
    return source ? { url: new URL(source, import.meta.url).href, shortCircuit: true } : next(specifier, context);
  },
});
