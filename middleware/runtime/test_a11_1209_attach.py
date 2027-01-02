"""A11-1209: `foresay attach` in a real browser with the runtime, run as a person runs it. It watches one page of a browser the test started, through a relay that keeps every DevTools command, beside an unrelated tab:
Ctrl+C, several pages with and without `--page`, a closed page, a browser that goes, a connection cut for more than a second and reached again, and a command that is killed. After each, the browser that is left and
its tabs are as they were.

In a real browser with NVDA's source in `$EMU_DOWNLOADS` (a bundle's full layout); `AE_CHROME` names another Chromium to run. Skips where node, such a layout or a Chromium is missing."""
import json, os, pathlib, signal, subprocess, tempfile, threading, time, unittest

from test_a11_1206_session import BUNDLED, MIDDLEWARE, NODE, bundle_over
from test_a11_1209_connect import below
from test_a11_1209_scoped import CHROMIUM, STATE, Browser, Relay, Site, listeners, other_site, same_site
from test_replay import DOWNLOADS, HAVE


class Command:
    """`foresay attach` as a process of its own, with what it writes."""
    def __init__(self, bundle, *arguments):
        self.process = subprocess.Popen([NODE, 'src/cli.ts', 'attach', *arguments], cwd=MIDDLEWARE, env={**os.environ, 'ANNOUNCEMENT_EMULATOR_BUNDLE': str(bundle)},
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
        self.out, self.err = [], []
        self.threads = [threading.Thread(target=lambda: self.out.extend(self.process.stdout), daemon=True), threading.Thread(target=lambda: self.err.extend(self.process.stderr), daemon=True)]
        for thread in self.threads: thread.start()

    def printed(self): return ''.join(self.out)

    def said(self): return ''.join(self.err)

    def wait(self, ready, what, seconds=60):
        deadline = time.time() + seconds
        while not ready():
            if time.time() > deadline or self.process.poll() is not None: raise AssertionError(f'timed out waiting for {what}:\n{self.printed()}\n{self.said()}')
            time.sleep(0.05)

    def end(self, seconds=30):
        """The exit code, once it has ended and all it wrote is read."""
        code = self.process.wait(seconds)
        for thread in self.threads: thread.join(10)
        return code

    def interrupt(self):
        """Ctrl+C: the terminal signals the whole group."""
        os.killpg(self.process.pid, signal.SIGINT)
        return self.end()

    def close(self):
        if self.process.poll() is None: self.process.kill(); self.process.wait()
        for stream in (self.process.stdout, self.process.stderr): stream.close()


@unittest.skipUnless(NODE and HAVE and BUNDLED and CHROMIUM, "needs node, a bundle's full layout with NVDA's source in EMU_DOWNLOADS and a Chromium")
class ForesayAttach(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix='a11-1209-bundle-')
        cls.bundle = bundle_over(DOWNLOADS, pathlib.Path(cls.folder.name))

    @classmethod
    def tearDownClass(cls): cls.folder.cleanup()

    def setUp(self):
        self.site = Site(); self.addCleanup(self.site.server_close); self.addCleanup(self.site.shutdown)
        self.browser = Browser(); self.addCleanup(self.browser.close)
        # the blank tab it started with is the unrelated one
        [(self.unrelated, _)] = self.browser.pages()
        self.other = self.browser.send('Target.attachToTarget', {'targetId': self.unrelated, 'flatten': True})['sessionId']
        self.browser.send('Page.navigate', {'url': self.site.url('/unrelated.html')}, self.other)
        self.browser.wait(lambda: self.browser.value(self.other, 'document.title') == 'Unrelated page', 'the unrelated tab')
        self.target, self.session = self.browser.open(self.site.url('/chosen.html'))
        self.relay = Relay(self.browser.port); self.addCleanup(self.relay.close)

    def run_attach(self, *arguments, page=True):
        command = Command(self.bundle, '--cdp', f'http://127.0.0.1:{self.relay.port}', *(['--page', self.target] if page else []), '--no-sweeps', *arguments)
        self.addCleanup(command.close)
        return command

    def attached(self, *arguments):
        command = self.run_attach(*arguments)
        command.wait(lambda: 'press Ctrl+C to detach' in command.said(), 'the attach')
        return command

    def tab(self, command, expected):
        before = len(command.printed())
        self.browser.key(self.session)
        command.wait(lambda: expected in command.printed()[before:], f'{expected!r} to be printed')

    def read_from_the_top(self, command):
        self.browser.click_heading(self.session); self.tab(command, 'First link')

    def contents(self):
        """What the chosen page holds, and the tabs; the focus and the scroll, which the test's own keys moved, put back first."""
        self.browser.value(self.session, 'document.activeElement.blur(); scrollTo(0, 0); 1')
        return (self.browser.value(self.session, STATE), listeners(self.browser, self.session), same_site(self.browser, self.session), other_site(self.browser), self.browser.value(self.session, 'typeof window.__ae'), self.browser.pages())

    def unrelated_is_untouched(self):
        self.assertEqual(self.browser.value(self.other, '[location.pathname, document.title, typeof window.__ae].join()'), '/unrelated.html,Unrelated page,undefined')

    def attached_targets(self):
        return {c['params']['targetId'] for _, c in self.relay.commands if c['method'] in ('Target.attachToTarget', 'Target.getTargetInfo')}

    def assert_left_as_before(self, command, before):
        self.assertEqual(self.contents(), before)
        self.unrelated_is_untouched()
        self.assertEqual(self.attached_targets(), {self.target})
        self.assertIsNone(self.browser.process.poll())
        self.assertTrue(os.path.isdir(self.browser.folder))
        self.assertNotIn('unrelated.html', command.printed() + command.said())

    def test_ctrl_c_detaches_with_130_and_leaves_the_browser_and_its_tabs(self):
        before = self.contents()
        command = self.attached()
        self.read_from_the_top(command)
        started = below(command.process.pid)
        self.assertTrue(started)
        self.assertEqual(command.interrupt(), 130, command.said())
        self.assertIn('the page was open before Foresay came', command.said())
        self.assertIn('detached: the browser, its profile, its tabs and the page are left as they were', command.said())
        self.assert_left_as_before(command, before)

    def test_of_several_pages_none_is_watched_until_one_is_named(self):
        before = self.contents()
        unnamed = self.run_attach(page=False)
        self.assertEqual(unnamed.end(), 2, unnamed.said())
        for target, path in ((self.target, '/chosen.html'), (self.unrelated, '/unrelated.html')): self.assertIn(f'  {target}  {self.site.url(path)}\n', unnamed.said())
        self.assertIn('--page', unnamed.said())
        self.assertEqual((unnamed.printed(), self.relay.commands), ('', []))
        self.assertEqual(self.contents(), before)
        by_address = Command(self.bundle, '--cdp', f'http://127.0.0.1:{self.relay.port}', '--page', self.site.url('/chosen.html'))
        self.addCleanup(by_address.close)
        by_address.wait(lambda: 'press Ctrl+C to detach' in by_address.said(), 'the attach')
        self.assertIn(f'watching {self.site.url("/chosen.html")},', by_address.said())
        by_address.wait(lambda: 'lists: ' in by_address.printed(), 'the lists of the page')
        self.assertEqual(by_address.interrupt(), 130)
        self.assert_left_as_before(by_address, before)

    def test_a_closed_page_ends_with_0_and_the_browser_stays(self):
        command = self.attached()
        self.browser.send('Target.closeTarget', {'targetId': self.target})
        self.assertEqual(command.end(), 0, command.said())
        self.assertIn('the page was closed', command.said())
        self.assertIsNone(self.browser.process.poll())
        self.unrelated_is_untouched()

    def test_a_browser_that_goes_ends_with_1(self):
        command = self.attached()
        self.browser.kill()
        self.relay.close()
        self.assertEqual(command.end(), 1, command.said())
        self.assertIn('the browser is gone or cannot be reached', command.said())

    def test_a_connection_cut_for_more_than_a_second_is_made_again_and_the_command_goes_on(self):
        before = self.contents()
        command = self.attached()
        self.read_from_the_top(command)
        # the relay keeps the port and lets nothing through, as an address that takes the connection and does not answer
        self.relay.stall(); self.relay.cut()
        time.sleep(1.5)
        self.assertIsNone(command.process.poll(), command.said())
        self.relay.resume()
        command.wait(lambda: 'not told (reconnected)' in command.printed(), 'the connection to be made again')
        self.read_from_the_top(command)
        self.assertEqual(command.interrupt(), 130, command.said())
        self.assert_left_as_before(command, before)

    def test_jsonl_writes_nothing_but_events(self):
        command = self.attached('--jsonl')
        self.browser.click_heading(self.session)
        self.tab(command, 'First link')
        self.assertEqual(command.interrupt(), 130, command.said())
        events = [json.loads(line) for line in command.out]
        self.assertEqual((events[-1]['kind'], events[-1]['status'], events[-1]['reason']), ('status', 'closed', 'closed'))
        self.assertTrue(all(event['v'] == 1 for event in events))

    def test_a_killed_command_leaves_no_process_and_the_page_as_it_was(self):
        before = self.contents()
        command = self.attached()
        self.read_from_the_top(command)
        engine = below(command.process.pid)
        self.assertTrue(engine)
        command.process.kill()
        command.end()
        self.browser.wait(lambda: self.browser.value(self.session, 'typeof window.__ae') == 'undefined', 'the listener to be taken out')
        self.assert_left_as_before(command, before)


if __name__ == '__main__':
    unittest.main()
