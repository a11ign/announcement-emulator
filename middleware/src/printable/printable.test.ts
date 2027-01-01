import assert from "node:assert/strict";
import { test } from "node:test";

import { printable } from "./printable.ts";

/** The character numbered `code`, and how it is to be shown. */
const shown = (code: number): [string, string] => [String.fromCodePoint(code), String.raw`\u` + code.toString(16).padStart(4, "0")];

test("what would move the cursor, write a link, start a line or reorder the text is shown as its escape", () => {
  const unsafe = [0x1B, 0x07, 0x0D, 0x0A, 0x9B, 0x7F, 0x20_28, 0x20_29, 0x20_2E, 0x20_66, 0x20_69].map((code) => shown(code));
  const text = unsafe.map(([character]) => `a${character}`).join("");
  assert.equal(printable(text), unsafe.map(([, escape]) => `a${escape}`).join(""));
});

test("other text is left as it is, right-to-left marks and the joiners of emoji among it", () => {
  const text = `Café ש${String.fromCodePoint(0x20_0F)} a${String.fromCodePoint(0x20_0D)}b | link, visited`;
  assert.equal(printable(text), text);
});
