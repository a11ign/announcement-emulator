"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1087: the ports a test holds for the page server it starts. Real sockets and a real page server on 127.0.0.1."""
import errno, os, socket, subprocess, sys, tempfile, threading, time, unittest, urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import frozen_pages as fp
import held_ports
import page_ports
import test_frozen_pages as fixtures

BIND = held_ports.BIND


def bind_as_an_ordinary_program(port):
    with socket.socket() as s: s.bind((BIND, port))


class Held(unittest.TestCase):
    """No test here lets a port go and counts on it still being free: these run beside `held_ports.py take` as any other."""
    def draws(self, *firsts):
        """`block` draws `firsts`, and then as it always does."""
        forced, draw = iter(firsts), held_ports.random.randrange
        return mock.patch.object(held_ports.random, 'randrange', side_effect=lambda *a: next(forced, None) or draw(*a))

    def test_a_held_port_refuses_an_ordinary_bind_and_a_second_block_never_returns_it(self):
        first = held_ports.block(self, 2)
        for port in (first, first + 1):
            with self.assertRaises(OSError) as refused: bind_as_an_ordinary_program(port)
            self.assertEqual(refused.exception.errno, errno.EADDRINUSE)
        with self.draws(first, first + 1): self.assertGreaterEqual(abs(held_ports.block(self, 2) - first), 2)

    def test_the_ports_are_let_go_at_the_tests_cleanup(self):
        holders, hold = [], held_ports.hold
        class Once(unittest.TestCase):
            def runTest(inner): held_ports.block(inner, 2)
        with mock.patch.object(held_ports, 'hold', lambda port: holders.append(hold(port)) or holders[-1]):
            self.assertTrue(Once().run().wasSuccessful())
        self.assertEqual([holder.fileno() for holder in holders[-2:]], [-1, -1])

    def test_a_block_with_one_port_taken_holds_none_of_the_others(self):
        before_the_taken, second, third = mock.Mock(), mock.Mock(), mock.Mock()
        taken = OSError(errno.EADDRINUSE, 'taken')
        with mock.patch.object(held_ports, 'hold', side_effect=[before_the_taken, taken, second, third]), self.draws(19000, 19500):
            self.assertEqual(held_ports.block(self, 2), 19500)
        before_the_taken.close.assert_called_once_with()
        second.close.assert_not_called()

    def test_an_address_that_cannot_be_bound_is_said_and_not_drawn_again(self):
        with mock.patch.object(held_ports, 'BIND', '192.0.2.1'), self.draws(19000):
            with self.assertRaises(OSError) as refused: held_ports.block(self, 1)
        self.assertEqual(refused.exception.errno, errno.EADDRNOTAVAIL)

    def test_a_page_server_binds_and_serves_on_a_held_block_and_the_ports_read_as_free_once_it_stops(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        root, archive = os.path.join(d.name, 'snapshots'), os.path.join(d.name, 'page.har')
        fp.write_json(archive, fixtures.har())
        fp.build(archive, os.path.join(root, 'page-000'), fixtures.PAGE)
        first = held_ports.block(self, 1)
        self.assertFalse(page_ports.is_held(BIND, first))
        [(server, page)] = fp.servers_for(root, BIND, first)
        thread = threading.Thread(target=server.serve_forever); thread.start()
        try:
            with urllib.request.urlopen(page['url'], timeout=5) as response: self.assertEqual((page['port'], response.status), (first, 200))
            self.assertTrue(page_ports.is_held(BIND, first))
        finally:
            server.shutdown(); server.server_close(); thread.join()
        self.assertFalse(page_ports.is_held(BIND, first))


class Taker(unittest.TestCase):
    def test_it_takes_ports_of_the_range_and_leaves_a_held_one_alone(self):
        first = held_ports.block(self, 1)
        code = (f'import sys; sys.path.insert(0, {HERE!r}); import held_ports as h\n'
                f'h.FIRSTS = range({first}, {first} + 2)\nh.take()')
        taker = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (taker.kill(), taker.wait(), taker.stdout.close()))
        self.assertEqual(taker.stdout.readline(), 'taking\n')
        for _ in range(500):
            if page_ports.is_held(BIND, first + 1): break
            time.sleep(0.01)
        self.assertTrue(page_ports.is_held(BIND, first + 1), 'the free port was not taken')
        self.assertFalse(page_ports.is_held(BIND, first), 'the held port was taken')


if __name__ == '__main__': unittest.main()
