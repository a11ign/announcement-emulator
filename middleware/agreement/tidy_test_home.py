"""A11-907: what the tests of the tidy share: a temporary HOME with its ~/.local/share/a11ign, a stand-in `gh`, a calm disk, and the loop home of test_tidy_passes."""
import datetime, json, os, subprocess, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_tidy_passes as passes      # imported as a module, so that its tests do not run twice
import tidy_disk
import tidy_keeps

write, tree, age, OLD = passes.write, passes.tree, passes.age, passes.OLD

FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys
with open(os.environ['FAKE_GH']) as f: told = json.load(f)
if told.get('fails'): sys.exit('API rate limit exceeded')
args = sys.argv[1:]
query = next((a for a in args if a.startswith('q=')), None)
if query is None: print(json.dumps(next(p for p in told['open'] if p['url'] == args[1])))
elif 'is:open' in query: print(json.dumps({'total_count': len(told['open']), 'items': [{'pull_request': {'url': p['url']}} for p in told['open']]}))
else: print(json.dumps({'total_count': len(told['merged']), 'items': told['merged']}))
'''


def days_ago(days): return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime('%Y-%m-%dT%H:%M:%SZ')


def merged(body, days=OLD): return {'body': body, 'pull_request': {'merged_at': days_ago(days)}}


def opened(body='', branch='main', number=1): return {'url': f'https://api.invalid/pulls/{number}', 'html_url': f'https://example.invalid/pull/{number}', 'body': body, 'head': {'ref': branch}}


def git(folder, *args): subprocess.run(['git', '-C', folder, '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', *args], check=True, capture_output=True)


class A11ignHome(passes.Home):
    def setUp(self):
        super().setUp()
        self.base = tidy_keeps.base(); os.makedirs(self.base)
        self.temporary = os.path.join(self.d, '.cache', 'atomaut', 'tmp'); os.makedirs(self.temporary)
        self.answers = os.path.join(self.d, 'gh.json')
        fake = os.path.join(self.d, 'bin', 'gh'); write(fake, FAKE_GH); os.chmod(fake, 0o755)
        patch = mock.patch.dict(os.environ, {'PATH': os.path.dirname(fake) + os.pathsep + os.environ['PATH'], 'FAKE_GH': self.answers, tidy_disk.PRESSURE_ENV: os.path.join(self.d, 'no-pressure')})
        patch.start(); self.addCleanup(patch.stop)
        self.github()

    def github(self, merged=(), opened=(), fails=False): write(self.answers, json.dumps({'merged': list(merged), 'open': list(opened), 'fails': fails}))

    def folder(self, *path, root=None, days=OLD):
        """A folder with a file in it, `days` old."""
        folder = os.path.join(root or self.base, *path)
        write(os.path.join(folder, 'sub', 'file'))
        age(folder, days)
        return folder

    def child_in(self, folder):
        process = subprocess.Popen([sys.executable, '-c', 'import sys; print(flush=True); sys.stdin.read()'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, cwd=folder)
        self.addCleanup(lambda: process.poll() is None and process.communicate(timeout=30))
        process.stdout.readline()
        return process

    def run_tidy(self, *flags):
        status, out, err = self.tidy(*flags)
        self.assertEqual(status, 0, err)
        return out
