import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { gzipSync } from "node:zlib";

import { Addresses } from "./addresses.ts";
import { giveName } from "./name.ts";
import { readRecording } from "./reader.ts";
import { END, EVENT, fileOf, GOOD, HEADER, recordingOf, temporary } from "./stand-ins.ts";
import type { Lines } from "./stand-ins.types.ts";

const header = (change: object) => [{ ...HEADER, ...change }, ...GOOD.slice(1)];
const event = (change: object) => [HEADER, { row: "event", event: { ...EVENT, ...change } }, { row: "end", end: END }];
const end = (change: object) => [...GOOD.slice(0, 2), { row: "end", end: { ...END, ...change } }];
const input = (row: unknown) => [HEADER, { row: "input", input: row }, { row: "end", end: { ...END, events: 0, input: 1 } }];

const GOOD_BYTES = gzipSync(GOOD.map((line) => `${JSON.stringify(line)}\n`).join(""));

/** A key that JSON reads as a member of its own, which an object literal would not make. */
const PROTO = `{"row":"event","event":${JSON.stringify(EVENT).slice(0, -1)},"source":{"__proto__":{"a":1}}}}`;

const ESCAPE = String.fromCodePoint(0x1B);

const HOSTILE: Record<string, [Lines, RegExp]> = {
  "no lines": [[], /cut short/],
  "no end line": [GOOD.slice(0, 2), /cut short/],
  "lines after the end": [[...GOOD, GOOD[1]], /more after its end line/],
  "fewer lines than said": [end({ events: 2 }), /as many lines/],
  "not JSON": [[HEADER, "{"], /not JSON/],
  "another format": [header({ format: "zip" }), /not a Foresay recording/],
  "a later version": [header({ v: 2 }), /later format version/],
  "a header of the wrong type": [header({ options: "all" }), /not the header/],
  "no masking": [header({ typedTextMasked: false }), /not the header/],
  "an evidence field in the header": [header({ transcript: [] }), /evidence field/],
  "an evidence field in an event": [event({ source: { structure: {} } }), /evidence field/],
  "an evidence field in the end": [end({ diagnostics: 1 }), /evidence field/],
  "an unknown line": [[HEADER, { row: "other" }], /no kind/],
  "a line named as every object's own": [[HEADER, { row: "toString" }], /no kind/],
  "an unknown event": [event({ kind: "shell" }), /wrong shape/],
  "speech with no words": [event({ utterances: "Buy" }), /wrong shape/],
  "an unknown engine row": [input({ k: "exec" }), /engine row/],
  "a gap of no known reason": [event({ kind: "gap", reason: `${ESCAPE}]0;owned` }), /wrong shape/],
  "an end of no known gap": [end({ complete: false, incomplete: ["toString"] }), /end line is of the wrong shape/],
  "a key that sets a prototype": [[HEADER, PROTO], /not allowed/],
  "a constructor key": [input({ k: "page", body: { constructor: 1 } }), /not allowed/],
  "deep nesting": [input({ k: "page", body: JSON.parse(`${'{"a":'.repeat(70)}1${"}".repeat(70)}`) as object }), /too deeply/],
};

test("a whole recording is read", async () => {
  const { events, end: last } = await readRecording(recordingOf(GOOD));
  assert.deepEqual([events, last], [[EVENT], END]);
});

test("the gaps of an attached session are events a recording can hold", async () => {
  for (const reason of ["window-opened", "reconnected"]) {
    const { events } = await readRecording(recordingOf(event({ kind: "gap", reason })));
    assert.equal(events.length, 1, reason);
  }
});

for (const [name, [lines, reason]] of Object.entries(HOSTILE)) {
  test(`a hostile file is refused with the reason: ${name}`, async () => {
    await assert.rejects(readRecording(recordingOf(lines)), { code: "recording-invalid", message: reason });
  });
}

const DAMAGED: Record<string, [Buffer | string, RegExp]> = {
  "not gzip": ["plain text\n", /does not unpack/],
  "cut short": [GOOD_BYTES.subarray(0, -6), /does not unpack/],
  empty: ["", /does not unpack/],
  "bytes after the end": [Buffer.concat([GOOD_BYTES, Buffer.from("more")]), /does not unpack|more than its lines/],
  "zeros after the end": [Buffer.concat([GOOD_BYTES, Buffer.alloc(16)]), /more than its lines/],
  "no end of the last line": [gzipSync(JSON.stringify(HEADER)), /middle of one/],
  "a line too long": [gzipSync("a".repeat(17 * 2 ** 20)), /too long/],
  "too many lines": [gzipSync(`${JSON.stringify(HEADER)}\n${'{"row":"input","input":{"k":"tick"}}\n'.repeat(2_000_000)}`), /too many lines/],
};

for (const [name, [bytes, reason]] of Object.entries(DAMAGED)) {
  test(`a damaged file is refused: ${name}`, async () => {
    await assert.rejects(readRecording(fileOf(bytes)), { code: "recording-invalid", message: reason });
  });
}

test("a file that unpacks to more than a recording may hold is refused before it is all read", async () => {
  const row = JSON.stringify({ row: "input", input: { k: "page", body: { words: "a".repeat(2 ** 20) } } });
  const many = Array.from({ length: 520 }, () => gzipSync(`${row}\n`));
  const first = `${JSON.stringify(HEADER)}\n`;
  const bytes = Buffer.concat([gzipSync(first), ...many]);
  await assert.rejects(readRecording(fileOf(bytes)), { code: "recording-invalid", message: /unpacks to more/ });
});

test("a file of a few bytes that would take much memory is refused by the count of its values", async () => {
  const many = { ...EVENT, source: { values: Array.from({ length: 1_000_000 }, () => ({})) } };
  const lines = Array.from({ length: 11 }, () => ({ row: "event", event: many }));
  const file = recordingOf([HEADER, ...lines, { row: "end", end: { ...END, events: 11 } }]);
  await assert.rejects(readRecording(file), { code: "recording-invalid", message: /more values/ });
});

test("a refusal carries nothing of the file, its cause neither", async () => {
  const file = recordingOf([HEADER, `{"secret ${ESCAPE}`]);
  await assert.rejects(readRecording(file), (error: Error) => error.cause === undefined);
});

test("a folder, a pipe and no file at all are refused, and no reason quotes the file", async () => {
  const pipe = join(temporary(), "pipe");
  execFileSync("mkfifo", [pipe]);
  await assert.rejects(readRecording(temporary()), { message: /not a file/ });
  await assert.rejects(readRecording(pipe), { message: /not a file/ });
  const absent = join(temporary(), "none");
  await assert.rejects(readRecording(absent), { message: /no such file/ });
  const escaped = recordingOf(event({ kind: `${ESCAPE}]0;owned` }));
  await assert.rejects(readRecording(escaped), (error: Error) => !error.message.includes("owned"));
});

test("an address loses its user and password; equal values stay equal, each code as long as its value", () => {
  const addresses = new Addresses();
  const first = "https://bob:pw@host:8/a/b?key=abcdef&key=abcdef&alone#part";
  const hidden = addresses.hide({ url: first, again: [first], text: `See ${first}, then go`, other: "bob:pw@host", n: 1 }) as Record<string, string>;
  const [, value = "", alone = "", fragment = ""] = /^https:\/\/host:8\/a\/b\?key=(\w+)&key=\1&(\w+)#(\w+)$/.exec(hidden.url ?? "") ?? [];
  assert.deepEqual([value.length, alone.length, fragment.length], [6, 5, 4]);
  assert.notEqual(value, "abcdef");
  assert.deepEqual([hidden.again, hidden.text, hidden.other, hidden.n], [[hidden.url], `See ${hidden.url}, then go`, "bob:pw@host", 1]);
  assert.notEqual(new Addresses().hide(first), hidden.url);
});

const UNENCODED = ["http://h/a|b?token=SECRETTOKEN", "http://h/?family=A|B&key=SECRETKEY", "http://h/#access_token=abc'SECRETREST", "http://h/?q=1`SECRETTICK", "http://us|er:SECRETWORD@h/", 'http://h/?q="SECRETQUOTE'];

test("no character that a browser leaves in an address ends what is hidden of it, alone or in text", () => {
  for (const address of UNENCODED) assert.doesNotMatch(new Addresses().hide(address) as string, /SECRET/, address);
  const quotable = UNENCODED.filter((one) => !one.includes('"'));
  for (const address of quotable) assert.doesNotMatch(new Addresses().hide(`See '${address}', then go`) as string, /SECRET/, address);
});

test("a long run of punctuation after an address is gone through once", () => {
  const started = Date.now();
  new Addresses().hide(`see http://h/${".".repeat(200_000)}a end`);
  assert.ok(Date.now() - started < 2000);
});

test("a file address keeps the file's name and not its folder", () => {
  const addresses = new Addresses();
  const hidden = addresses.hide("file:///home/bob/shop/page.html#top") as string;
  assert.match(hidden, /^file:\/\/\/[a-z0-9]{13}\/page\.html#[a-z0-9]{3}$/);
  assert.doesNotMatch(hidden, /bob/);
  assert.equal(addresses.hide("file:///page.html"), "file:///page.html");
});

const noHardLink = () => { throw Object.assign(new Error("not here"), { code: "EPERM" }); };

test("where a folder takes no hard link the file is copied, readable by its owner alone, and a name that is taken is left", () => {
  const folder = temporary(), part = join(folder, "made.part"), path = join(folder, "made");
  writeFileSync(part, "whole", { mode: 0o600 });
  giveName(part, { path }, noHardLink);
  assert.deepEqual([readFileSync(path, "utf8"), statSync(path).mode & 0o777, existsSync(part)], ["whole", 0o600, false]);
  writeFileSync(part, "newer");
  assert.throws(() => giveName(part, { path }, noHardLink), { code: "EEXIST" });
  assert.deepEqual([readFileSync(path, "utf8"), existsSync(part)], ["whole", true]);
});

test("a copy that fails is not left under the recording's name", () => {
  const folder = temporary(), path = join(folder, "made");
  assert.throws(() => giveName(join(folder, "gone.part"), { path }, noHardLink), { code: "ENOENT" });
  assert.equal(existsSync(path), false);
});
