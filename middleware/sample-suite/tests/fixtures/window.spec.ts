import { expect, test } from "@playwright/test";

import { runCheckConfig } from "./child-run.ts";

// The windows of a corpus page with no recorded size (A11-764, A11-1235): opened as a box opens one, 1896 x 988, and read as a box reads it, 1912 x 948.
// The child run is of window.check.config.ts (tests/window), and reports the window its page is in.
test("a page under the corpus project is in the fleet's windows", async () => {
  expect(runCheckConfig("window.check.config.ts")).toContain("1 passed");
});
