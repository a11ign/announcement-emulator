import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "@a11ign/foresay";
import { config } from "./base.config.ts";

// The one line: `withAnnouncements(...)` around the config. The tests do not change.
// ANNOUNCEMENT_EMULATOR_VERIFY=1: the runtime reads each page's tree from scratch after every incremental read of it and records where the two differ (A11-229)
// ANNOUNCEMENT_EMULATOR_FOLLOW_NVDA_FOCUS=1: the option `followNvdaFocus`, for a reading with it on (A11-1084)
export default defineConfig(withAnnouncements(config, { verify: process.env.ANNOUNCEMENT_EMULATOR_VERIFY === "1", followNvdaFocus: process.env.ANNOUNCEMENT_EMULATOR_FOLLOW_NVDA_FOCUS === "1" }));
