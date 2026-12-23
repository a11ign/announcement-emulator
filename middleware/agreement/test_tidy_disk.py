"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tidy_disk.py'   (from the repository root)"""
import os, unittest
from unittest import mock

from tidy_test_home import A11ignHome, OLD, age, tree, write
import tidy_disk
import tidy_passes as tp

GB = tp.GB


class Gentle(A11ignHome):
    def pressed(self, value): write(os.environ[tidy_disk.PRESSURE_ENV], f'some avg10={value} avg60=0.00 avg300=0.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=1\n')

    def files(self, count=3):
        folder = os.path.join(self.d, 'gone')
        for n in range(count): write(os.path.join(folder, 'sub', str(n)))
        return folder

    def test_it_waits_while_the_disk_is_pressed(self):
        folder, waits, failed = self.files(), [], []
        self.pressed('35.0')
        def sleep(seconds):
            self.assertTrue(os.path.exists(os.path.join(folder, 'sub', '0')))
            waits.append(seconds)
            if len(waits) == 3: self.pressed('19.0')
        tidy_disk.Remover(sleep=sleep).remove(folder, failed)
        self.assertEqual((len(waits), os.path.exists(folder), failed), (3, False, []))

    def test_it_pauses_and_asks_again_between_batches(self):
        folder, waits = self.files(5), []
        with mock.patch.object(tidy_disk, 'BATCH_FILES', 2): tidy_disk.Remover(sleep=waits.append).remove(folder, [])
        self.assertEqual(waits, [tidy_disk.PAUSE_S] * 3)

    def test_it_stops_when_the_time_ends_and_goes_on_next_time_with_the_folder_as_old_as_before(self):
        folder = self.files(5); age(folder, OLD)
        before = os.stat(os.path.join(folder, 'sub')).st_mtime_ns
        ticks = iter(range(100))
        with self.assertRaises(tidy_disk.OutOfTime): tidy_disk.Remover(budget=3, clock=lambda: next(ticks)).remove(folder, [])
        left = os.listdir(os.path.join(folder, 'sub'))
        self.assertTrue(0 < len(left) < 5, left)
        self.assertEqual(os.stat(os.path.join(folder, 'sub')).st_mtime_ns, before)
        tidy_disk.Remover().remove(folder, [])
        self.assertFalse(os.path.exists(folder))

    def test_a_link_goes_and_what_it_points_at_stays(self):
        outside = os.path.join(self.d, 'outside'); write(os.path.join(outside, 'precious'))
        folder = self.files(); os.symlink(outside, os.path.join(folder, 'link'))
        before = tree(outside)
        tidy_disk.Remover().remove(folder, [])
        self.assertEqual((os.path.exists(folder), tree(outside)), (False, before))


class Limit(A11ignHome):
    """Sizes are stood in: each recordings.json counts as 10 GB, so the limit of 30 GB holds three passes."""
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(tp, 'size_of', lambda path: sum(10 * GB for _, _, files in os.walk(path) if 'recordings.json' in files) if os.path.isdir(path) else 10 * GB if path.endswith('recordings.json') else 0)
        patch.start(); self.addCleanup(patch.stop)
        write(self.at(tp.TIDIED), '{"tidiedAt": "then", "limitAt": "then"}')

    def reading(self, number, days):
        write(self.at('readings', f'pass-{number}', 'recordings.json')); age(self.at('readings', f'pass-{number}'), days)

    def left(self, *numbers): return [n for n in numbers if not self.tidied(n)]

    def test_the_oldest_recent_passes_go_until_the_limit_holds(self):
        for number, days in ((1, 2.5), (2, 2.0), (3, 1.8), (4, 1.6), (5, 1.4)): self.reading(number, days)
        out = self.run_tidy('--after-pass')
        self.assertEqual(self.left(1, 2, 3, 4, 5), [3, 4, 5], out)

    def test_a_pass_under_24_hours_old_is_never_taken_and_the_listing_says_the_limit_cannot_be_met(self):
        for number in (1, 2, 3, 4): self.reading(number, 0.5)
        out = self.run_tidy()
        self.assertIn('the limit of 30 GB cannot be met: 10.00 GB more', out)
        self.run_tidy('--after-pass')
        self.assertEqual(self.left(1, 2, 3, 4), [1, 2, 3, 4])

    def test_another_keep_reason_beats_the_limit(self):
        for number, days in ((1, 2.5), (2, 2.0), (3, 1.8), (4, 1.6)): self.reading(number, days)
        write(self.at('readings', 'pass-1', 'keep')); age(self.at('readings', 'pass-1'), 2.5)
        self.run_tidy('--after-pass')
        self.assertEqual(self.left(1, 2, 3, 4), [1, 3, 4])

    def test_the_end_of_a_pass_takes_nothing_for_the_limit_until_it_was_applied_by_hand(self):
        write(self.at(tp.TIDIED), '{"tidiedAt": "then"}')
        for number, days in ((1, 2.5), (2, 2.0), (3, 1.8), (4, 1.6)): self.reading(number, days)
        out = self.run_tidy('--after-pass')
        self.assertEqual(self.left(1, 2, 3, 4), [1, 2, 3, 4])
        self.assertIn('is over the limit, and stays until', out)
        self.run_tidy('--apply')
        self.assertEqual(self.left(1, 2, 3, 4), [2, 3, 4])
        self.reading(5, 1.2)
        self.run_tidy('--after-pass')
        self.assertEqual(self.left(2, 3, 4, 5), [3, 4, 5])

    def test_the_two_newest_builds_and_the_newest_mirror_link_stay(self):
        builds = ('99.0.1.1', '159.0.8154.6', '160.0.8195.19')
        for folder in ('cache', 'projects'):
            for build in builds: write(self.at(folder, build, 'f'))
        os.makedirs(self.at('mirror')); write(self.at('bundle', 'b'))
        for name in ('v0.0.9', 'v0.0.10'): os.symlink(self.at('bundle'), self.at('mirror', name))
        self.run_tidy('--after-pass')
        self.assertEqual([sorted(os.listdir(self.at(f))) for f in ('cache', 'projects', 'mirror', 'bundle')], [sorted(builds[1:]), sorted(builds[1:]), ['v0.0.10'], ['b']])


if __name__ == '__main__': unittest.main()
