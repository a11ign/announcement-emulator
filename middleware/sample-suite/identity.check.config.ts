import { defineConfig } from "@playwright/test";

import { config } from "./base.config.ts";

/** The corpus project as base.config.ts defines it (its `use`, its timeout), pointed at tests/identity, so that tests/fixtures/identity.spec.ts can see what a page of that project is told of its browser (A11-934). No middleware. */
const corpus = config.projects?.find((p) => p.name === "corpus");
if (!corpus) throw new Error("base.config.ts has no corpus project");
export default defineConfig({ ...config, projects: [{ ...corpus, testDir: "./tests/identity" }] });
