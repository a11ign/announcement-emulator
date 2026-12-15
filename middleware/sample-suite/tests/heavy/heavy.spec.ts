import { test, expect } from "@playwright/test";

// Four tests on a page of thousands of rows, one after the other: a read of its tree takes seconds, and each test's events need a tree of its own page before the page closes (A11-598).
// Not part of CI: it takes minutes. `npx foresay test --project=heavy --workers 1 heavy.spec`, then each runtime's `lostEvents` in test-results/announcement-emulator/run.json.
for (const nth of [1, 2, 3, 4]) {
  test(`the rows are walked and a note is typed, ${nth}`, async ({ page }) => {
    await page.goto("/rows.html");
    for (let stop = 0; stop < 30; stop++) await page.keyboard.press("Tab");
    const note = page.locator("input").first();
    await note.pressSequentially("note");
    await expect(note).toHaveValue("note");
  });
}
