import { defineConfig } from "@playwright/test";

import { config } from "./base.config.ts";

/** The corpus project as base.config.ts defines it (its `use`, its timeout), pointed at tests/window, so that tests/fixtures/window.spec.ts can see what window Playwright gives a page of that project (A11-764). No middleware. */
const corpus = config.projects?.find((p) => p.name === "corpus");
if (!corpus) throw new Error("base.config.ts has no corpus project");
export default defineConfig({ ...config, projects: [{ ...corpus, testDir: "./tests/window" }] });
