import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { Page } from "@playwright/test";
import { readListsAsNvda } from "./lists-as-nvda.ts";
import { RUN_ENV } from "./run.ts";

/** A page that keeps what was run in it. `bound` is whether the runtime's `__ae` binding is there, and the one frame's scripts give `undefined`. */
function fakePage(bound: boolean) {
  const ran: unknown[] = [];
  const evaluate = async (script: unknown) => { ran.push(script); return ran.length === 1 ? bound : undefined; };
  const frame = { evaluate: async (script: unknown) => { ran.push(script); } };
  return { page: { evaluate, frames: () => [frame] } as unknown as Page, ran };
}

async function called(run: Record<string, unknown>, bound: boolean) {
  const before = process.env[RUN_ENV];
  process.env[RUN_ENV] = JSON.stringify(run);
  const { page, ran } = fakePage(bound);
  try { await readListsAsNvda(page); }
  finally { if (before === undefined) delete process.env[RUN_ENV]; else process.env[RUN_ENV] = before; }
  return ran.length;
}

test("with the option off the call runs nothing in the page (A11-1127)", async () => {
  assert.equal(await called({}, true), 0);
  assert.equal(await called({ scrollAsNvda: false }, true), 0);
});

test("on a page the runtime has no binding in, the call asks that and does nothing else (A11-1127)", async () => {
  assert.equal(await called({ scrollAsNvda: true }, false), 1);
});

test("the sample suite's scroll is the package's, byte for byte (A11-1127)", () => {
  const read = (path: string) => readFileSync(new URL(path, import.meta.url));
  assert.ok(read("./scroll-as-nvda.ts").equals(read("../sample-suite/tests/corpus/scroll-as-nvda.ts")));
});
