"""python3 -m unittest discover -s middleware/bundle -t middleware/bundle   (from the repository root)

refresh-keep.sh (A11-836) writes the three keep lists from one run's artifacts, or none. It runs here on a copy of the script, with a stand-in `gh` that answers from a directory."""
import os, pathlib, shutil, subprocess, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
PLATFORMS = ('linux-x64', 'linux-arm64', 'darwin-arm64')
GH = '''#!/bin/sh
echo "$*" >> "$FAKE/asked"
if [ "$2" = list ]; then cat "$FAKE/newest"; exit 0; fi
while [ $# -gt 0 ]; do case "$1" in --name) name="$2" ;; --dir) dir="$2" ;; esac; shift; done
[ -d "$FAKE/artifacts/$name" ] || { echo "no artifact $name" >&2; exit 1; }
mkdir -p "$dir" && cp -R "$FAKE/artifacts/$name/." "$dir"
'''


class Refresh(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = pathlib.Path(temporary.name)
        bundle = self.root / 'repo' / 'middleware' / 'bundle'
        (bundle / 'keep').mkdir(parents=True)
        self.script = shutil.copy(HERE / 'refresh-keep.sh', bundle)
        self.keep = bundle / 'keep'
        for platform in PLATFORMS: (self.keep / f'{platform}.txt').write_text('old\n')
        for platform in PLATFORMS:
            artifact = self.root / 'artifacts' / f'keep-{platform}'
            (artifact / 'traces').mkdir(parents=True)
            (artifact / f'keep-{platform}.txt').write_text(f'new {platform}\n')
        (self.root / 'bin').mkdir()
        (self.root / 'bin' / 'gh').write_text(GH)
        (self.root / 'bin' / 'gh').chmod(0o755)
        (self.root / 'newest').write_text('99\n')
        git = ['git', '-C', str(self.root / 'repo'), '-c', 'user.name=t', '-c', 'user.email=t@t']
        subprocess.run([*git, 'init', '-q'], check=True)
        subprocess.run([*git, 'commit', '-q', '--allow-empty', '-m', 'head'], check=True)
        self.head = subprocess.run([*git, 'rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()

    def refresh(self, *args):
        env = {**os.environ, 'PATH': f'{self.root / "bin"}{os.pathsep}{os.environ["PATH"]}', 'FAKE': str(self.root)}
        return subprocess.run(['sh', self.script, *args], capture_output=True, text=True, env=env, cwd=self.root)

    def lists(self):
        return [(self.keep / f'{platform}.txt').read_text() for platform in PLATFORMS]

    def asked(self):
        return (self.root / 'asked').read_text().splitlines()

    def test_the_three_lists_of_the_named_run_are_written(self):
        ran = self.refresh('42')
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(self.lists(), [f'new {platform}\n' for platform in PLATFORMS])
        self.assertEqual([line.split()[:3] for line in self.asked()], [['run', 'download', '42']] * 3)

    def test_with_no_id_it_takes_the_newest_run_of_the_current_commit(self):
        ran = self.refresh()
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertIn(f'--workflow middleware-spike.yml --commit {self.head}', self.asked()[0])
        self.assertIn('run download 99', self.asked()[1])

    def test_no_run_of_the_commit_writes_nothing(self):
        (self.root / 'newest').write_text('')
        ran = self.refresh()
        self.assertEqual(ran.returncode, 1)
        self.assertIn('no middleware-spike run', ran.stderr)
        self.assertEqual(self.lists(), ['old\n'] * 3)

    def test_a_missing_artifact_or_one_with_no_list_writes_none(self):
        (self.root / 'artifacts' / 'keep-darwin-arm64' / 'keep-darwin-arm64.txt').unlink()      # a trace that broke uploads its traces and no list
        for remove_all in (False, True):
            if remove_all: shutil.rmtree(self.root / 'artifacts' / 'keep-darwin-arm64')
            ran = self.refresh('42')
            self.assertEqual(ran.returncode, 1)
            self.assertIn('keep-darwin-arm64: no list is written', ran.stderr)
            self.assertEqual(self.lists(), ['old\n'] * 3)


if __name__ == '__main__': unittest.main()
