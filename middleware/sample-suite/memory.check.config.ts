import { writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { defineConfig } from "@playwright/test";
import { config } from "./base.config.ts";

// The corpus walk itself, over two local pages of which the first keeps allocating, under a low tab limit, so that tests/fixtures/a11-940-memory.spec.ts can see that the first test alone fails (A11-940). No middleware.
const corpus = config.projects?.find((p) => p.name === "corpus");
if (!corpus) throw new Error("base.config.ts has no corpus project");
if (!process.env.CORPUS_PAGES) {      // written by the runner; its workers load this file again and inherit the variable
  const pages = join(mkdtempSync(join(tmpdir(), "a11-940-")), "pages.json");
  writeFileSync(pages, JSON.stringify(["grows", "still"].map((name) => ({ address: new URL(`./pages/a11-940/${name}.html`, import.meta.url).href }))));
  process.env.CORPUS_PAGES = pages;
}
process.env.CORPUS_TAB_LIMIT_MB = "400";
export default defineConfig({ ...config, workers: 1, fullyParallel: false, projects: [corpus] });
