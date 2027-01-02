# Moving to the add-on

Predicts what the NVDA screen reader would say, built on NVDA's open-source code. Not affiliated with NV Access.

**Everything Foresay reports is a prediction. It is advisory and never evidence** of what NVDA says.

Playwright support is an add-on, `@a11ign/foresay-playwright`, and `@a11ign/foresay` asks for no Playwright. The name `@a11ign/foresay` has two version lines:

- The **earlier line** is what a project that imports `withAnnouncements` from `@a11ign/foresay` has installed. It holds no code of its own: it gives the same names, subpaths and commands as before, from the add-on, which depends on the later line, installed beneath it.
- The **later line** is Foresay without Playwright: the SDK, `open`, `install` and `doctor`.

*Not on npm yet: nothing is published, and no version number is chosen. The one rule a release keeps: the earlier line's version is lower than the later line's, and outside the range the add-on accepts.*

## Which versions work together

| Your project installs | You import and run | What works |
|---|---|---|
| `@a11ign/foresay`, earlier line, with `@playwright/test` (npm or pnpm) | `@a11ign/foresay`, `/reporter`, `/core`, `npx foresay test`, `open`, `install`, `doctor` | As before, with no change to your files |
| `@a11ign/foresay`, later line, and `@a11ign/foresay-playwright` of the same version, with `@playwright/test` | `withAnnouncements` from `@a11ign/foresay-playwright`, `npx foresay-playwright test` and `doctor`, and everything of Foresay's | The new way |
| `@a11ign/foresay`, later line, alone | `@a11ign/foresay`, `/core`, `npx foresay open`, `install`, `doctor` | Foresay with no Playwright. `withAnnouncements` and `/reporter` are not there: an import of them fails by name, and `foresay test` says what to install |
| `@a11ign/foresay-playwright` with the earlier line as `@a11ign/foresay` | | Not supported: the add-on does not accept the earlier line's version |

Three things differ on the earlier line:

- **Playwright is installed with it.** The add-on needs `@playwright/test`, so npm installs it even where your project used `open` alone. Its type declarations, `/core`'s too, need Playwright's, so a project that leaves peers out (`--omit=peer`) and type-checks with `skipLibCheck: false` fails. To have Foresay without Playwright, move to the later line.
- **`foresay doctor`, `foresay install` and a report name the later line's version**, which is the code that runs.
- **With pnpm, your project cannot import `@a11ign/foresay-playwright`**, which is not a dependency of its own. Go on importing `@a11ign/foresay`, or move as below.

## Move

1. Install the later line and the add-on, both as dependencies of your project:

```sh
npm i -D @a11ign/foresay@preview @a11ign/foresay-playwright@preview
```

2. Change the package's name in what you import from it:

| Before | After |
|---|---|
| `import { withAnnouncements, readListsAsNvda } from "@a11ign/foresay"` | `from "@a11ign/foresay-playwright"` |
| `import type { Options } from "@a11ign/foresay"` | `from "@a11ign/foresay-playwright"` |
| `"@a11ign/foresay/reporter"` | `"@a11ign/foresay-playwright/reporter"` |
| `npx foresay doctor`, for Playwright's lines | `npx foresay-playwright doctor` |

`npx foresay test` goes on working, and runs the add-on's `test`. `@a11ign/foresay/core` is unchanged.

The options and their defaults, the attachment names, `test-results/announcement-emulator/`, `run.json` and the environment variables are the same. How the add-on is used is in [Foresay in Playwright tests](playwright.md).

## Go back

A project stays on the earlier line until it changes its own version range, so to go back, restore your `package.json`, lock file and imports.

More on the project is in its [README](https://github.com/a11ign/foresay/blob/main/README.md).
