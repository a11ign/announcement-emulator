import assert from "node:assert/strict";
import { test } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";

import type { SessionEvent, SessionPage } from "../session/session.types.ts";
import { watchPages } from "./watch.ts";

const page = (id: number, url: string): SessionPage => ({ id, url, managed: true });

test("a page with nothing predicted is said once, after its time; one that was heard, and the blank page, are not", async () => {
  const pages = [page(0, "about:blank"), page(1, "http://quiet/"), page(2, "http://heard/")];
  const silent: string[] = [];
  const watcher = watchPages({ pages: () => pages }, { everyMs: 10, silentMs: 150, onSilent: (url) => { silent.push(url); } });
  watcher.heard({ page: { id: 2, url: "http://heard/" } } as SessionEvent);
  await sleep(60);
  assert.deepEqual(silent, []);
  await sleep(200);
  watcher.stop();
  assert.deepEqual(silent, ["http://quiet/"]);
});

test("no page left is told after two looks that find none, also where the pages went before the first look", async () => {
  let pages: SessionPage[] = [page(0, "http://a/")];
  let isTold = false;
  const watcher = watchPages({ pages: () => pages }, { everyMs: 40, silentMs: 60_000, onSilent: () => {} });
  void watcher.noPagesLeft.then(() => { isTold = true; });
  await sleep(100);
  assert.equal(isTold, false, "a page is open");
  pages = [];
  await sleep(45);
  pages = [page(1, "http://b/")];
  await sleep(100);
  assert.equal(isTold, false, "a page took its place");
  pages = [];
  await sleep(150);
  watcher.stop();
  assert.equal(isTold, true);
});

test("a move to another place in a document that was heard is no new load", async () => {
  const pages = [page(0, "http://a/#part")];
  const silent: string[] = [];
  const watcher = watchPages({ pages: () => pages }, { everyMs: 10, silentMs: 30, onSilent: (url) => { silent.push(url); } });
  watcher.heard({ page: { id: 0, url: "http://a/" } } as SessionEvent);
  await sleep(100);
  watcher.stop();
  assert.deepEqual(silent, []);
});
