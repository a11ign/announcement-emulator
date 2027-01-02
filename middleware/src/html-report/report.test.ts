import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { test } from "node:test";

import { LABEL } from "../label.ts";
import type { Changes } from "../recording/commands.test.types.ts";
import type { Recording } from "../recording/recording.types.ts";
import { END, EVENT, HEADER } from "../recording/stand-ins.ts";
import { NOT_MASKED, NOTHING } from "../recording/told.ts";
import type { SessionEvent } from "../session/session.types.ts";
import { htmlReport } from "./report.ts";

const HOSTILE = `</style><script>alert(1)</script><img src="http://evil/x.png" onerror='x'> & ${String.fromCodePoint(0x20_2E)}`;
const SHOWN = "&lt;/style&gt;&lt;script&gt;alert(1)&lt;/script&gt;&lt;img src=&quot;http://evil/x.png&quot; onerror=&#39;x&#39;&gt; &amp; \\u202e";

const event = (more: object): SessionEvent => ({ ...EVENT, ...more }) as unknown as SessionEvent;

const recording = (events: SessionEvent[], { header = {}, end = {} }: Changes = {}): Recording =>
  ({ header: { ...HEADER, ...header }, events, end: { ...END, ...end } }) as unknown as Recording;

const EVERY_STRING = recording([
  event({ text: HOSTILE, cause: HOSTILE, page: { id: 0, url: HOSTILE } }),
  event({ kind: "list", trigger: HOSTILE, lists: { [HOSTILE]: [HOSTILE, { [HOSTILE]: HOSTILE }] }, counts: { headings: 1 } }),
  event({ kind: "flag", flag: HOSTILE, detail: HOSTILE }),
  event({ kind: "gap", reason: HOSTILE, detail: HOSTILE, count: 2 }),
  event({ kind: "error", where: HOSTILE, message: HOSTILE }),
], { header: { package: HOSTILE, engine: HOSTILE, nvda: HOSTILE, browserBuild: HOSTILE, label: HOSTILE } });

test("every string of a recording is text of the page and none is markup", () => {
  const page = htmlReport(EVERY_STRING);
  assert.ok(page.includes(SHOWN));
  for (const markup of ["<script", "<img", "<a ", "<link", "<form", "<iframe", String.fromCodePoint(0x20_2E)]) assert.ok(!page.includes(markup), markup);
  assert.equal(page.split("</style>").length, 2);
});

test("the page's policy lets it load nothing, and apply its one style by that style's hash", () => {
  const page = htmlReport(EVERY_STRING);
  const style = /<style>([\s\S]*?)<\/style>/.exec(page)?.[1] ?? "";
  const hash = createHash("sha256").update(style).digest("base64");
  assert.ok(page.includes(`<meta http-equiv="Content-Security-Policy" content="default-src &#39;none&#39;; style-src &#39;sha256-${hash}&#39;; base-uri &#39;none&#39;; form-action &#39;none&#39;">`));
});

test("the label is in the title and at the top, with where the recording came from", () => {
  const page = htmlReport(recording([event({})], { header: { viewport: { width: 800, height: 600, measured: false } } }));
  assert.ok(page.includes(`<title>Foresay report: ${LABEL}</title>`));
  assert.ok(page.indexOf(`<p><strong>${LABEL}</strong></p>`) < page.indexOf("<h2>"));
  for (const fact of ["c0ffee", "release-1", "161.0.1.2", "800 by 600", "no window, lists read", "<dd>predictions</dd>"]) assert.ok(page.includes(fact), fact);
});

test("each page has one table, its announcements in time order, and its lists after it", () => {
  const second = { id: 0, url: "http://site/second" };
  const page = htmlReport(recording([
    event({ text: "later", t: 3000 }), event({ text: "earlier", t: 2000 }), event({ text: "other page", page: second, t: 4000 }),
    event({ kind: "list", trigger: "load", lists: { headings: ["Shop"], links: [] }, counts: { headings: 1 }, t: 5000 }),
  ]));
  assert.equal(page.match(/<table>/g)?.length, 2);
  assert.ok(page.indexOf("earlier") < page.indexOf("later"));
  assert.ok(page.indexOf("<h3>Predicted headings list, read at +3.00s (load)</h3>") < page.indexOf("<h2>Page 2: http://site/second</h2>"));
  assert.ok(!page.includes("Predicted links list"));
});

test("warnings come first, and an empty recording says that nothing was predicted and that this proves nothing", () => {
  const page = htmlReport(recording([], { end: { complete: false, incomplete: ["timeout"], fullyMasked: false } }));
  for (const words of ["! this recording is incomplete", NOT_MASKED, NOTHING]) assert.ok(page.includes(words), words);
});

test("a page that was shown and predicted nothing is in the report, and says so", () => {
  const silent = event({ kind: "status", status: "page-ready", page: { id: 0, url: "http://site/quiet" } });
  const page = htmlReport(recording([event({}), silent]));
  assert.ok(page.includes("<h2>Page 2: http://site/quiet</h2>\n<p>Nothing was announced for this page."), page);
});

test("a page with a list and no announcement says that this is no proof of silence", () => {
  const page = htmlReport(recording([event({ kind: "list", trigger: "load", lists: { headings: ["Shop"] }, counts: { headings: 1 } })]));
  assert.ok(page.includes("Nothing was announced for this page. That is not proof that NVDA would say nothing."));
});
