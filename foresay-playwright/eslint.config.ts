/**
 * This package's lint, the same rules as `middleware/`'s: every recommended rule of @hey-proxie/clean-code-lint, those that need types included. No comment can turn a rule off.
 *
 * `eslint-suppressions.json` counts, for each file and rule, the reports that were there when the rules came in: the files that moved here brought their counts with them. One report more than its count
 * fails, and so does a count that is too high: after mending some, `pnpm run lint:prune` lowers the counts. Never raise one.
 */
import cleanCode from "@hey-proxie/clean-code-lint";
import type { Linter } from "eslint";
import tseslint from "typescript-eslint";

const config: Linter.Config[] = [
  { ignores: ["node_modules/**", "**/dist/**", "facade/**"] },
  { linterOptions: { noInlineConfig: true } },
  ...cleanCode.configs["recommended-type-checked"],
  ...cleanCode.configs.ai,
  ...cleanCode.configs.jsdoc,
  ...cleanCode.configs["package-json"],
  { files: ["**/*.ts"], languageOptions: { parser: tseslint.parser } },
];

export default config;
