"""systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'   (from the repository root)

A11-1062: a pass through the real pass_scope.sh, with no address, with a dead one and with a store (store.py). The pass and the sender are real processes in real scopes, so they need a user service manager, as
test_pass_scope.py's do."""
import fcntl, json, os, subprocess, sys, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import quiet_monitoring  # noqa: E402,F401
from monitor import store                                   # noqa: E402
from test_pass_scope import Scoped, read, write             # noqa: E402

# a reading of one copy that is not kept: it writes its result, says a copy started, and ends with 1
BODY = f'''echo result > "$1"
echo "$FORESAY_EVENTS" > "$1.events"
python3 -c 'import os, sys; sys.path.insert(0, "{os.path.dirname(HERE)}"); from monitor import events; events.emit("copy-start", run="a", pid=os.getpid(), born=events.born(os.getpid()), chromium="160.0.8195.19")'
sleep 1
exit 1
'''


class Pass(Scoped):
    def run_pass(self, settings, caller='', **more):
        """(its status, its result), started with a lock held on a descriptor, as the exam's shell holds its reading locks."""
        env = {'HOME': self.home, 'FORESAY_MONITOR': os.path.join(self.home, 'monitor.json'), 'FORESAY_EVENTS': '', 'PASS_SCOPE_MAIN': '', 'PASS_SCOPE_CALLER': caller, 'FORESAY_MONITOR_HOME': self.state(), 'FORESAY_MONITOR_EVERY': '0.2', **more}
        if settings is None:
            if os.path.exists(env['FORESAY_MONITOR']): os.remove(env['FORESAY_MONITOR'])
        else: write(env['FORESAY_MONITOR'], json.dumps(settings))
        result = os.path.join(self.home, 'result')
        script = write(os.path.join(self.home, 'body.sh'), BODY)
        done = self.start(['sh', '-c', f'exec 9>> "{self.home}/reading.lock"; flock 9; HERE="{os.path.dirname(HERE)}"; . "$HERE/pass_scope.sh"; exec_in_pass_scope "" sh "{script}" "$@"', 'pass', result], env)
        try: status = done.wait(30)
        except subprocess.TimeoutExpired: self.fail(f'the pass did not end in 30 s: {self.output()}')
        return status, read(result)

    def state(self, *parts): return os.path.join(self.home, '.local/share/a11ign/foresay-monitor', *parts)

    def sender_holds_its_lock(self):
        if not os.path.exists(self.state('sender.lock')): return False
        with open(self.state('sender.lock'), 'a', encoding='utf-8') as f:
            try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: return True
        return False

    def sender_is_done(self): return os.path.isdir(self.state('passes')) and not os.listdir(self.state('passes')) and not self.sender_holds_its_lock()

    def test_with_no_address_nothing_is_started_made_or_sent(self):
        stand_in = store.Store(); self.addCleanup(stand_in.close)
        for settings in (None, {'name': 'box1', 'metrics': stand_in.url, 'logs': stand_in.url}):
            status, result = self.run_pass(settings)
            self.assertEqual((status, result), (1, 'result\n'), self.output())
        time.sleep(0.5)
        self.assertFalse(os.path.exists(self.state()))
        self.assertEqual(stand_in.bodies, [])

    def test_a_pass_reports_to_its_store(self): self.assert_reports()

    def test_a_pass_that_ends_with_its_caller_reports_too(self): self.assert_reports(caller=str(os.getpid()))      # as reading_turn.py starts dev_loop.sh

    def assert_reports(self, caller=''):
        stand_in = store.Store(); self.addCleanup(stand_in.close)
        status, _ = self.run_pass({'name': 'box1', 'address': 'http://127.0.0.1', 'metrics': stand_in.url + '/api/v1/write', 'logs': stand_in.url + '/insert/jsonline'}, caller)
        self.assertEqual(status, 1, self.output())
        self.wait_for('the sender to end', self.sender_is_done)
        self.assertEqual([line['message'] for line in stand_in.lines if line['event'] == 'reading-discarded'], ['reading-discarded reason=pass-failed'])
        self.assertEqual(stand_in.latest('foresay_pass_open', host='box1'), 0)

    def test_a_dead_address_changes_neither_the_end_nor_the_result(self):
        """No clock says that the pass did not wait for the sender: the silent address is held open until the pass has ended, and a request to it is given longer than the pass is."""
        silent_url, listener = store.silent(); self.addCleanup(listener.close)
        without = self.run_pass(None)
        for name, url in (('nobody', store.nobody()), ('silent', silent_url)):
            with self.subTest(name):
                dead = self.run_pass({'name': 'box1', 'address': 'http://127.0.0.1', 'metrics': url, 'logs': url}, FORESAY_MONITOR_REQUEST_SECONDS='600')
                self.assertEqual(dead, without, self.output())
                # pass_scope.sh ends a start of the sender that takes 10 s, and the pass goes on with no folder: one that waited for the sender in its start has none
                self.assertTrue(read(os.path.join(self.home, 'result.events')).strip(), 'the sender\'s start did not end by itself')
                if name == 'silent':
                    self.assertTrue(self.sender_holds_its_lock(), 'the sender is still waiting for its answer')
                    with open(os.path.join(self.home, 'reading.lock'), 'a', encoding='utf-8') as f: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)      # it holds none of the pass's descriptors
                    listener.close()      # the request it waits in fails now
                self.wait_for('the sender to end', self.sender_is_done, 60)
        with open(self.state('state.json'), encoding='utf-8') as f: self.assertGreater(json.load(f)['lost']['figure not-sent'], 0)


if __name__ == '__main__': unittest.main()
