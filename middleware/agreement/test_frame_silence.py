"""A11-957: a page that is heard but for one frame the walk Tabbed into is listed, from a small recorded pass."""
import base64, gzip, hashlib, io, json, os, shutil, subprocess, tempfile, unittest

import frame_silence

PORT = 18116
PAGE = f'http://capture-host:{PORT}/'
OLD, NEW = 'a' * 64, 'b' * 64
IN_FRAME = ['A#:one', 'IFRAME#games:', 'IFRAME#games:']


def write_pass(root, name, stops=IN_FRAME, frame_url='about:srcdoc', script=OLD, index=True, capture=None, page=PAGE, packed=True, key='runtime/cdp.py', **others):
    capture = capture or name
    batch = os.path.join(root, name, '160.0', 'batches', 'pages-000'); os.makedirs(batch)
    walk = {'name': 'test-walk.json' if stops is not None else 'error-context', 'body': base64.b64encode(json.dumps({'stops': stops}).encode()).decode()}
    report = {'suites': [{'specs': [{'title': f'keyboard walk of {page}', 'tests': [{'results': [{'attachments': [walk]}]}]}]}]}
    with open(os.path.join(batch, 'report.json'), 'w') as f: json.dump(report, f)
    told = [(kind, url) for url in (page, frame_url) if url for kind in ('keydown', 'focusin')]
    opened, ending = (gzip.open, '.gz') if packed else (open, '')
    top = lambda url: {'doc': 'd1'} if url.startswith(page) else {}      # the script names the document in what the top window tells, and not in what a frame tells
    with opened(os.path.join(batch, f'recording-{name}.jsonl{ending}'), 'wt') as f:
        for row in [{'k': 'meta', 'capture': capture}] + [{'k': 'page', 'body': {'url': url, 'e': kind, 'pageUrl': page, **top(url)}} for kind, url in told]:
            f.write(json.dumps(row, separators=(',', ':')) + '\n')
    if index:
        with open(os.path.join(root, name, 'recordings.json'), 'w') as f: json.dump({'commit': 'f00dfeed+changes', 'capture': capture, 'captureFiles': {key: script, **others}}, f)


class FrameSilence(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = os.path.join(temporary.name, 'readings')

    def run_count(self):
        out = io.StringIO()
        rows = frame_silence.main(['--page', str(PORT), self.root], out=out, scripts=lambda: {OLD: False, NEW: True})
        return {r['pass'].split('/')[-1]: r for r in rows}, out.getvalue()

    def test_a_frame_the_walk_tabbed_into_and_heard_nothing_from_is_listed(self):
        write_pass(self.root, 'pass-1', frame_url=None)
        rows, out = self.run_count()
        self.assertEqual((rows['pass-1']['frame'], rows['pass-1']['frameStops'], rows['pass-1']['keydown'], rows['pass-1']['focusin']), ('silent', 2, 0, 0))
        self.assertIn('# before the renewal: 1 readings of a frame, 1 silent, 0 heard', out)

    def test_a_heard_frame_is_not(self):
        write_pass(self.root, 'pass-1')
        rows, _ = self.run_count()
        self.assertEqual((rows['pass-1']['frame'], rows['pass-1']['keydown'], rows['pass-1']['focusin']), ('heard', 1, 1))

    def test_a_page_whose_walk_has_no_stop_in_a_frame_is_not(self):
        write_pass(self.root, 'pass-1', stops=['A#:one'], frame_url=None)
        rows, out = self.run_count()
        self.assertEqual(rows['pass-1']['frame'], '-')
        self.assertNotIn('# before the renewal', out)

    def test_a_jump_within_the_page_is_not_a_frame(self):
        write_pass(self.root, 'pass-1', frame_url=PAGE + '#main')
        self.assertEqual(self.run_count()[0]['pass-1']['frame'], 'silent')

    def test_an_address_the_page_changed_itself_is_not_a_frame(self):
        write_pass(self.root, 'pass-1', frame_url=PAGE + '?tab=2')      # after `pushState`, before `pageUrl` has followed
        self.assertEqual(self.run_count()[0]['pass-1']['frame'], 'silent')

    def test_a_recording_that_is_not_packed_is_not_read_as_silent(self):
        write_pass(self.root, 'pass-1', packed=False)
        self.assertEqual(self.run_count()[0], {})

    def test_a_reading_whose_walk_was_not_kept_is_heard_where_its_frame_told(self):
        write_pass(self.root, 'pass-1', stops=None)
        write_pass(self.root, 'pass-2', stops=None, frame_url=None)
        rows, out = self.run_count()
        self.assertEqual((rows['pass-1']['frame'], rows['pass-2']['frame']), ('heard', 'unknown'))
        self.assertIn('1 readings of a frame, 0 silent, 1 heard; 1 with no walk and nothing heard', out)

    def test_a_pass_copied_to_another_home_is_counted_once(self):
        write_pass(self.root, 'pass-1', frame_url=None)
        shutil.copytree(os.path.join(self.root, 'pass-1'), os.path.join(self.root, 'copy-of-pass-1'))
        self.assertIn('1 readings of a frame, 1 silent', self.run_count()[1])

    def test_the_script_is_named_by_its_hash_and_not_by_the_commit(self):
        write_pass(self.root, 'pass-1', script=NEW)
        rows, out = self.run_count()
        self.assertEqual((rows['pass-1']['script'], rows['pass-1']['renews']), (NEW[:12], 'yes'))
        self.assertNotIn('f00dfeed', out)
        write_pass(self.root, 'pass-2', frame_url=None, capture='split', key='runtime/page_script.py', script=NEW, **{'runtime/cdp.py': OLD})      # since A11-1001 `cdp.py` is still there, and holds no script
        self.assertEqual(self.run_count()[0]['pass-2']['renews'], 'yes')
        repository = os.path.dirname(self.root)
        def git(*args): subprocess.run(['git', '-C', repository, '-c', 'user.name=t', '-c', 'user.email=t@t', *args], check=True, capture_output=True)
        git('init', '-q')
        for name, text in (('agreement/frame_silence.py', ''), ('runtime/cdp.py', 'no renewal'), ('runtime/page_script.py', '__aeRenew')):
            path = os.path.join(repository, 'middleware', name); os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w') as f: f.write(text)
        git('add', '-A'); git('commit', '-qm', 'scripts')
        found = frame_silence.committed_scripts(os.path.join(repository, 'middleware', 'agreement'))
        self.assertEqual(found, {hashlib.sha256(b'__aeRenew').hexdigest(): True, hashlib.sha256(b'no renewal').hexdigest(): False})

    def test_a_pass_with_no_index_takes_the_script_of_one_with_the_same_capture(self):
        write_pass(self.root, 'pass-1', script=NEW, capture='same')
        write_pass(self.root, 'unfinished-2', index=False, capture='same')
        write_pass(self.root, 'unfinished-3', index=False, capture='other')
        rows, _ = self.run_count()
        self.assertEqual((rows['unfinished-2']['renews'], rows['unfinished-3']['renews'], rows['unfinished-3']['script']), ('yes', '-', '-'))


if __name__ == '__main__': unittest.main()
