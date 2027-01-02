# @a11ign/foresay-playwright

[Foresay](../middleware/README.md)'s add-on for Playwright: one line in the config, and each test's report gets what the NVDA screen reader is predicted to say.

```ts
import { defineConfig } from "@playwright/test";
import { withAnnouncements } from "@a11ign/foresay-playwright";

export default withAnnouncements(defineConfig({ testDir: "./tests" }));
```

`npx foresay-playwright test` runs your tests the same way without changing a file, and `npx foresay-playwright doctor` says what they will run in.
Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.
The prediction is advisory, never evidence.
