"""A11-1184: the check that no runtime test skips in every job, over folders of stand-in modules."""
import contextlib, io, json, os, tempfile, unittest

import suite

BROWSER = "NEEDS = '@playwright/test'\n"


def module(body, head=''):
    return f"import unittest\n{head}class T(unittest.TestCase):\n    def test_it(self):\n        {body}\n"


class OverStandIns(unittest.TestCase):
    def ran(self, run, modules):
        """(the exit code, what was printed) of `run(folder)` over a folder of `modules`."""
        with tempfile.TemporaryDirectory() as folder:
            for name, source in modules.items():
                with open(os.path.join(folder, f'{name}.py'), 'w') as file: file.write(source)
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed): status = run(folder)
        return status, printed.getvalue()

    def shard(self, modules): return self.ran(lambda folder: suite.browser('1/1', folder), modules)

    def test_a_skip_in_a_module_that_needs_a_browser_fails_its_shard(self):
        for body, head in (("self.skipTest('no Chromium')", ''), ('pass', "def setUpModule(): raise unittest.SkipTest('no Chromium')\n"), ("\n        with self.subTest(1): self.skipTest('no Chromium')", '')):
            with self.subTest(body=body, head=head):
                status, printed = self.shard({'test_a': module(body, BROWSER + head)})
                self.assertEqual(status, 1)
                self.assertIn('was skipped: no Chromium', printed)

    def test_a_skip_of_a_class_in_its_set_up_fails_its_shard(self):
        source = module('pass', BROWSER) + "    @classmethod\n    def setUpClass(cls): raise unittest.SkipTest('no Chromium')\n"
        status, printed = self.shard({'test_a': source})
        self.assertEqual(status, 1)
        self.assertIn('0 of its 1 tests ran', printed)

    def test_nvda_fails_on_a_skip_in_a_module_that_needs_no_browser_and_not_on_one_that_does(self):
        skips = "self.skipTest('needs what no job has')"
        status, printed = self.ran(suite.nvda, {'test_a': module(skips), 'test_b': module('pass')})
        self.assertEqual(status, 1)
        self.assertIn('::error::test_a: ', printed)
        self.assertEqual(self.ran(suite.nvda, {'test_a': module(skips, BROWSER), 'test_b': module('pass')})[0], 0)

    def test_a_printed_line_that_says_skipped_fails_neither(self):
        printing = {'test_a': module("print('<skipped force kill of the browser>')", BROWSER)}
        self.assertEqual(self.shard(printing)[0], 0)
        self.assertEqual(self.ran(suite.nvda, {'test_a': module("print('... skipped ')")})[0], 0)

    def test_a_failed_test_a_module_that_cannot_be_loaded_and_a_process_that_ends_early_fail_both(self):
        for source in (module('self.fail()'), 'import no_such_module\n', module('os._exit(0)', 'import os\n')):
            for run, head in ((self.shard, BROWSER), (lambda modules: self.ran(suite.nvda, modules), '')):
                with self.subTest(source=source, head=head): self.assertEqual(run({'test_a': head + source})[0], 1)

    def test_a_module_in_which_no_test_runs_fails_both(self):
        orphan = 'def test_orphan(): assert False\n'      # no TestCase holds it, so unittest finds no test
        self.assertIn('no test ran', self.shard({'test_a': BROWSER + orphan})[1])
        for head in ('', BROWSER):
            with self.subTest(head=head): self.assertEqual(self.ran(suite.nvda, {'test_a': head + orphan})[0], 1)

    def test_a_shard_that_was_dealt_nothing_fails(self):
        status, printed = self.ran(lambda folder: suite.browser('2/2', folder), {'test_a': module('pass', BROWSER)})
        self.assertEqual(status, 1)
        self.assertIn('no test module to run', printed)

    def test_a_module_that_runs_alone_runs_after_the_others(self):
        alone = BROWSER + "RUNS_ALONE = 'it times a browser'\n"
        status, printed = self.shard({'test_a': module("print('ran alone')", alone), 'test_b': module("time.sleep(1); print('ran beside others')", BROWSER + 'import time\n')})
        self.assertEqual(status, 0)
        self.assertLess(printed.index('ran beside others'), printed.index('ran alone'))


class Finding(unittest.TestCase):
    def test_a_browser_is_needed_by_name_and_through_any_number_of_imports(self):
        found = {'test_named': BROWSER, 'test_chrome': "x = 'AE_CHROME'\n", 'test_once': 'from test_named import x\n', 'test_twice': 'import test_once as once\n',
                 'test_inside': 'def f():\n    from test_twice import x\n', 'test_other': 'import unittest\nfrom replay import x\n'}
        self.assertEqual(suite.needing_browser(found), set(found) - {'test_other'})

    def test_every_module_that_needs_a_browser_is_dealt_to_exactly_one_shard(self):
        needing = suite.needing_browser(suite.sources(suite.TESTS))
        self.assertIn('test_a11_1164_live', needing)
        with open(suite.SECONDS) as file: seconds = json.load(file)
        shares = suite.dealt(needing, seconds, 4)
        self.assertEqual(sorted(sum(shares, [])), sorted(needing))
        self.assertTrue(all(shares))
        self.assertLessEqual(set(seconds), needing, 'a timed module is gone or needs no browser')

    def test_the_longest_is_dealt_first_to_the_share_with_the_least(self):
        self.assertEqual(suite.dealt(['a', 'b', 'c', 'd'], {'a': 10, 'b': 100, 'c': 90}, 2), [['b', 'a'], ['c', 'd']])


if __name__ == '__main__': unittest.main()
