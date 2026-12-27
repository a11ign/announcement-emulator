"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_loop_home.py'   (from the repository root)

A11-1032: dev_loop.sh reads in no home of another ticket and none of the Owner's from a ticket's worktree. The script run is the real one, copied into a made-up worktree; what it would start is stood in for."""
import os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import loop_home

NOBODY = '/srv/home'      # a HOME that names no ticket, wherever the suite runs


class Whose(unittest.TestCase):
    def setUp(self):
        env = mock.patch.dict(os.environ, {'HOME': NOBODY}); env.start(); self.addCleanup(env.stop)

    def refused(self, checkout, home): return loop_home.refusal(checkout, home.replace('~', NOBODY))

    def test_a_home_is_the_tickets_the_owners_or_nobodys(self):
        ticket = '/srv/.tickets/A11-7/repo/middleware/agreement'
        for home in ('~/.local/share/a11ign/dev-loop', '~/.local/share/a11ign/dev-loop-owner-1222', '~/.local/share/a11ign/dev-loop-a11-9', '~/.local/share/a11ign/a11-70', '/srv/tmp/run-t-A11-9/s/home', '/srv/dev-loop-a11-9-base/inner'):
            with self.subTest(home): self.assertIsNotNone(self.refused(ticket, home))
        for home in ('~/.local/share/a11ign/dev-loop-a11-7', '~/.local/share/a11ign/dev-loop-a11-7-b', '~/.local/share/a11ign/A11-7', '/srv/tmp/run-t-a11-7/home', '~/.local/share/a11ign/frozen-pages', '/srv/elsewhere/dev-loop', '/srv/dev-loop-a11-9/dev-loop-a11-7'):
            with self.subTest(home): self.assertIsNone(self.refused(ticket, home))

    def test_the_checkouts_ticket_is_its_deepest_folder_that_names_one_and_one_with_none_is_refused_nothing(self):
        owners = '~/.local/share/a11ign/dev-loop'
        self.assertIn('a worktree of A11-7', self.refused('/srv/run-t-A11-9/a11-7/repo', owners))
        self.assertIn('a worktree of A11-7', self.refused('/srv/run-t-a11-7/repo', owners))
        for checkout in ('/srv/repos/announcement-emulator', '/srv/a11-7-notes/repo'):
            self.assertIsNone(self.refused(checkout, owners))


class TheScript(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir='/tmp'); self.addCleanup(folder.cleanup)      # not under $TMPDIR, which on the agents host is some ticket's
        self.d = os.path.realpath(folder.name); self.log = os.path.join(self.d, 'calls')
        self.share = os.path.join(self.d, '.local', 'share', 'a11ign')
        bin_ = os.path.join(self.d, 'bin')
        # python3 says what it was asked, and only the check of the home really runs
        self.stand_in(bin_, 'python3', f'echo "python3 $(basename "$1") $2" >> "{self.log}"\ncase "$1" in */loop_home.py) exec "{sys.executable}" "$@" ;; esac')
        for name in ('atomaut', 'agent-org', 'flock', 'systemd-run', 'node', 'pnpm', 'npm', 'npx'): self.stand_in(bin_, name, f'echo "{name} $*" >> "{self.log}"')
        self.path = bin_ + os.pathsep + '/usr/bin' + os.pathsep + '/bin'

    def stand_in(self, folder, name, body):
        os.makedirs(folder, exist_ok=True); path = os.path.join(folder, name)
        with open(path, 'w') as f: f.write('#!/bin/sh\n' + body + '\n')
        os.chmod(path, 0o755)

    def checkout(self, *under):
        here = os.path.join(self.d, *under, 'middleware', 'agreement'); os.makedirs(here)
        for name in ('dev_loop.sh', 'pass_scope.sh', 'budget.sh', 'loop_home.py'): shutil.copy(os.path.join(HERE, name), here)
        self.stand_in(here, 'frozen_pages.sh', 'exit 0')
        return here

    def read(self, here, home, *args):
        env = {'HOME': self.d, 'PATH': self.path, **({'DEV_LOOP_HOME': home} if home else {})}
        done = subprocess.run(['sh', os.path.join(here, 'dev_loop.sh'), os.path.join(self.d, 'out'), *(args or ('--full', 'a test'))], env=env, capture_output=True, text=True, timeout=60)
        calls = []
        if os.path.exists(self.log):
            with open(self.log) as f: calls = f.read().splitlines()
            os.remove(self.log)
        return done, calls

    def test_from_a_tickets_worktree_the_owners_home_and_another_tickets_are_refused_by_name_before_anything_is_started(self):
        here = self.checkout('.tickets', 'A11-7', 'repo')
        owner, other, link = os.path.join(self.share, 'dev-loop-owner-1222'), os.path.join(self.share, 'dev-loop-a11-9'), os.path.join(self.d, 'mine')
        os.makedirs(owner); os.symlink(owner, link)
        use = f'Use a home of its own: DEV_LOOP_HOME={self.share}/dev-loop-a11-7'
        for home, named, whose in ((owner, owner, "the Owner's loop home"), (None, f'{self.share}/dev-loop', "the Owner's loop home"), (other, other, 'the loop home of A11-9'), (link, owner, "the Owner's loop home")):
            for args in ((), ('--only', '18527', '--no-build')):
                with self.subTest(home=home, args=args):
                    done, calls = self.read(here, home, *args)
                    self.assertEqual(done.returncode, 2, done.stderr)
                    self.assertIn(f'dev_loop.sh: {named} is {whose}, and this is a worktree of A11-7', done.stderr)
                    self.assertIn(use, done.stderr)
                    self.assertEqual(calls, ['python3 loop_home.py ' + here])
        self.assertEqual(os.listdir(owner), [])      # no lock of the home was made

    def test_a_run_that_names_its_own_home_goes_on_to_its_turn(self):
        here = self.checkout('.tickets', 'A11-7', 'repo')
        for name in ('dev-loop-a11-7', 'dev-loop-a11-7-b'):
            with self.subTest(name):
                done, calls = self.read(here, os.path.join(self.share, name))
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn('python3 reading_turn.py start', calls)

    def test_a_checkout_that_is_no_tickets_reads_in_any_home(self):
        here = self.checkout('clone')
        done, calls = self.read(here, os.path.join(self.share, 'dev-loop-owner-1222'))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('python3 reading_turn.py start', calls)

    def test_a_pass_that_only_scores_is_not_checked(self):
        here = self.checkout('.tickets', 'A11-7', 'repo')
        done, calls = self.read(here, None, '--score-only', self.d, 'devtools-linux')
        self.assertNotIn("the Owner's loop home", done.stderr)
        self.assertNotIn('python3 loop_home.py ' + here, calls)
        self.assertTrue(calls, done.stderr)      # it went on into its scope


if __name__ == '__main__': unittest.main()
