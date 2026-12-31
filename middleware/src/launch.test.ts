import assert from "node:assert/strict";
import { test } from "node:test";

import { browserArgs as browserArguments, TREE_SETTING, treeSettingNote } from "./launch.ts";

test("the browser is told to choose its DevTools port and is given the mark it is known by, and nothing that loads an extension (A11-945)", () => {
  const commandLine = browserArguments("a-mark");
  assert.deepEqual(commandLine.slice(0, 3), ["--force-renderer-accessibility", "--remote-debugging-port=0", "--foresay-browser=a-mark"]);
  assert.equal(commandLine.some((a) => /extension|disable-features/.test(a)), false);
});

test("the browser is told to keep an image whose alt is white space only, as the measured Edge does (A11-1053)", () => {
  assert.deepEqual(browserArguments("a-mark").slice(3), ["--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty"]);
});

test("a setting that used to choose a tree source is ignored with one line that says so, and any value of it, the old ones included", () => {
  for (const given of ["devtools", "extension", "anything"]) {
    const note = treeSettingNote({ [TREE_SETTING]: given });
    assert.match(note!, new RegExp(`${TREE_SETTING}=${given} is ignored: the DevTools port is the only tree source`));
    assert.equal(note!.includes("\n"), false);
  }
});

test("nothing is said when the setting is not set, or is empty", () => {
  assert.equal(treeSettingNote({}), null);
  assert.equal(treeSettingNote({ [TREE_SETTING]: "" }), null);
});
