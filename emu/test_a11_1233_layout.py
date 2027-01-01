"""The default downloads folder is named by the pinned NVDA's revision (A11-1233): a folder built for an older release passed every "is it there" check and then failed to boot.
Each test runs the real files from a copy of the tree, with a pin and a home of its own."""
import os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

CODE = pathlib.Path(__file__).resolve().parent.parent
REVISION = '0123456789abcdef0123456789abcdef01234567'


class TheDefaultFollowsThePin(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.tree, self.home = pathlib.Path(held.name) / 'tree', pathlib.Path(held.name) / 'home'
        (self.tree / 'emu').mkdir(parents=True)
        self.home.mkdir()
        for name in ('setup.sh', 'emu/paths.py', 'emu/one.sh'): shutil.copy(CODE / name, self.tree / name)
        pins = (CODE / 'pins.env').read_text(encoding='utf-8')
        (self.tree / 'pins.env').write_text(re.sub(r'^NVDA_REV=\w+', f'NVDA_REV={REVISION}', pins, flags=re.M), encoding='utf-8')
        (self.tree / 'emu/pinned_checkout.sh').write_text('exit 7\n')      # setup.sh ends at its first download, its folder made
        self.named = self.home / 'spikes/announcement-emulator-nvda-01234567'

    def run_in_the_copy(self, *command, **set_):
        environ = {name: value for name, value in os.environ.items() if name != 'EMU_DOWNLOADS'}
        return subprocess.run(command, env={**environ, 'HOME': str(self.home), **set_}, capture_output=True, text=True)

    def downloads(self, **set_):
        return self.run_in_the_copy(sys.executable, str(self.tree / 'emu/paths.py'), **set_).stdout.strip()

    def test_the_folder_is_named_by_the_pinned_revision(self):
        self.assertEqual(self.downloads(), str(self.named))

    def test_emu_downloads_still_wins(self):
        self.assertEqual(self.downloads(EMU_DOWNLOADS='/elsewhere'), '/elsewhere')

    def test_a_tree_with_no_pins_file_still_answers(self):
        """The runtime bundle ships paths.py and no pins.env."""
        (self.tree / 'pins.env').unlink()
        self.assertEqual(self.downloads(), str(self.home / 'spikes/announcement-emulator'))

    def test_setup_builds_into_the_folder_paths_names(self):
        self.assertEqual(self.run_in_the_copy('sh', str(self.tree / 'setup.sh')).returncode, 7)
        self.assertTrue(self.named.is_dir())

    def test_setup_builds_into_emu_downloads_where_set(self):
        elsewhere = self.home / 'elsewhere'
        self.run_in_the_copy('sh', str(self.tree / 'setup.sh'), EMU_DOWNLOADS=str(elsewhere))
        self.assertEqual((elsewhere.is_dir(), self.named.exists()), (True, False))

    def test_one_sh_runs_the_python_of_that_folder(self):
        python = self.named / 'q2/venv/bin/python'
        python.parent.mkdir(parents=True)
        python.write_text('#!/bin/sh\necho \'@@[["ran by the pinned folder", 1, 2, false]]\'\n')
        python.chmod(0o755)
        self.assertIn('ran by the pinned folder', self.run_in_the_copy('sh', str(self.tree / 'emu/one.sh'), 'a_test').stdout)


if __name__ == '__main__': unittest.main()
