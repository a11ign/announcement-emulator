import { playwrightDoctor } from "../playwright-doctor.ts";
import type { Command } from "./commands.types.ts";

export const doctorCommand: Command = {
  name: "doctor",
  usage: "  doctor             say where the runtime is and whether its parts start, which installed browser a session without Playwright would use, and, in a Playwright project, which Playwright and Chromium your tests run in and whether that build has a measured agreement rate",
  run: () => playwrightDoctor(),
};
