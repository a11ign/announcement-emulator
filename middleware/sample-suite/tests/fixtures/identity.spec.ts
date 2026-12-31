import { expect, test } from "@playwright/test";

import { runCheckConfig } from "./child-run.ts";

// What a page of the corpus project is told of its browser (A11-934): what a box's Edge tells it. The child run is of identity.check.config.ts (tests/identity).
test("a page under the corpus project is told it is in Edge on Windows that no automation drives", async () => {
  expect(runCheckConfig("identity.check.config.ts")).toContain("1 passed");
});
