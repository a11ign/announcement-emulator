"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tidy_tickets.py'   (from the repository root)"""
import json, os, unittest
from unittest import mock

from tidy_test_home import A11ignHome, OLD, age, git, merged, opened, tree, write
import tidy_tickets

RUNS_ALONE = "the tidy looks at every process of the computer, another test's too"      # side_by_side.py

APPLY = ('--apply', '--area', 'tickets')


class Tickets(A11ignHome):
    def of_801(self):
        """A ticket's folders of each kind: under the a11ign folder, inside a loop home, in the temporary folder."""
        os.makedirs(os.path.join(self.base, 'dev-loop', 'readings'))
        found = [self.folder('a11-801'), self.folder('dev-loop-a11-801-base'), self.folder('dev-loop', 'a11-801'), self.folder('a11-801', root=self.temporary), self.folder('run-t-A11-801', root=self.temporary)]
        loose = os.path.join(self.temporary, 'a11-801-pr.md'); write(loose); age(loose, OLD)
        return found + [loose]

    def assert_all_kept(self, folders, reason):
        out = self.run_tidy(*APPLY)
        self.assertEqual([os.path.exists(f) for f in folders], [True] * len(folders), out)
        self.assertIn(reason, out)

    def test_the_folders_of_a_done_and_old_ticket_go_and_nothing_else(self):
        folders = self.of_801()
        others = [self.folder(name) for name in ('production-exam-4-a11-765', 'modal-a11-801', 'frozen-pages', 'dev-loop', 'a11-8010x')] + [self.folder('a11844', root=self.temporary)]
        self.github(merged=[merged('Closes A11-801'), merged('closes A11-765')])
        self.run_tidy(*APPLY)
        self.assertEqual([os.path.exists(f) for f in folders], [False] * len(folders))
        self.assertEqual([os.path.exists(f) for f in others], [True] * len(others))
        with open(os.path.join(self.base, 'tidy.json')) as f: self.assertIn('tickets', json.load(f))

    def test_only_refs_keeps_them(self):
        folders = self.of_801(); self.github(merged=[merged('Refs A11-801\nCloses: none — step 1 of 2 of A11-801')])
        self.assert_all_kept(folders, 'no merged pull request closes it')

    def test_a_search_hit_for_another_key_keeps_them(self):
        folders = self.of_801(); self.github(merged=[merged('Closes A11-8011'), merged('Closes A11-80\nsee A11-801')])
        self.assert_all_kept(folders, 'no merged pull request closes it')

    def test_an_open_pull_request_that_names_the_key_keeps_them(self):
        folders = self.of_801()
        for how in (opened(body='Refs A11-801'), opened(body='Closes A11-801'), opened(branch='admin/a11-801-more')):
            with self.subTest(how):
                self.github(merged=[merged('Closes A11-801')], opened=[how])
                self.assert_all_kept(folders, 'an open pull request names it: https://example.invalid/pull/1')

    def test_a_merge_under_3_days_ago_keeps_them(self):
        folders = self.of_801(); self.github(merged=[merged('Closes A11-801', 20), merged('Closes A11-801', 2)])
        self.assert_all_kept(folders, 'merged less than 3 days ago')

    def test_a_new_file_in_one_keeps_them_all(self):
        folders = self.of_801(); self.github(merged=[merged('Closes A11-801')])
        write(os.path.join(folders[0], 'sub', 'new'))
        self.assert_all_kept(folders, 'changed less than 3 days ago')

    def test_gh_failing_keeps_them_and_is_said(self):
        folders = self.of_801(); self.github(fails=True)
        self.assert_all_kept(folders, 'not known to be Done: gh failed: API rate limit exceeded')

    def test_a_live_runs_folder_is_kept_with_the_others_of_its_key(self):
        folders = self.of_801(); self.github(merged=[merged('Closes A11-801')])
        process = self.child_in(os.path.join(folders[0], 'sub'))
        self.assert_all_kept(folders, f'in use by process {process.pid} (')

    def test_a_process_working_in_the_keys_worktree_keeps_them(self):
        folders = self.of_801(); self.github(merged=[merged('Closes A11-801')])
        worktree = os.path.join(self.d, 'repos', 'A11-801', 'emulator'); os.makedirs(worktree)
        process = self.child_in(worktree)
        self.assert_all_kept(folders, f'in use by process {process.pid} (')

    def test_a_keep_file_and_a_link_from_elsewhere_keep_them(self):
        folders = self.of_801(); self.github(merged=[merged('Closes A11-801')])
        write(os.path.join(folders[1], 'keep')); age(folders[1], OLD)
        self.assert_all_kept(folders, 'marked to keep')
        os.remove(os.path.join(folders[1], 'keep')); age(folders[1], OLD)
        os.makedirs(os.path.join(self.base, 'other')); os.symlink(os.path.join(folders[0], 'sub'), os.path.join(self.base, 'other', 'link'))
        self.assert_all_kept(folders, 'linked to by other/link')

    def test_a_folder_marked_after_the_list_was_made_is_left(self):
        folder = self.folder('a11-801'); self.github(merged=[merged('Closes A11-801')])
        listing = tidy_tickets.listing
        def and_then_marked(*plan): write(os.path.join(folder, 'keep')); return listing(*plan)
        with mock.patch.object(tidy_tickets, 'listing', and_then_marked): out = self.run_tidy(*APPLY)
        self.assertTrue(os.path.exists(os.path.join(folder, 'sub', 'file')), out)
        self.assertIn('left    ~/.local/share/a11ign/a11-801  marked to keep', out)

    def test_a_checkout_with_work_that_is_nowhere_else_stays_and_the_rest_goes(self):
        folder = self.folder('dev-loop-a11-801'); self.github(merged=[merged('Closes A11-801')])
        clones = {name: os.path.join(folder, name) for name in ('unpushed', 'uncommitted', 'pushed')}
        for name, clone in clones.items():
            os.makedirs(clone); git(clone, 'init', '-q'); write(os.path.join(clone, 'a')); git(clone, 'add', 'a'); git(clone, 'commit', '-qm', 'a')
            if name != 'unpushed': git(clone, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
        write(os.path.join(clones['uncommitted'], 'b'))
        age(folder, OLD)
        out = self.run_tidy(*APPLY)
        self.assertEqual({name: os.path.exists(c) for name, c in clones.items()}, {'unpushed': True, 'uncommitted': True, 'pushed': False})
        self.assertFalse(os.path.exists(os.path.join(folder, 'sub')))
        self.assertIn('a checkout with uncommitted changes or commits on no remote', out)

    def test_the_repository_of_a_spared_worktree_stays_with_it(self):
        folder = self.folder('a11-801'); self.github(merged=[merged('Closes A11-801')])
        clone, worktree = os.path.join(folder, 'base'), os.path.join(folder, 'wt')
        os.makedirs(clone); git(clone, 'init', '-q'); write(os.path.join(clone, 'a')); git(clone, 'add', 'a'); git(clone, 'commit', '-qm', 'a'); git(clone, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
        git(clone, 'worktree', 'add', '-q', '--detach', worktree); write(os.path.join(worktree, 'staged')); git(worktree, 'add', 'staged')
        age(folder, OLD)
        self.run_tidy(*APPLY)
        git(worktree, 'cat-file', '-e', ':staged')
        self.assertFalse(os.path.exists(os.path.join(folder, 'sub')))

    def test_an_open_pull_request_that_names_the_key_later_in_a_list_or_by_its_address_keeps_them(self):
        folders = self.of_801()
        for body in ('Refs A11-800, A11-801', 'Closes A11-800 and A11-801', 'Refs https://linear.app/a11ign/issue/A11-801/some-title'):
            with self.subTest(body):
                self.github(merged=[merged('Closes A11-801')], opened=[opened(body=body)])
                self.assert_all_kept(folders, 'an open pull request names it')

    def test_an_out_folder_of_a_pass_inside_a_loop_home_belongs_to_the_pass_rule(self):
        os.makedirs(os.path.join(self.base, 'dev-loop', 'readings'))
        out = os.path.join(self.base, 'dev-loop', 'a11-801-r1'); write(os.path.join(out, 'pass.json'), '{}'); age(out, OLD)
        self.github(merged=[merged('Closes A11-801')])
        self.run_tidy(*APPLY)
        self.assertTrue(os.path.exists(out))

    def test_a_dry_run_lists_sizes_and_the_folders_no_rule_knows_and_removes_nothing(self):
        self.folder('a11-801'); self.folder('a11-802'); self.folder('fleet-records'); self.github(merged=[merged('Closes A11-801')])
        before = tree(self.base)
        out = self.run_tidy()
        self.assertEqual(tree(self.base), before)
        self.assertRegex(out, r'remove  ~/\.local/share/a11ign/a11-801  \d+\.\d MB  A11-801 is Done')
        self.assertRegex(out, r'to remove: \d+\.\d MB from 1 ticket folders and files')
        self.assertRegex(out, r'keep    ~/\.local/share/a11ign/a11-802  \d+\.\d MB  no merged pull request closes it')
        self.assertRegex(out, r'left alone  fleet-records  \d+\.\d MB')


class Command(A11ignHome):
    def test_plain_apply_leaves_tickets_and_exams_alone(self):
        folder, exam = self.folder('a11-801'), self.folder('production-exam-9', 'bundle')
        self.github(merged=[merged('Closes A11-801')])
        self.run_tidy('--apply')
        self.assertTrue(os.path.exists(folder)); self.assertTrue(os.path.exists(exam))

    def test_after_pass_removes_nothing_in_an_area_with_no_first_removal_and_says_how_to_list_them(self):
        folder = self.folder('a11-801'); self.folder('production-exam-9', 'bundle'); self.github(merged=[merged('Closes A11-801')])
        write(self.at('tidy.json'), '{}')
        out = self.run_tidy('--after-pass')
        self.assertTrue(os.path.exists(folder))
        self.assertIn('nothing was removed of the tickets and exams', out)

    def test_after_pass_removes_in_an_area_that_was_removed_from_by_hand(self):
        write(self.at('tidy.json'), '{}'); write(os.path.join(self.base, 'tidy.json'), json.dumps({'tickets': 'then'}))
        folder = self.folder('a11-801'); self.github(merged=[merged('Closes A11-801')])
        self.run_tidy('--after-pass')
        self.assertFalse(os.path.exists(folder))

    def test_after_pass_tidies_another_loop_home_only_where_it_has_tidy_json(self):
        write(self.at('tidy.json'), '{}')
        kept = {}
        for name, marked in (('dev-loop-b', True), ('dev-loop-c', False)):
            home = os.path.join(self.base, name); kept[name] = os.path.join(home, 'readings', 'pass-1', 'recordings.json')
            write(kept[name]); age(home, OLD)
            if marked: write(os.path.join(home, 'tidy.json'), '{}')
        self.run_tidy('--after-pass')
        self.assertEqual({name: os.path.exists(path) for name, path in kept.items()}, {'dev-loop-b': False, 'dev-loop-c': True})


if __name__ == '__main__': unittest.main()
