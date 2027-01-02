import { withAnnouncements } from "@a11ign/foresay-playwright";
import { defineConfig } from "@playwright/test";

import { config } from "./base.config.ts";

/**
 * The one line: `withAnnouncements(...)` around the config. The tests do not change.
 * ANNOUNCEMENT_EMULATOR_VERIFY=1: the runtime reads each page's tree from scratch after every incremental read of it and records where the two differ (A11-229)
 * ANNOUNCEMENT_EMULATOR_FOLLOW_NVDA_FOCUS=1: the option `followNvdaFocus`, for a reading with it on (A11-1084)
 * ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA=1: the option `scrollAsNvda`, for a reading with the lists of the live page beside today's (A11-1127)
 */
export default defineConfig(withAnnouncements(config, { verify: process.env.ANNOUNCEMENT_EMULATOR_VERIFY === "1", followNvdaFocus: process.env.ANNOUNCEMENT_EMULATOR_FOLLOW_NVDA_FOCUS === "1", scrollAsNvda: process.env.ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA === "1" }));
