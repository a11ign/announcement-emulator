import assert from "node:assert/strict";
import { test } from "node:test";

import { wrapperSource } from "./wrapper.ts";

test("the zero-line wrapper imports the user's config as it is and wraps it", () => {
  assert.equal(wrapperSource("/p/playwright.config.ts", "@a11ign/foresay"), 'import config from "./playwright.config";\nimport { withAnnouncements } from "@a11ign/foresay";\nexport default withAnnouncements(config);\n');
  assert.match(wrapperSource("/p/playwright.config.mjs", "@a11ign/foresay"), /from "\.\/playwright\.config\.mjs"/);
});

test("the wrapper names no window size when none was asked for, and writes the one that was", () => {
  const plain = 'import config from "./playwright.config";\nimport { withAnnouncements } from "@a11ign/foresay";\nexport default withAnnouncements(config);\n';
  assert.equal(wrapperSource("/p/playwright.config.ts", "@a11ign/foresay", undefined), plain);
  assert.match(wrapperSource("/p/playwright.config.ts", "@a11ign/foresay", { width: 1008, height: 729 }), /export default withAnnouncements\(config, \{ viewport: \{"width":1008,"height":729\} \}\);\n$/);
  assert.match(wrapperSource("/p/playwright.config.mjs", "@a11ign/foresay", null), /export default withAnnouncements\(config, \{ viewport: null \}\);\n$/);
});

test("the wrapper imports the package its caller names, which is the one the project installed", () => {
  assert.match(wrapperSource("/p/playwright.config.ts", "@a11ign/foresay-playwright"), /^import \{ withAnnouncements \} from "@a11ign\/foresay-playwright";$/m);
});
