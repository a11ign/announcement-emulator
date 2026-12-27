"""A downloads folder whose NVDA is not the pinned one (A11-1017): the tests that boot NVDA skip and say why, and setup.sh's checkout script brings such a folder to the pin.
Temporary folders and local git repositories only: no network, and nothing built."""
import os, pathlib, stat, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / 'emu'))
import test_pinned_nvda as pinned

FLAGS = (('middleware/runtime', 'test_replay', 'HAVE'), ('middleware/runtime', 'test_main', 'HAVE'), ('middleware/runtime', 'test_relations', 'HAVE'),
         ('emu/langnames', 'test_langnames', 'HAVE_NVDA'), ('emu/gatefixes', 'test_gatefixes', 'HAVE_EMULATOR'))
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


class Version(unittest.TestCase):
    def test_a_folder_with_no_nvda_is_not_pinned_and_nothing_is_said_of_it(self):
        with tempfile.TemporaryDirectory() as d:
            done = python(d, '-c', 'import sys; sys.path.insert(0, "emu"); import test_pinned_nvda as p; print(p.have_pinned_nvda())')
            self.assertEqual((done.stdout.strip(), done.stderr), ('False', ''))

    def test_a_version_that_cannot_be_read_is_not_pinned_and_raises_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            downloads = downloads_with(d, None)
            self.assertFalse(pinned.have_pinned_nvda(downloads))
            (downloads / 'nvda-src' / 'source' / 'buildVersion.py').write_bytes(b'\xff')
            self.assertIsNone(pinned.source_version(downloads / 'nvda-src' / 'source'))
            (downloads / 'nvda-src' / 'source' / 'buildVersion.py').unlink()
            self.assertIsNone(pinned.source_version(downloads / 'nvda-src' / 'source'))

    def test_a_tag_with_no_minor_is_the_release_whose_minor_is_0(self):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, 'pins.env').write_text('NVDA_TAG=release-2026.3\n', encoding='utf-8')
            code, pinned.CODE = pinned.CODE, pathlib.Path(d)
            try: self.assertEqual(pinned.pinned_version(), (2026, 3, 0))
            finally: pinned.CODE = code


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

    def checkout(self, revision):
        return subprocess.run(['sh', str(ROOT / 'emu' / 'pinned_checkout.sh'), str(self.folder), str(self.upstream), revision], capture_output=True, text=True)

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

    def test_a_local_change_in_the_way_stops_it_and_is_kept(self):
        self.checkout(self.old)
        new = commit(self.upstream, 'new')
        (self.folder / 'file').write_text('mine', encoding='utf-8')
        self.assertNotEqual(self.checkout(new).returncode, 0)
        self.assertEqual(git(self.folder, 'rev-parse', 'HEAD'), self.old)
        self.assertEqual((self.folder / 'file').read_text(encoding='utf-8'), 'mine')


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
