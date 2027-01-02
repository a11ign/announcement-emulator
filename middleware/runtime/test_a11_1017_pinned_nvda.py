"""A downloads folder whose NVDA is not the pinned one (A11-1017): the tests that boot NVDA skip and say why, and setup.sh's checkout script brings such a folder to the pin.
Temporary folders and local git repositories only: no network, and nothing built."""
import contextlib, io, os, pathlib, shutil, stat, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / 'emu'))
import test_pinned_nvda as pinned

FLAGS = (('middleware/runtime', 'test_replay', 'HAVE'), ('middleware/runtime', 'test_main', 'HAVE'), ('middleware/runtime', 'test_relations', 'HAVE'),
         ('emu/langnames', 'test_langnames', 'HAVE_NVDA'), ('emu/gatefixes', 'test_gatefixes', 'HAVE_EMULATOR'),
         ('middleware/agreement', 'test_why', 'HAVE'))
PINNED = pinned.pinned_version()
OLD = (2026, 1, 1)


def downloads_with(folder, version):
    """A downloads folder with everything the flags look for, and an nvda-src of `version` (None: a buildVersion.py that states none)."""
    root = pathlib.Path(folder)
    for present in ('q2/venv/bin/python', 'chrome155/chrome-linux64/chrome'):
        (root / present).parent.mkdir(parents=True)
        (root / present).touch()
    source = root / 'nvda-src' / 'source'; source.mkdir(parents=True)
    stated = '' if version is None else 'version_year = {}\nversion_major = {}\nversion_minor = {}\n'.format(*version)
    (source / 'buildVersion.py').write_text(f'name = "NVDA"\n{stated}', encoding='utf-8')
    return root


def python(downloads, *args, cwd=ROOT):
    return subprocess.run([sys.executable, '-B', *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, 'EMU_DOWNLOADS': str(downloads)}, timeout=120)


def flag_of(directory, module, name, downloads):
    done = python(downloads, '-c', f'import sys; sys.path.insert(0, {str(ROOT / directory)!r}); import {module}; print({module}.{name})')
    if done.returncode: raise RuntimeError(done.stderr[-2000:])
    return done.stdout.strip(), done.stderr


class Flags(unittest.TestCase):
    def test_on_an_older_nvda_every_flag_is_false_and_says_the_folder_and_both_versions(self):
        with tempfile.TemporaryDirectory() as d:
            downloads = downloads_with(d, OLD)
            for directory, module, name in FLAGS:
                with self.subTest(module=module):
                    value, said = flag_of(directory, module, name, downloads)
                    self.assertEqual(value, 'False')
                    self.assertEqual(said.count(f'{downloads} holds NVDA 2026.1.1, not the pinned {pinned.dotted(PINNED)}'), 1, said)

    def test_on_the_pinned_nvda_every_flag_is_true_and_nothing_is_said(self):
        with tempfile.TemporaryDirectory() as d:
            downloads = downloads_with(d, PINNED)
            for directory, module, name in FLAGS:
                with self.subTest(module=module): self.assertEqual(flag_of(directory, module, name, downloads), ('True', ''))

    def test_the_a11_812_tests_the_ticket_names_skip_on_an_older_nvda(self):
        with tempfile.TemporaryDirectory() as d:
            done = python(downloads_with(d, OLD), '-m', 'unittest', 'discover', '-s', 'middleware/runtime', '-t', 'middleware/runtime', '-p', 'test_a11_812_buffers_released.py')
            self.assertEqual(done.returncode, 0, done.stderr[-2000:])
            self.assertRegex(done.stderr, r'OK \(skipped=\d+\)')


class Said(unittest.TestCase):
    def test_a_process_that_asks_again_is_told_why_only_once(self):
        with tempfile.TemporaryDirectory() as d:
            downloads = downloads_with(d, OLD)
            with contextlib.redirect_stderr(io.StringIO()) as said:
                self.assertEqual([pinned.have_pinned_nvda(downloads) for _ in range(3)], [False] * 3)
            self.assertEqual(said.getvalue().count('holds NVDA'), 1)


class Remedy(unittest.TestCase):
    def test_setup_sh_is_named_for_a_checkout_and_not_for_a_layout_that_is_none(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertNotIn('setup.sh', pinned.remedy(d))
            pathlib.Path(d, 'nvda-src', '.git').mkdir(parents=True)
            self.assertIn(f'EMU_DOWNLOADS={d} ./setup.sh', pinned.remedy(d))


class Version(unittest.TestCase):
    def test_a_folder_with_no_nvda_is_not_pinned_and_nothing_is_said_of_it(self):
        with tempfile.TemporaryDirectory() as d:
            done = python(d, '-c', 'import sys; sys.path.insert(0, "emu"); import test_pinned_nvda as p; print(p.have_pinned_nvda())')
            self.assertEqual((done.stdout.strip(), done.stderr), ('False', ''))

    def test_a_version_that_cannot_be_read_is_not_pinned_and_raises_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            downloads = downloads_with(d, None)
            with contextlib.redirect_stderr(io.StringIO()) as said: self.assertFalse(pinned.have_pinned_nvda(downloads))
            self.assertIn('holds NVDA of a version that cannot be read', said.getvalue())
            (downloads / 'nvda-src' / 'source' / 'buildVersion.py').write_bytes(b'\xff')
            self.assertIsNone(pinned.source_version(downloads / 'nvda-src' / 'source'))
            (downloads / 'nvda-src' / 'source' / 'buildVersion.py').unlink()
            self.assertIsNone(pinned.source_version(downloads / 'nvda-src' / 'source'))

    def test_a_tag_with_no_minor_is_the_release_whose_minor_is_0(self):
        with tempfile.TemporaryDirectory() as d:
            pins = pathlib.Path(d, 'pins.env')
            pins.write_text('NVDA_TAG=release-2026.3\n', encoding='utf-8')
            self.assertEqual(pinned.pinned_version(pins), (2026, 3, 0))


def git(directory, *args):
    who = {f'GIT_{role}_{what}': 't@example.invalid' for role in ('AUTHOR', 'COMMITTER') for what in ('NAME', 'EMAIL')}
    return subprocess.run(['git', '-C', str(directory), '-c', 'commit.gpgsign=false', *args], capture_output=True, text=True, check=True, env={**os.environ, **who}).stdout.strip()


def commit(repository, text):
    (repository / 'file').write_text(text, encoding='utf-8')
    git(repository, 'add', 'file'); git(repository, 'commit', '-qm', text)
    return git(repository, 'rev-parse', 'HEAD')


class PinnedCheckout(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory(); self.addCleanup(held.cleanup)
        self.upstream, self.folder = pathlib.Path(held.name, 'upstream'), pathlib.Path(held.name, 'checkout')
        self.upstream.mkdir(); git(self.upstream, 'init', '-q')
        self.old = commit(self.upstream, 'old')

    def checkout(self, revision, **env):
        return subprocess.run(['sh', str(ROOT / 'emu' / 'pinned_checkout.sh'), str(self.folder), self.upstream.as_uri(), revision], capture_output=True, text=True,
                              env={**os.environ, 'FETCH_PAUSE_SECONDS': '0', **env})

    def failing_fetches(self, times):
        """A PATH on which the first `times` fetches fail with git's status 128 and words of their own, and `sleep` only notes what it was given; the files that note the fetches and the pauses."""
        stubs, fetches, pauses = (self.folder.parent / name for name in ('stubs', 'fetches', 'pauses'))
        stubs.mkdir()
        (stubs / 'git').write_text(f'#!/bin/sh\ncase " $* " in *" fetch "*) echo x >> "{fetches}"\n  [ "$(grep -c x "{fetches}")" -gt {times} ] || {{ echo "fatal: the connection was lost" >&2; exit 128; }} ;;\nesac\nexec "{shutil.which("git")}" "$@"\n')
        (stubs / 'sleep').write_text(f'#!/bin/sh\necho "$1" >> "{pauses}"\n')
        for stub in stubs.iterdir(): stub.chmod(0o755)
        return f"{stubs}{os.pathsep}{os.environ['PATH']}", fetches, pauses

    def test_a_fetch_that_fails_is_made_again_after_a_growing_pause(self):
        path, fetches, pauses = self.failing_fetches(2)
        done = self.checkout(self.old, PATH=path, FETCH_PAUSE_SECONDS='')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), self.old)
        self.assertEqual((fetches.read_text().split(), pauses.read_text().split()), (['x'] * 3, ['2', '4']))
        for number in (1, 2): self.assertIn(f'try {number} of 5', done.stderr)
        self.assertNotIn('try 3 of 5', done.stderr)

    def test_a_fetch_that_always_fails_is_tried_five_times_and_ends_with_gits_status_and_words(self):
        path, fetches, pauses = self.failing_fetches(99)
        done = self.checkout(self.old, PATH=path, FETCH_PAUSE_SECONDS='')
        self.assertEqual(done.returncode, 128, done.stderr)
        self.assertEqual((fetches.read_text().split(), pauses.read_text().split()), (['x'] * 5, ['2', '4', '8', '16']))
        self.assertIn('fatal: the connection was lost', done.stderr)
        self.assertIn('try 5 of 5', done.stderr.strip().splitlines()[-1])      # it ends there: no checkout of what was never fetched

    def test_a_folder_that_is_not_there_is_cloned_at_the_revision(self):
        commit(self.upstream, 'newer')
        self.assertEqual(self.checkout(self.old).returncode, 0)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), self.old)

    def test_a_checkout_at_an_older_commit_is_brought_to_the_revision_and_then_left_alone(self):
        self.checkout(self.old)
        new = commit(self.upstream, 'new')      # after the clone: it has to be fetched
        self.assertEqual(self.checkout(new).returncode, 0)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), new)
        (self.folder / 'file').write_text('mine', encoding='utf-8')
        again = self.checkout(new)
        self.assertEqual((again.returncode, again.stdout, again.stderr), (0, '', ''))
        self.assertEqual((self.folder / 'file').read_text(encoding='utf-8'), 'mine')

    def clone(self, *options):
        """A clone with history, as setup.sh made one before this script; the upstream then gets three commits it lacks."""
        commit(self.upstream, 'second')
        git(self.upstream, 'config', 'uploadpack.allowFilter', 'true')
        subprocess.run(['git', 'clone', '-q', *options, self.upstream.as_uri(), str(self.folder)], check=True, capture_output=True)
        return [commit(self.upstream, text) for text in ('third', 'fourth', 'fifth')][-1]

    def history(self, revision): return int(git(self.folder, 'rev-list', '--count', revision))

    def test_only_the_pinned_commit_is_fetched_and_the_history_there_is_stays(self):
        for options in ((), ('--filter=blob:none',)):      # setup.sh's own clones were partial
            with self.subTest(options=options):
                self.setUp()
                new = self.clone(*options)
                self.assertEqual(self.checkout(new).returncode, 0)
                self.assertEqual((git(self.folder, 'rev-parse', 'HEAD'), self.history(new), self.history('origin/HEAD')), (new, 1, 2))

    def test_a_revision_that_is_already_there_is_not_fetched_again_which_would_cut_its_history(self):
        second = commit(self.upstream, 'second')
        commit(self.upstream, 'third')
        subprocess.run(['git', 'clone', '-q', self.upstream.as_uri(), str(self.folder)], check=True, capture_output=True)
        self.assertEqual(self.checkout(second).returncode, 0)
        self.assertEqual((git(self.folder, 'rev-parse', 'HEAD'), self.history(second)), (second, 2))

    def test_a_new_folder_gets_the_revision_without_its_history(self):
        commit(self.upstream, 'second')
        new = commit(self.upstream, 'third')
        done = self.checkout(new)
        self.assertEqual(done.returncode, 0)
        self.assertNotIn('No such file', done.stderr)
        self.assertEqual(self.history(new), 1)

    def test_a_folder_of_files_that_is_no_checkout_is_left_as_it_is(self):
        self.folder.mkdir(); (self.folder / 'file').write_text('mine', encoding='utf-8')
        self.assertNotEqual(self.checkout(self.old).returncode, 0)
        self.assertEqual([p.name for p in self.folder.iterdir()], ['file'])

    def test_an_empty_folder_and_a_run_cut_off_before_its_checkout_are_completed(self):
        self.folder.mkdir()
        self.assertNotEqual(self.checkout('0' * 40).returncode, 0)      # the fetch fails: .git is left with nothing checked out
        self.assertEqual(self.checkout(self.old).returncode, 0)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), self.old)

    def test_a_local_change_in_the_way_stops_it_and_is_kept(self):
        self.checkout(self.old)
        new = commit(self.upstream, 'new')
        (self.folder / 'file').write_text('mine', encoding='utf-8')
        self.assertNotEqual(self.checkout(new).returncode, 0)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), self.old)
        self.assertEqual((self.folder / 'file').read_text(encoding='utf-8'), 'mine')

    def test_a_commit_made_on_the_detached_head_is_kept_under_a_ref(self):
        new = commit(self.upstream, 'new')
        self.checkout(self.old)
        mine = commit(self.folder, 'mine')      # no branch or tag holds this commit
        self.assertEqual(self.checkout(new).returncode, 0)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), new)
        self.assertEqual(git(self.folder, 'for-each-ref', '--contains', mine, '--format=%(refname)'), f'refs/before-pin/{mine}')


class Setup(unittest.TestCase):
    def test_setup_brings_an_existing_nvda_and_cldr_to_their_pins(self):
        """setup.sh over a folder that has both checkouts, with a stand-in git that says they are at another commit, and fails the first clone (step 3's) so that nothing later runs."""
        with tempfile.TemporaryDirectory() as d:
            downloads, log = pathlib.Path(d, 'downloads'), pathlib.Path(d, 'git.log')
            for made in ('nvda-src/.git', 'cldr-src/.git', 'nvda-src/source/locale/en'): (downloads / made).mkdir(parents=True)
            (downloads / 'nvda-src' / 'source' / 'locale' / 'en' / 'symbols.dic').touch()
            stand_in = pathlib.Path(d, 'bin', 'git'); stand_in.parent.mkdir()
            stand_in.write_text('#!/bin/sh\necho "$*" >> "$GIT_LOG"\ncase "$*" in *rev-parse*) echo another ;; *clone*) exit 1 ;; esac\n', encoding='utf-8')
            stand_in.chmod(stand_in.stat().st_mode | stat.S_IXUSR)
            done = subprocess.run(['sh', str(ROOT / 'setup.sh')], capture_output=True, text=True, timeout=60,
                                  env={**os.environ, 'PATH': f'{stand_in.parent}{os.pathsep}{os.environ["PATH"]}', 'EMU_DOWNLOADS': str(downloads), 'GIT_LOG': str(log)})
            asked = log.read_text(encoding='utf-8').splitlines()
            pins = dict(line.split()[0].split('=', 1) for line in (ROOT / 'pins.env').read_text(encoding='utf-8').splitlines() if line.startswith(('NVDA_REV=', 'CLDR_REV=')))
            self.assertIn(f'-C nvda-src checkout {pins["NVDA_REV"]}', asked, done.stderr)
            self.assertIn(f'-C cldr-src checkout {pins["CLDR_REV"]}', asked, done.stderr)


if __name__ == '__main__': unittest.main()
