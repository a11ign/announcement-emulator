import { expect, test } from "@playwright/test";

/**
 * One test on a page of thousands of rows, then short tests on small pages while its tree is still being read: what the large page must not cost the tests after it (A11-598). Not part of CI.
 * `npx foresay test --project=heavy --workers 1 after-a-large-page`, then each test's `lostEvents` in test-results/announcement-emulator/run.json.
 * How long a small test holds its page after it has typed, as the rest of a test would: a page that closes sooner than its tree can be read beside the large one has no speech. `HELD_MS` overrides it.
 */
const HELD_MS = Number(process.env.HELD_MS ?? 2000);

test("the rows of a large page are walked", async ({ page }) => {
  await page.goto("/rows.html");
  for (let stop = 0; stop < 30; stop++) await page.keyboard.press("Tab");
});

for (const nth of [1, 2, 3]) {
  test(`a short note is typed on a small page, ${nth}`, async ({ page }) => {
    await page.goto("/rows.html?rows=5");
    for (let stop = 0; stop < 3; stop++) await page.keyboard.press("Tab");
    const note = page.locator("input").first();
    await note.pressSequentially("note");
    await expect(note).toHaveValue("note");
    await page.waitForTimeout(HELD_MS);
  });
}
