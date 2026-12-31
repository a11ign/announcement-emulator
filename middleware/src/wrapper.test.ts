import assert from "node:assert/strict";
import { test } from "node:test";

import { wrapperSource } from "./wrapper.ts";

test("the zero-line wrapper imports the user's config as it is and wraps it", () => {
  assert.equal(wrapperSource("/p/playwright.config.ts"), 'import config from "./playwright.config";\nimport { withAnnouncements } from "@a11ign/foresay";\nexport default withAnnouncements(config);\n');
  assert.match(wrapperSource("/p/playwright.config.mjs"), /from "\.\/playwright\.config\.mjs"/);
});

test("the wrapper names no window size when none was asked for, and writes the one that was", () => {
  const plain = 'import config from "./playwright.config";\nimport { withAnnouncements } from "@a11ign/foresay";\nexport default withAnnouncements(config);\n';
  assert.equal(wrapperSource("/p/playwright.config.ts", undefined), plain);
  assert.match(wrapperSource("/p/playwright.config.ts", { width: 1008, height: 729 }), /export default withAnnouncements\(config, \{ viewport: \{"width":1008,"height":729\} \}\);\n$/);
  assert.match(wrapperSource("/p/playwright.config.mjs", null), /export default withAnnouncements\(config, \{ viewport: null \}\);\n$/);
});
