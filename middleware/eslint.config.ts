/**
 * This package's lint: every recommended rule of @hey-proxie/clean-code-lint, those that need types included. No comment can turn a rule off.
 *
 * `eslint-suppressions.json` counts, for each file and rule, the reports that were there when the rules came in. One report more than its count
 * fails, and so does a count that is too high: after mending some, `pnpm run lint:prune` lowers the counts. Never raise one.
 */
import cleanCode from "@hey-proxie/clean-code-lint";
import type { Linter } from "eslint";
import tseslint from "typescript-eslint";

/** Playwright reads a test's first parameter to learn which fixtures it asks for, so a test that takes only `testInfo` has to write `{}` there. */
const PLAYWRIGHT_TESTS: Linter.Config = {
  files: ["sample-suite/tests/**/*.spec.ts"],
  rules: { "no-empty-pattern": ["error", { allowObjectPatternsAsParameters: true }] },
};

const config: Linter.Config[] = [
  { ignores: ["node_modules/**", "**/dist/**", "results/**"] },
  { linterOptions: { noInlineConfig: true } },
  ...cleanCode.configs["recommended-type-checked"],
  ...cleanCode.configs.ai,
  ...cleanCode.configs.jsdoc,
  ...cleanCode.configs["package-json"],
  { files: ["**/*.ts"], languageOptions: { parser: tseslint.parser } },
  PLAYWRIGHT_TESTS,
];

export default config;
