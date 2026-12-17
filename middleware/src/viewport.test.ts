import { test } from "node:test";
import assert from "node:assert/strict";
import { checkViewport, FLEET_VIEWPORT, parseViewport } from "./viewport.ts";

test("the default is the viewport the fleet recorded for its 1920x1080 window, not the window's own size", () => {
  assert.deepEqual({ ...FLEET_VIEWPORT }, { width: 1920, height: 1009 });
});

test("a size is written WxH, with or without spaces around the x", () => {
  assert.deepEqual(parseViewport("1920x1009"), { width: 1920, height: 1009 });
  assert.deepEqual(parseViewport("1008 x 729"), { width: 1008, height: 729 });
  assert.deepEqual(parseViewport(" 800X600 "), { width: 800, height: 600 });
});

test("anything else is refused, with the value and the form that is expected", () => {
  for (const bad of ["", "1920", "1920x", "x1009", "0x600", "800x0", "-1x5", "1.5x2", "1920,1009", "1920x1009x3", "wide", "--headed"]) {
    assert.throws(() => parseViewport(bad), (error: Error) => error.message.includes(`"${bad}"`) && error.message.includes("<width>x<height>"), bad);
  }
});

test("a size given to the API is whole numbers above 0, and is returned as it was", () => {
  assert.deepEqual(checkViewport({ width: 1920, height: 1009 }), { width: 1920, height: 1009 });
  for (const bad of [{ width: 0, height: 5 }, { width: 5, height: -1 }, { width: 1.5, height: 5 }, { width: Number.NaN, height: 5 }, { width: 5, height: Number.POSITIVE_INFINITY }]) {
    assert.throws(() => checkViewport(bad), /is not a window size/, JSON.stringify(bad));
  }
});
