"""What a change reaches (reach.py, A11-1263)."""
import json, os, pathlib, subprocess, sys, unittest

import reach

HERE = pathlib.Path(__file__).resolve().parent
REPOSITORY = HERE.parent.parent
ALL = set(reach.GROUPS)


def groups_of(*paths): return {group for group, runs in reach.reached(list(paths)).items() if runs}


def printed(event, *paths):
    done = subprocess.run([sys.executable, str(HERE / 'reach.py'), event], input=''.join(f'{path}\n' for path in paths), capture_output=True, text=True, check=True)
    return dict(line.split('=', 1) for line in done.stdout.splitlines())


class Reach(unittest.TestCase):
    def test_texts_only_start_nothing(self):
        self.assertEqual(groups_of('docs/a.md', '.changeset/a.md', '.acceptance/a.md'), set())

    def test_a_test_of_the_package_alone_starts_nothing(self):
        self.assertEqual(groups_of('middleware/src/ci-shape.test.ts', 'middleware/src/open/a.test.ts', 'middleware/src/ci-shape.types.ts'), set())

    def test_the_runtime_reaches_all_but_the_sample_suite_and_its_memory(self):
        self.assertEqual(groups_of('middleware/runtime/predictor/predictor.py'), {'runtime', 'agreement', 'benchmark', 'core'})

    def test_the_page_script_reaches_the_sample_suite_too(self):
        self.assertEqual(groups_of('middleware/runtime/page_script.py'), {'runtime', 'agreement', 'benchmark', 'core', 'suite'})

    def test_the_package_reaches_the_browser_tests_the_counts_and_the_packed_package(self):
        self.assertEqual(groups_of('middleware/src/run.ts'), {'runtime', 'agreement', 'benchmark', 'core'})

    def test_the_test_site_reaches_the_browser_tests_that_serve_it(self):
        self.assertIn('runtime', groups_of('middleware/test-site/serve.mjs'))

    def test_what_the_memory_limits_and_readings_import_reaches_them(self):
        for path in ('q3/shapes.py', 'emu/gen_tables.py', 'middleware/runtime/replay.py'):
            with self.subTest(path): self.assertLessEqual({'memory-limit', 'readings-and-keys'}, groups_of(path))

    def test_the_agreement_measure_reaches_its_memory_limits(self):
        self.assertEqual(groups_of('middleware/agreement/dev_loop.py'), {'runtime', 'agreement', 'benchmark', 'memory-limit', 'readings-and-keys'})

    def test_the_benchmark_alone_reaches_the_counts(self):
        self.assertEqual(groups_of('middleware/benchmark/compare.py'), {'benchmark'})

    def test_one_reached_file_among_texts_is_enough(self):
        self.assertEqual(groups_of('docs/a.md', 'middleware/benchmark/compare.py'), {'benchmark'})

    def test_the_workflow_the_plan_the_pins_and_the_packages_reach_everything(self):
        for path in ('.github/workflows/ci.yml', 'middleware/ci-plan/reach.py', 'pins.env', 'package.json', 'pnpm-lock.yaml', 'pnpm-workspace.yaml', 'middleware/package.json'):
            with self.subTest(path): self.assertEqual(groups_of(path), ALL)

    def test_a_file_no_list_names_reaches_everything(self):
        for path in ('new-folder/a.py', 'middleware/new-folder/a.ts', '.gitignore', '"middleware/runtime/\\303\\251.py"'):
            with self.subTest(path): self.assertEqual(groups_of('docs/a.md', path), ALL)

    def test_a_diff_that_names_nothing_reaches_everything(self):
        self.assertEqual(groups_of(), ALL)
        self.assertEqual(groups_of(''), ALL)

    def test_every_list_is_of_files_that_are_there(self):
        tracked = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=REPOSITORY, capture_output=True, text=True, check=True).stdout.splitlines()
        for pattern in sorted({pattern for patterns in (*reach.GROUPS.values(), reach.EVERYTHING) for pattern in patterns}):
            with self.subTest(pattern): self.assertTrue(any(reach.matches(path, (pattern,)) for path in tracked) or os.path.exists(REPOSITORY / pattern), pattern)


class Printed(unittest.TestCase):
    def test_a_pull_request_of_texts_runs_no_group(self):
        self.assertEqual(printed('pull_request', 'docs/a.md'), {'runtime': 'false', 'agreement': 'false', 'benchmark': 'false', 'core': 'false', 'sample-suite-parts': '[]'})

    def test_the_merge_queue_runs_every_group_whatever_changed(self):
        out = printed('merge_group', 'docs/a.md')
        self.assertEqual(json.loads(out.pop('sample-suite-parts')), ['suite', 'memory-limit', 'readings-and-keys'])
        self.assertEqual(out, {'runtime': 'true', 'agreement': 'true', 'benchmark': 'true', 'core': 'true'})


if __name__ == '__main__': unittest.main()
