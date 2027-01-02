"""A11-1237: a page that did not load for the password check is loaded once more. The script runs under node against a stand-in `@playwright/test`: no browser."""
import contextlib, json, os, tempfile, unittest

import quiet_monitoring  # noqa: F401
import production_exam as pe

# a page's address says how many loads of it fail; a loaded page whose address holds `login` shows a password field
STAND_IN = r'''
const fs = require("node:fs");
const loads = {};
exports.chromium = { launch: async () => ({
  close: async () => fs.writeFileSync("loads.json", JSON.stringify(loads)),
  newContext: async () => ({ close: async () => {}, newPage: async () => {
    let at;
    return {
      goto: async (url) => { at = url; loads[url] = (loads[url] || 0) + 1; if (loads[url] <= Number(new URL(url).searchParams.get("fails"))) throw new Error("not loaded"); },
      waitForTimeout: async () => {},
      locator: () => ({ count: async () => (at.includes("login") ? 1 : 0) }),
    };
  } }),
}) };
'''
LOADS_AT_ONCE, LOADS_LATER, LOADS_NEVER = 'https://a.example/login?fails=0', 'https://b.example/login?fails=1', 'https://c.example/?fails=9'


class SecondLoad(unittest.TestCase):
    def test_a_page_that_loads_the_second_time_is_answered_and_one_that_never_loads_is_null(self):
        with tempfile.TemporaryDirectory() as folder:
            stand_in = os.path.join(folder, 'node_modules', '@playwright', 'test')
            os.makedirs(stand_in)
            with open(os.path.join(stand_in, 'index.js'), 'w', encoding='utf-8') as f: f.write(STAND_IN)
            with contextlib.chdir(folder):
                found = pe.password_fields([LOADS_AT_ONCE, LOADS_LATER, LOADS_NEVER], 'chrome')
                loads = pe.load('loads.json')
        self.assertEqual(found, {LOADS_AT_ONCE: True, LOADS_LATER: True, LOADS_NEVER: None})
        self.assertEqual(loads, {LOADS_AT_ONCE: 1, LOADS_LATER: 2, LOADS_NEVER: 2})


if __name__ == '__main__': unittest.main()
