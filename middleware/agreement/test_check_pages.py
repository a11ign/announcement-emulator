"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1059: `frozen_pages.sh check-pages` says of each development page whether it answers. Real servers on 127.0.0.1 and ephemeral ports."""
import contextlib, http.server, io, os, subprocess, sys, tempfile, threading, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_pages
import frozen_pages as fp

BIND = '127.0.0.1'


class Answers(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        status = {'/moved': 302, '/gone': 404}.get(self.path, 200)
        self.send_response(status)
        if status == 302: self.send_header('Location', '/')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *args): pass


class Pages(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.rounds = os.path.join(self.root, 'results', 'dev-loop', 'rounds.txt')
        os.makedirs(os.path.dirname(self.rounds))
        with open(self.rounds, 'w') as f: f.write('results/saved\nresults/live secondary\nresults/exam snapshots=exam\n')
        self.servers = [self.serve() for _ in range(2)]
        self.ports = [server.server_address[1] for server in self.servers]
        self.pages('saved', (self.ports[0], '/', 'https://one.example.test/'))
        self.pages('exam', (self.ports[1], '/a?b=1', 'https://two.example.test/'))
        self.enterContext(mock.patch.dict(os.environ, {'FROZEN_BIND': BIND}))

    def serve(self):
        server = http.server.ThreadingHTTPServer((BIND, 0), Answers)
        threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(self.stop, server)
        return server

    def stop(self, server):
        server.shutdown(); server.server_close()

    def pages(self, round_name, *pages):
        fp.write_json(os.path.join(self.root, 'results', round_name, 'frozen-pages.json'), {'sample': [{'url': f'http://capture-host:{port}{path}', 'live': live} for port, path, live in pages]})

    def check(self):
        """(exit code, output, errors)"""
        said, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors): code = check_pages.main(self.rounds)
        return code, said.getvalue(), errors.getvalue()

    def test_where_every_page_answers_it_lists_each_and_exits_0(self):
        code, said, errors = self.check()
        self.assertEqual((code, errors), (0, ''))
        self.assertIn(f'{self.ports[1]}  https://two.example.test/  http://capture-host:{self.ports[1]}/a?b=1  200\n', said)
        self.assertTrue(said.endswith('2 of 2 development pages answer\n'), said)
        self.assertNotIn(BIND, said)

    def test_a_page_that_does_not_answer_fails_it_and_is_named(self):
        self.stop(self.servers[1])
        code, said, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn(f'{self.ports[1]}  https://two.example.test/  http://capture-host:{self.ports[1]}/a?b=1  no answer (ConnectionRefusedError)\n', said)
        self.assertTrue(said.endswith('1 of 2 development pages answer\n'), said)

    def test_a_redirect_and_a_404_do_not_count_as_an_answer(self):
        self.pages('saved', (self.ports[0], '/moved', 'https://moved.example.test/'), (self.ports[0], '/gone', 'https://gone.example.test/'))
        code, said, _ = self.check()
        self.assertEqual(code, 1)
        self.assertRegex(said, r'moved\.example\.test/  \S+/moved  302\n')
        self.assertRegex(said, r'gone\.example\.test/  \S+/gone  404\n')
        self.assertTrue(said.endswith('1 of 3 development pages answer\n'), said)

    def test_the_address_is_the_one_the_services_serve_json_has_where_none_is_given(self):
        fp.write_json(os.path.join(self.root, 'serve.json'), {'bind': BIND})
        with mock.patch.dict(os.environ, {'FROZEN_BIND': '', 'FROZEN_HOME': self.root}): self.assertEqual(self.check()[0], 0)

    def test_it_cannot_tell_without_an_address(self):
        with mock.patch.dict(os.environ, {'FROZEN_BIND': '', 'FROZEN_HOME': self.root}): code, _, errors = self.check()
        self.assertEqual(code, 2)
        self.assertIn('no address to ask', errors)

    def test_it_cannot_tell_where_a_home_of_saved_pages_has_no_pages_file(self):
        os.remove(os.path.join(self.root, 'results', 'exam', 'frozen-pages.json'))
        self.assertEqual(self.check()[0], 2)

    def test_it_cannot_tell_where_no_round_has_saved_pages(self):
        with open(self.rounds, 'w') as f: f.write('results/live secondary\n')
        code, _, errors = self.check()
        self.assertEqual(code, 2)
        self.assertIn('no saved page', errors)

    def test_the_shell_command_asks_for_the_pages_of_the_committed_rounds(self):
        """127.0.0.2 has no page server: every page is named, and none of this host's is asked."""
        done = subprocess.run(['sh', os.path.join(HERE, 'frozen_pages.sh'), 'check-pages'], capture_output=True, text=True, timeout=120,
                              env={**os.environ, 'FROZEN_HOME': self.root, 'FROZEN_BIND': '127.0.0.2'})
        self.assertEqual(done.returncode, 1, done.stderr)
        answered, of = (int(word) for word in done.stdout.splitlines()[-1].split()[:3:2])
        self.assertEqual((answered, len(done.stdout.splitlines()) - 1), (0, of))
        self.assertGreaterEqual(of, 127)


if __name__ == '__main__': unittest.main()
