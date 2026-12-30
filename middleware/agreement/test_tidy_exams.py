"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tidy_exams.py'   (from the repository root)"""
import os, unittest
from unittest import mock

from tidy_test_home import A11ignHome, OLD, age, git, tree, write
import tidy_exams
import tidy_keeps

RUNS_ALONE = "the tidy looks at every process of the computer, another test's too"      # side_by_side.py

APPLY = ('--apply', '--area', 'exams')
A, B = '160.0.8195.19', '159.0.8154.6'
STAYS = ('hars/a.har', 'hars/recording-1.jsonl', 'snapshots/s/index.html', 'index-before-a11-1/i', 'records/r.json', 'records/recording-1.jsonl', 'job-kept/j.json', 'gate-job/g', 'serve.json', 'check.json',
         f'readings/{B}/report.json', 'readings-replaced-a11-1/r', f'macos-merged-{A}/held-out/report.json', f'macos-merged-{B}/held-out/report.json', 'macos-partial/p', 'score/s', 'units/u', 'shots/s.png',
         'macos-gap/out/pages.md', 'macos-gap/dump.jsonl', 'select.sh', 'unknown/x')
GOES = ('readings/x/recording-1.jsonl', 'macos-gap/rec/F/recording-2.jsonl.gz', 'macos-gap/rec3/dump.jsonl', 'batches/b', 'batches-2/b', 'bundle/b', 'pack/p', 'mirror/m', 'cache/c', 'projects/p',
        f'macos-download/x-{A}-shard-1/f', f'macos-download/x-{B}-shard-1/f', f'macos-shards-{A}/shard-1/held-out/{A}/r', 'build.log', 'serve.requests')


class Exams(A11ignHome):
    def setUp(self):
        super().setUp()
        self.checkout = os.path.join(self.d, 'checkout')
        for name in ('production-exam-9', 'production-exam-9b'): write(os.path.join(self.checkout, 'middleware', 'results', name, 'bars.txt'))
        git(self.checkout, 'init', '-q'); git(self.checkout, 'add', '.'); git(self.checkout, 'commit', '-qm', 'results'); git(self.checkout, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
        patch = mock.patch.object(tidy_exams, 'HERE', self.checkout); patch.start(); self.addCleanup(patch.stop)

    def an_exam(self, name='production-exam-9', files=STAYS + GOES):
        home = os.path.join(self.base, name)
        for path in files: write(os.path.join(home, path), path)
        age(home, OLD)
        return home

    def there(self, home, paths): return [p for p in paths if os.path.exists(os.path.join(home, p))]

    def test_each_file_kind_stays_or_goes(self):
        home = self.an_exam()
        self.run_tidy(*APPLY)
        self.assertEqual((self.there(home, STAYS), self.there(home, GOES)), (list(STAYS), []))

    def test_a_dry_run_removes_nothing_and_lists_sizes(self):
        self.an_exam(); before = tree(self.base)
        out = self.run_tidy()
        self.assertEqual(tree(self.base), before)
        self.assertRegex(out, r'remove  production-exam-9  \d+\.\d MB  .*bundle.*1 recordings in macos-gap/rec3/')
        self.assertRegex(out, r'keep    production-exam-9/hars  \d+\.\d MB  cannot be made again')
        self.assertRegex(out, r'to remove: \d+\.\d MB from 1 exam homes')

    def test_results_that_are_not_on_origin_main_keep_everything(self):
        home = self.an_exam('production-exam-8')
        out = self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, GOES), list(GOES))
        self.assertIn('its scored results are not on origin/main', out)

    def test_what_would_go_being_new_keeps_the_home(self):
        home = self.an_exam(); write(os.path.join(home, 'bundle', 'new'))
        out = self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, GOES), list(GOES))
        self.assertRegex(out, r'changed less than 3 days ago: \d+\.\d MB goes later, of .*bundle')

    def test_macos_shards_without_a_merged_report_for_their_build_stay(self):
        home = self.an_exam(files=(f'macos-shards-{B}/shard-1/r', f'macos-download/x-{B}-shard-1/f', f'macos-merged-{A}/report.json', 'bundle/b'))
        out = self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, (f'macos-shards-{B}', 'macos-download', 'bundle')), [f'macos-shards-{B}', 'macos-download'])
        self.assertIn(f'no merged report for {B}', out)

    def test_a_projects_that_another_home_links_to_stays_and_so_does_the_link(self):
        home, other = self.an_exam(), self.an_exam('production-exam-9b', files=('bundle/b',))
        os.symlink(os.path.join(home, 'projects'), os.path.join(other, 'projects'))
        out = self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, ('projects/p', 'bundle/b')), ['projects/p'])
        self.assertTrue(os.path.islink(os.path.join(other, 'projects')))
        self.assertIn('linked to by production-exam-9b/projects', out)

    def test_a_live_runs_home_is_kept_whole(self):
        home = self.an_exam()
        process = self.child_in(os.path.join(home, 'hars'))
        out = self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, GOES), list(GOES))
        self.assertIn(f'in use by process {process.pid} (', out)

    def test_a_home_marked_after_the_list_was_made_is_left(self):
        home = self.an_exam()
        listing = tidy_exams.listing
        def and_then_marked(plan): write(os.path.join(home, 'keep')); return listing(plan)
        with mock.patch.object(tidy_exams, 'listing', and_then_marked): out = self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, GOES), list(GOES), out)
        self.assertIn('left    production-exam-9  marked to keep', out)

    def test_a_keep_file_at_the_top_keeps_the_home_and_in_a_part_keeps_that_part(self):
        home = self.an_exam(files=('bundle/b', 'cache/c', 'bundle/keep'))
        self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, ('bundle/b', 'cache/c')), ['bundle/b'])
        write(os.path.join(home, 'keep')); write(os.path.join(home, 'pack', 'p')); age(home, OLD)
        self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, ('pack/p',)), ['pack/p'])

    def test_a_link_to_a_folder_above_a_part_keeps_it(self):
        home = self.an_exam(files=('macos-gap/rec/a.jsonl', 'bundle/b'))
        os.makedirs(os.path.join(self.base, 'other')); os.symlink(os.path.join(home, 'macos-gap'), os.path.join(self.base, 'other', 'link'))
        self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, ('macos-gap/rec/a.jsonl', 'bundle/b')), ['macos-gap/rec/a.jsonl'])

    def test_a_keep_file_at_any_depth_keeps_the_parts_around_it(self):
        kept = ('macos-gap/rec/a.jsonl', 'out/rec/a.jsonl', 'projects/p')
        home = self.an_exam(files=kept + ('macos-gap/keep', 'out/rec/keep', 'projects/deep/er/keep', 'bundle/b'))
        self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, kept + ('bundle/b',)), list(kept))

    def test_what_the_last_full_pass_names_stays(self):
        home = self.an_exam(files=('cache/c', 'bundle/b'))
        write(os.path.join(self.d, '.local', 'share', 'a11ign', 'dev-loop-last-full.json'), '{"out": "%s"}' % os.path.join(home, 'cache'))
        self.run_tidy(*APPLY)
        self.assertEqual(self.there(home, ('cache/c', 'bundle/b')), ['cache/c'])

    def test_saved_pages_that_a_round_or_the_frozen_pages_service_is_served_from_stay(self):
        rounds = os.path.join(self.d, 'rounds.txt'); write(rounds, '# snapshots=production-exam-9b\nresults/x snapshots=production-exam-9\n')
        served, other = self.an_exam(files=('snapshots/s', 'bundle/b')), self.an_exam('production-exam-9b', files=('bundle/b',))
        write(os.path.join(self.d, tidy_keeps.SERVICE_ENV), f'FROZEN_HOME={other}\n')
        with mock.patch.object(tidy_keeps, 'ROUNDS', rounds):
            keeps = tidy_keeps.Keeps()
            self.assertEqual(keeps.of(os.path.join(served, 'snapshots')), ['named by rounds.txt'])
            self.assertEqual(keeps.of(os.path.join(other, 'snapshots')), ['read by the frozen-pages service'])
            self.assertEqual(keeps.of(os.path.join(served, 'bundle')), [])


if __name__ == '__main__': unittest.main()
