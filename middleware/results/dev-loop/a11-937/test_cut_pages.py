"""python3 -B -m unittest test_cut_pages   (from this folder)"""
import functools, http.client, json, os, tempfile, threading, unittest
from unittest import mock

import cut_pages


class InlineScripts(unittest.TestCase):
    def test_an_end_tag_with_space_or_text_before_its_bracket_ends_the_script(self):
        for end in ('</script>', '</script >', '</SCRIPT\n>', '</script foo>'):
            with self.subTest(end=end):
                self.assertEqual(cut_pages.INLINE_SCRIPT.sub('', f'<script>a(){end}<p>kept</p><script>b()</script>'), '<p>kept</p>')


class AddedScripts(unittest.TestCase):
    def served(self, **entry):
        handler = cut_pages.Handler.__new__(cut_pages.Handler)
        with mock.patch.object(handler, 'entry', return_value=entry), mock.patch.object(cut_pages.frozen.SnapshotHandler, 'with_scripts', lambda _, body: body):
            return handler.with_scripts(b'<html><head></head><body></body></html>').decode()

    def test_each_entry_adds_its_own_script_with_its_selectors(self):
        self.assertIn('"zz-"', self.served(label=True))
        self.assertIn('S=["footer", "body"];', self.served(mark=['footer', 'body']))
        self.assertIn('S="body > div";', self.served(poke='body > div'))

    def test_an_entry_that_asks_for_none_serves_the_page_as_it_is(self):
        self.assertEqual(self.served(), '<html><head></head><body></body></html>')


class Reports(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.reports = os.path.join(folder.name, 'reports')
        os.mkdir(self.reports)
        patched = mock.patch.object(cut_pages, 'HOME_DIR', folder.name)
        patched.start()
        self.addCleanup(patched.stop)
        handler = functools.partial(cut_pages.Handler, config=None, snapshot=folder.name, index={}, repairs={})
        server = cut_pages.frozen.SnapshotServer(('127.0.0.1', 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.connection = http.client.HTTPConnection('127.0.0.1', server.server_address[1], timeout=10)
        self.addCleanup(self.connection.close)

    def post(self, kind):
        self.connection.request('POST', f'{cut_pages.REPORT_PATH}?kind={kind}', body=json.dumps({'n': 1}))
        response = self.connection.getresponse()
        response.read()
        return response.status

    def test_a_report_of_a_kind_the_scripts_send_is_written(self):
        for kind in cut_pages.REPORT_KINDS: self.assertEqual(self.post(kind), 204)
        self.assertEqual(len(os.listdir(self.reports)), len(cut_pages.REPORT_KINDS))

    def test_any_other_kind_is_refused_and_writes_nothing_and_the_connection_goes_on(self):
        self.assertEqual(self.post('other'), 404)
        self.assertEqual(os.listdir(self.reports), [])
        self.assertEqual(self.post('end'), 204)


if __name__ == '__main__': unittest.main()
