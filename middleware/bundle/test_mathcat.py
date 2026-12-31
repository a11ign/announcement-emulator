"""python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_mathcat.py'   (from the repository root)

MathCAT in the layout and the bundles (A11-1169). What runs the real library is build.sh, which refuses a lean bundle whose MathCAT does not speak (mathcat/check.py); these hold that it does, that
install.sh takes only the pinned library, and that lean.py keeps what MathCAT opens. With MATHCAT_BUNDLE=<an unpacked lean bundle>, the last test runs that bundle's own library.
"""
import os, pathlib, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE), str(HERE / 'mathcat')]
import check, lean

ASSETS = 'nvda-src/include/nvda-mathcat/assets'
OPENED = ('libmathcat_py.so', 'Rules/prefs.yaml', 'Rules/definitions.yaml', 'Rules/intent.yaml', 'Rules/Intent/general.yaml', 'Rules/Languages/en/ClearSpeak_Rules.yaml',
          'Rules/Languages/en/SharedRules/general.yaml', 'Rules/Braille/definitions.yaml', 'Rules/Braille/Nemeth/Nemeth_Rules.yaml', 'Rules/Braille/UEB/UEB_Rules.yaml')
NOT_OPENED = ('libmathcat_py.pyd', 'Rules/Languages/de/ClearSpeak_Rules.yaml', 'Rules/Braille/CMU/CMU_Rules.yaml')


def pin(name):
    return subprocess.run(['sh', '-c', f'. "{ROOT}/pins.env"; printf %s "${name}"'], capture_output=True, text=True, check=True).stdout


class Library:
    """A stand-in for libmathcat_py: it answers as told and records the calls."""
    def __init__(self, version='0.7.2', spoken=' 1  half ', braille='x'):
        self.version, self.spoken, self.braille, self.calls = version, spoken, braille, []

    def GetVersion(self): return self.version
    def SetRulesDir(self, path): self.calls.append(('SetRulesDir', path))
    def SetPreference(self, name, value): self.calls.append(('SetPreference', name, value))
    def SetMathML(self, mathml): self.calls.append(('SetMathML', mathml))
    def GetSpokenText(self): return self.spoken
    def GetBraille(self, _): return self.braille


class Check(unittest.TestCase):
    def test_the_crate_version_that_says_one_half_as_clearspeak_does_passes(self):
        library = Library()
        self.assertIsNone(check.check(library, '/a', '0.7.2'))
        self.assertEqual(library.calls[0], ('SetRulesDir', '/a/Rules'))
        self.assertIn(('SetPreference', 'SpeechStyle', 'ClearSpeak'), library.calls)
        self.assertIn(('SetPreference', 'BrailleCode', 'UEB'), library.calls)

    def test_another_version_is_wrong(self):
        self.assertIn('0.7.4', check.check(Library(version='0.7.4'), '/a', '0.7.2'))

    def test_the_words_of_another_style_are_wrong(self):
        self.assertIn('1 over 2', check.check(Library(spoken='1 over 2'), '/a', '0.7.2'))

    def test_no_braille_is_wrong(self):
        self.assertIn('braille', check.check(Library(braille=''), '/a', '0.7.2'))


class Lean(unittest.TestCase):
    def test_what_mathcat_opens_from_rust_is_kept_with_no_trace_of_it(self):
        with tempfile.TemporaryDirectory() as d:
            pathlib.Path(d, 'python', 'lib', 'python3.13').mkdir(parents=True)
            for name in OPENED + NOT_OPENED:
                path = pathlib.Path(d, ASSETS, name); path.parent.mkdir(parents=True, exist_ok=True); path.write_text('')
            kept = lean.decide(d, set())
        self.assertEqual(kept, {f'{ASSETS}/{name}' for name in OPENED})


class Build(unittest.TestCase):
    TEXT = (HERE / 'build.sh').read_text()

    def test_the_lean_bundle_is_checked_to_speak_after_it_is_pruned_and_before_it_is_archived(self):
        order = [self.TEXT.index(x) for x in ('sh "$HERE/mathcat/install.sh"', 'python3 "$HERE/lean.py"', '-I -B "$HERE/mathcat/check.py"', 'python3 "$HERE/mktar.py"')]
        self.assertEqual(order, sorted(order))

    def test_the_full_layout_has_mathcat_where_its_own_appdir_looks_too(self):
        self.assertIn('cp -R "$B/nvda-src/include" "$FULL_DIR/include"', self.TEXT)

    def test_setup_puts_it_beside_its_appdir(self):
        self.assertIn('middleware/bundle/mathcat/install.sh" linux-x64 "$D/include/nvda-mathcat/assets"', (ROOT / 'setup.sh').read_text())


class Install(unittest.TestCase):
    def install(self, platform, **stand_ins):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); (d / 'bin').mkdir()
            for tool, text in stand_ins.items():
                (d / 'bin' / tool).write_text('#!/bin/sh\n' + text); (d / 'bin' / tool).chmod(0o755)
            ran = subprocess.run(['sh', str(HERE / 'mathcat' / 'install.sh'), platform, str(d / 'assets'), sys.executable], capture_output=True, text=True,
                                 env={**os.environ, 'PATH': f'{d / "bin"}:{os.environ["PATH"]}'})
            return ran, (d / 'assets').exists()

    def test_a_library_that_is_not_the_pinned_one_is_refused_and_nothing_is_put_in_place(self):
        ran, made = self.install('linux-x64', curl='while [ "$1" != -o ]; do shift; done; echo other > "$2"\n')
        self.assertEqual(ran.returncode, 1, ran.stderr)
        self.assertIn('is not the pinned build', ran.stderr)
        self.assertFalse(made)

    def test_a_platform_with_no_bundle_is_refused(self):
        ran, made = self.install('win32-x64')
        self.assertEqual(ran.returncode, 2, ran.stderr)
        self.assertFalse(made)

    def test_the_platforms_with_no_upstream_build_build_the_pinned_commit_against_the_committed_lock(self):
        # git and cargo stand in: what the script asks of them is what is under test
        git = 'case "$*" in *"rev-parse"*) exit 1 ;; *"checkout "*) mkdir -p "$2/assets/Rules" ;; esac\n'
        cargo = 'echo "$* | $RUSTFLAGS | $PYO3_PYTHON" >&2; grep -c \'^name = "mathcat"$\' Cargo.lock >&2; mkdir -p "$CARGO_TARGET_DIR/release"; : > "$CARGO_TARGET_DIR/release/liblibmathcat_py.so"; : > "$CARGO_TARGET_DIR/release/liblibmathcat_py.dylib"\n'
        for platform, build_id in (('linux-arm64', True), ('darwin-arm64', False)):
            ran, made = self.install(platform, git=git, cargo=cargo)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            self.assertIn('build --release --locked |', ran.stderr)
            self.assertIn(f'| {sys.executable}\n1\n', ran.stderr)
            self.assertIn('=/build --remap-path-prefix=', ran.stderr)
            self.assertEqual('--build-id=none' in ran.stderr, build_id, platform)
            for flag in ('link-arg=-undefined -C link-arg=dynamic_lookup', '-install_name,@rpath/libmathcat_py.so'): self.assertEqual(flag in ran.stderr, not build_id, platform)
            self.assertTrue(made)

    def test_the_lock_holds_the_crate_version_pins_env_names(self):
        lock = (HERE / 'mathcat' / 'Cargo.lock').read_text()
        self.assertIn(f'name = "mathcat"\nversion = "{pin("MATHCAT")}"\n', lock)


@unittest.skipUnless(os.environ.get('MATHCAT_BUNDLE'), 'set MATHCAT_BUNDLE to an unpacked lean bundle')
class TheBundle(unittest.TestCase):
    def test_the_bundles_library_speaks_one_half(self):
        bundle = pathlib.Path(os.environ['MATHCAT_BUNDLE'])
        ran = subprocess.run([str(bundle / 'python' / 'bin' / 'python3'), '-I', '-B', str(HERE / 'mathcat' / 'check.py'), str(bundle / ASSETS), pin('MATHCAT')], capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stderr)


if __name__ == '__main__': unittest.main()
