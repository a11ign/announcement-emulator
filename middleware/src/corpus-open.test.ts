import { test } from "node:test";
import assert from "node:assert/strict";
import type { Page } from "@playwright/test";
import { MAX_OPENS, openPage } from "../sample-suite/tests/corpus/open.ts";

const CRASH = "page.goto: Page crashed";

/** A context whose pages fail their `goto` with `failures`, in turn, and then load; `made` holds each page's history. */
function context(...failures: string[]) {
  const made: string[][] = [];
  const newPage = async (): Promise<Page> => {
    const did: string[] = [];
    made.push(did);
    return {
      context: () => ({ newPage }),
      viewportSize: () => ({ width: 800, height: 600 }),
      setViewportSize: async (size: { width: number; height: number }) => { did.push(`size ${size.width}x${size.height}`); },
      goto: async (address: string) => { did.push(`goto ${address}`); const failure = failures.shift(); if (failure) throw new Error(failure); },
      close: async () => { did.push("close"); },
    } as unknown as Page;
  };
  return { made, newPage };
}

test("a page that loads is opened once, in the test's own page", async () => {
  const { made, newPage } = context();
  const first = await newPage();
  assert.deepEqual(await openPage(first, "/a"), { page: first, opens: 1 });
  assert.deepEqual(made, [["goto /a"]]);
});

test("a page that crashed the browser is closed and read in a new page of the test's size", async () => {
  const { made, newPage } = context(CRASH);
  const first = await newPage();
  const opened = await openPage(first, "/a");
  assert.equal(opened.opens, 2);
  assert.notEqual(opened.page, first);
  assert.deepEqual(made, [["goto /a", "close"], ["size 800x600", "goto /a"]]);
});

test(`a page that crashes ${MAX_OPENS} times fails the test`, async () => {
  const { made, newPage } = context(CRASH, CRASH, CRASH);
  await assert.rejects(openPage(await newPage(), "/a"), /Page crashed/);
  assert.equal(made.length, 3);
});

test("any other failure is not opened again", async () => {
  for (const failure of ["page.goto: Timeout 30000ms exceeded", "page.goto: net::ERR_CONNECTION_REFUSED"]) {
    const { made, newPage } = context(failure);
    await assert.rejects(openPage(await newPage(), "/a"), new RegExp(failure.slice(0, 20)));
    assert.equal(made.length, 1, failure);
  }
});
