import { expect, test } from "@playwright/test";

import { runCheckConfig } from "./child-run.ts";

// The window a corpus page with no recorded size is read at (A11-764): every record of the fleet at 1920x1080 says innerWidth 1904 x innerHeight 1041.
// The child run is of window.check.config.ts (tests/window), and reports the window its page is in.
test("a page under the corpus project is in the fleet's window, innerWidth 1904 x innerHeight 1041", async () => {
  expect(runCheckConfig("window.check.config.ts")).toContain("1 passed");
});
