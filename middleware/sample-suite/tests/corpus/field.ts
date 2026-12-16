import { errors, type Locator } from "@playwright/test";

// The first text field of a page, reached as a keyboard walk's test types into it: clicked, else focused. A `click` has no time limit of its own (`actionTimeout` is 0), and on a real page a field may never pass
// Playwright's checks: something lies over it, it stands past the window, or it never holds still. Playwright then retries until the test's own limit ends the test, which took 11 of the 65 saved pages 180 s each
// and left their typing unread (A11-647). `focus()` needs no pointer, no place on the screen and no stillness, and moves the focus to the same field, as a keyboard user's Tab does, where it can take it.
export const FIELD_CLICK_MS = 10_000;

// What a test attaches as `test-field.json`, so that a reading says by itself which pages typed without a click, and why.
export type FieldReach = { reached: "none" } | { reached: "clicked"; clickMs: number } | { reached: "focused" | "unfocused"; clickMs: number; why: string };

// what Playwright's retry log says of an element it cannot click
const REASON = /intercepts pointer events|outside of the viewport|not stable|not enabled|not visible|is inert/;
// what the log says once the pointer was pressed: what may still run out after that is the wait for what the click started, such as a navigation
const CLICK_MADE = "click action done";

// the first line of the log that names a reason, else its last line: the check the click never got past
function reasonOf({ message }: Error): string {
  const lines = message.replace(/\u001b\[\d+m/g, "").split("\n").map((line) => line.replace(/^[\s-]+/, "")).filter(Boolean);
  return lines.find((line) => REASON.test(line)) ?? lines.at(-1) ?? "";
}

/** Clicks `field` where the page lets a pointer reach it, else focuses it (`"unfocused"` where it cannot take the focus either); `"none"` where the page has no such field. Every other failure is thrown. */
export async function reachField(field: Locator): Promise<FieldReach> {
  if (!(await field.count())) return { reached: "none" };
  const started = Date.now();
  try {
    await field.click({ timeout: FIELD_CLICK_MS });
    return { reached: "clicked", clickMs: Date.now() - started };
  } catch (error) {
    if (!(error instanceof errors.TimeoutError)) throw error;
    const clickMs = Date.now() - started;
    if (error.message.includes(CLICK_MADE)) return { reached: "clicked", clickMs };
    // bounded as the click is: a field that has left the page since would be waited for without end
    await field.focus({ timeout: FIELD_CLICK_MS });
    // `focus()` returns as well where the field takes no focus: a disabled one, an inert one, one behind a modal dialog
    const focused = await field.evaluate((element) => element.matches(":focus"), undefined, { timeout: FIELD_CLICK_MS });
    return { reached: focused ? "focused" : "unfocused", clickMs, why: reasonOf(error) };
  }
}
