---
"@a11ign/foresay": minor
---

`install` downloads the runtime bundle from the GitHub Release of the package's version (`<repository>/releases/download/v<version>/`), checks it against the sha256 `pins.json` names, and takes a mirror from `ANNOUNCEMENT_EMULATOR_DOWNLOAD_HOST` (`<host>/v<version>/<file>`). A release's notes carry its measured agreement and its supported Playwright versions.
