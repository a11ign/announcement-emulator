import assert from "node:assert/strict";
import { test } from "node:test";

import { printable } from "./printable.ts";

test("what would move the cursor, write a link, start a line or reorder the text is shown as its escape", () => {
  assert.equal(printable("a\u001b]8;;http://x\u0007b\r\nc\u009b2J\u007f"), "a\\u001b]8;;http://x\\u0007b\\u000d\\u000ac\\u009b2J\\u007f");
  assert.equal(printable("\u2028\u2029\u202e\u2066x\u2069"), "\\u2028\\u2029\\u202e\\u2066x\\u2069");
});

test("other text is left as it is, right-to-left marks and joined emoji among it", () => {
  const text = "Café ש\u200f 👩\u200d💻 | link, visited";
  assert.equal(printable(text), text);
});
