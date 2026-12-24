import { test } from "node:test";
import assert from "node:assert/strict";
import { browserArgs, treeSettingNote, TREE_SETTING } from "./launch.ts";

test("the browser is told to choose its DevTools port and is given the mark it is known by, and nothing that loads an extension (A11-945)", () => {
  const args = browserArgs("a-mark");
  assert.deepEqual(args, ["--force-renderer-accessibility", "--remote-debugging-port=0", "--foresay-browser=a-mark"]);
  assert.equal(args.some((a) => /extension|disable-features/.test(a)), false);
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
