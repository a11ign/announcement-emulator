"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'   (from the repository root)

A11-1062: what the sender makes of a reading's events, at a stand-in store (store.py): each figure and each line, what is dropped and counted, and the pass folders it serves. No systemd and no browser."""
import contextlib, fcntl, io, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import quiet_monitoring  # noqa: E402,F401
import copy_limit, dev_loop, pass_scope                       # noqa: E402
from monitor import events, gate, remote_write, send, settings, start, store, waiting      # noqa: E402

CHROMIUM = '160.0.8195.19'
T = 1_800_000_000.0
MIB = 1024 * 1024
PASS_PID, COPY_PID = 100, 200
FIGURE = {'readings': [{'build': CHROMIUM, 'reading': 'devtools-linux', 'agreed': 90, 'units': 100, 'allUnits': 125, 'sets': {'development': {'agreed': 90, 'units': 100, 'allUnits': 125}}},
                       {'build': CHROMIUM, 'reading': 'devtools-macos', 'agreed': 1, 'units': 2}],
          'secondary': [{'build': CHROMIUM, 'reading': 'devtools-linux', 'agreed': 30, 'units': 40}], 'lostPages': []}


def read(path):
    with open(path, encoding='utf-8') as f: return f.read()


def write(path, text, mode='w'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode, encoding='utf-8') as f: f.write(text)


class Reading(unittest.TestCase):
    """A made-up computer: a folder for the sender, a /proc with the processes a test names, a clock and a store."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home, self.proc = os.path.join(folder.name, 'home'), os.path.join(folder.name, 'proc')
        os.makedirs(self.proc)
        self.store = store.Store(); self.addCleanup(self.store.close)
        self.clock = T
        self.process(PASS_PID, ['python3', 'pass_scope.py', 'run']); self.process(COPY_PID, ['python3', 'copy_limit.py', 'run'])

    def process(self, pid, words, parent=1, born=7):
        write(f'{self.proc}/{pid}/stat', f'{pid} (a b) S {parent} ' + ' '.join(['0'] * 17) + f' {born} 0\n')
        write(f'{self.proc}/{pid}/cmdline', '\0'.join(words) + '\0')

    def ends(self, pid): os.remove(f'{self.proc}/{pid}/stat'); os.remove(f'{self.proc}/{pid}/cmdline')

    def event(self, event, at=1.0, folder='p1', **fields):
        write(os.path.join(self.home, 'passes', folder, 'events.jsonl'), json.dumps({'e': event, 't': T + at, **fields}) + '\n', 'a')

    def sender(self, **config): return send.Sender(self.home, self.store.config(**config), self.proc, lambda: self.clock)

    def started(self, folder='p1'):
        self.event('tree', folder=folder, version='1.2.3', commit='abc1234')
        self.event('pass-start', folder=folder, pid=PASS_PID, born=7, label='owner-13')

    def copy(self, run='r1', at=2.0, folder='p1'):
        self.event('copy-start', at, folder, run=run, pid=COPY_PID, born=7, chromium=CHROMIUM)
        self.event('report-begin', at, folder, run=run, chromium=CHROMIUM)

    def page(self, run='r1', page=18171, result='read', seconds=70.0, errors=(), at=3.0, **more):
        self.event('page', at, run=run, chromium=CHROMIUM, page=page, result=result, seconds=seconds, errors=list(errors), **more)

    def done(self, run='r1', kept=True, killed=False, peak=1500, at=8.0):
        self.event('report-end', at - 1, run=run)
        self.event('copy-end', at, run=run, kept=kept, killed=killed, peakMb=peak)

    def messages(self): return [line['message'] for line in self.store.lines]

    def latest(self, name, **labels): return self.store.latest(name, host='box1', **labels)


class Figures(Reading):
    def test_each_figure_of_a_known_reading(self):
        self.started(); self.copy()
        self.page(seconds=70.0, copyMb=900); self.page(page=18515, result='failed', seconds=135.0, errors=['page-failed'], copyMb=1100)
        self.process(300, ['python3', '/x/reading_turn.py', 'start'])
        sender = self.sender()
        sender.round()
        self.assertEqual(self.latest('foresay_copies_running', chromium=CHROMIUM), 1)
        self.assertEqual(self.latest('foresay_readings', state='running'), 1)
        self.assertEqual(self.latest('foresay_readings', state='waiting'), 1)
        self.assertEqual(self.latest('foresay_pass_open'), 1)
        self.assertEqual(self.latest('foresay_info', chromium=CHROMIUM, version='1.2.3', commit='abc1234'), 1)
        self.assertEqual(self.latest('foresay_copy_memory_bytes'), 1100 * MIB)
        self.assertEqual(self.latest('foresay_pages_total', result='read', chromium=CHROMIUM), 0, 'a page is counted once its copy is kept')
        self.done(peak=1500)
        rows, valid = dev_loop.figure_rows(FIGURE)
        self.event('figure', 9.0, source='pass', rows=rows, valid=valid)
        self.event('idle', 9.5, chromium=CHROMIUM, minutes=148.3)
        sender.round()
        self.assertEqual(self.latest('foresay_idle_copy_minutes', chromium=CHROMIUM), 148.3)
        self.assertEqual(self.latest('foresay_copies_running', chromium=CHROMIUM), 0)
        self.assertEqual(self.latest('foresay_pages_total', result='read', chromium=CHROMIUM), 1)
        self.assertEqual(self.latest('foresay_pages_total', result='failed', chromium=CHROMIUM), 1)
        self.assertEqual(self.latest('foresay_page_seconds_total', chromium=CHROMIUM), 205)
        self.assertEqual(self.latest('foresay_page_longest_seconds'), 135)
        self.assertEqual(self.latest('foresay_copy_memory_bytes'), 1500 * MIB)
        for label, percent, coverage, misses in (('development', 90, 80, 10), ('combined', 90, 80, 10), ('secondary', 75, None, 10)):
            self.assertEqual((self.latest('foresay_figure_percent', set=label, chromium=CHROMIUM), self.latest('foresay_coverage_percent', set=label), self.latest('foresay_misses', set=label)), (percent, coverage, misses), label)
        self.assertEqual(self.latest('foresay_figure_valid', chromium=CHROMIUM), 1)
        self.assertEqual([at for name, _, _, at in self.store.samples if name == 'foresay_misses'][0], int((T + 9) * 1000), 'stamped with the time the pass was scored')
        self.assertEqual({name for name, *_ in self.store.samples}, set(gate.FIGURES), 'every figure is one of a known reading')

    def test_an_idle_figure_with_a_build_the_gate_does_not_allow_is_dropped_and_counted(self):
        self.started(); self.copy()
        self.event('idle', 9.0, chromium='http://10.0.0.1/', minutes=1.0)
        sender = self.sender(); sender.round(); sender.round()
        self.assertEqual([name for name, *_ in self.store.samples if name == 'foresay_idle_copy_minutes'], [])
        self.assertEqual(self.latest('foresay_lost_total', what='figure', reason='word-refused'), 1)

    def test_a_lost_page_makes_the_figure_of_its_build_not_valid(self):
        self.assertEqual(dev_loop.figure_rows({**FIGURE, 'lostPages': [{'build': CHROMIUM}]})[1], {CHROMIUM: False})

    def test_counters_go_on_rising_from_one_reading_to_the_next_and_the_peaks_start_again(self):
        self.started(); self.copy(); self.page(copyMb=1400, seconds=90.0); self.done(); self.event('pass-end', 10.0, status=0)
        self.sender().round()
        self.started('p2'); self.copy('r2', folder='p2')
        self.event('page', 3.0, 'p2', run='r2', page=18113, result='read', seconds=60.0, errors=[], copyMb=800)
        self.event('copy-end', 9.0, 'p2', run='r2', kept=True, killed=False, peakMb=None)
        self.event('report-end', 8.0, 'p2', run='r2')
        self.sender().round()
        self.assertEqual(self.latest('foresay_pages_total', result='read', chromium=CHROMIUM), 2)
        self.assertEqual((self.latest('foresay_copy_memory_bytes'), self.latest('foresay_page_longest_seconds')), (800 * MIB, 60))

    def test_a_pass_with_no_copy_sends_no_reading_and_no_line(self):
        self.started(); self.event('pass-end', 4.0, status=1)
        self.sender().round()
        self.assertIsNone(self.latest('foresay_pass_open'))
        self.assertEqual((self.latest('foresay_readings', state='running'), self.store.lines), (0, []))


class Lines(Reading):
    def test_each_kind_of_a_page_gives_its_line(self):
        self.started(); self.copy()
        kinds = ['browser-crashed', 'browser-not-started', 'page-timed-out', 'memory-limit', 'page-failed']
        for n, kind in enumerate(kinds): self.page(page=18100 + n, result='failed', errors=[kind])
        self.event('list-empty', 7.0, run='r1', page=18171, list='landmarks')
        self.done()
        self.sender().round()
        self.assertEqual(self.messages(), [f'{kind} page={18100 + n} chromium={CHROMIUM} pass=owner-13' for n, kind in enumerate(kinds)] + [f'list-empty page=18171 list=landmarks chromium={CHROMIUM} pass=owner-13'])
        self.assertEqual(self.store.lines[0], {'timestamp': '2027-01-15T08:00:03.000+00:00', 'message': self.messages()[0], 'host': 'box1', 'unit': 'foresay', 'event': 'browser-crashed', 'level': 'error'})
        for kind in (*kinds, 'list-empty'): self.assertEqual(self.latest('foresay_errors_total', kind=kind), 1, kind)

    def test_a_reading_discarded_is_one_line_with_the_first_reason(self):
        self.started(); self.copy(); self.done()
        self.event('discarded', 8.5, reason='runtime-failed'); self.event('discarded', 8.6, reason='memory-limit'); self.event('pass-end', 9.0, status=1)
        self.sender().round()
        self.assertEqual(self.messages(), ['reading-discarded reason=runtime-failed pass=owner-13'])

    def test_a_pass_that_fails_or_dies_after_a_copy_is_a_reading_discarded(self):
        for status in (1, 143):
            with self.subTest(status):
                self.store.lines.clear()
                self.started(); self.copy(); self.done(); self.event('pass-end', 9.0, status=status)
                self.sender().round()
                self.assertEqual(self.messages(), ['reading-discarded reason=pass-failed pass=owner-13'])
        self.store.lines.clear()
        self.started(); self.copy(); self.done()
        sender = self.sender(); sender.round()
        self.ends(PASS_PID); sender.round()
        self.assertEqual(self.messages(), ['reading-discarded reason=pass-killed pass=owner-13'])
        self.assertEqual(os.listdir(os.path.join(self.home, 'passes')), [])

    def test_a_pass_whose_copies_all_wait_for_room_reads_runs_no_copy_and_is_told_of_where_it_dies(self):
        """A11-1197."""
        self.started(); self.event('copy-wait', 2.0, run='r1', chromium=CHROMIUM)
        sender = self.sender(); sender.round()
        self.assertEqual((self.latest('foresay_readings', state='running'), self.latest('foresay_copies_running', chromium=CHROMIUM), self.messages()), (1, 0, []))
        self.ends(PASS_PID); sender.round()
        self.assertEqual(self.messages(), ['reading-discarded reason=pass-killed pass=owner-13'])

    def test_a_turn_or_lease_given_back_and_a_scored_pass_with_a_lost_page_discard_nothing(self):
        for status in send.GIVEN_BACK:
            with self.subTest(status):
                self.started(); self.copy(); self.done(); self.event('pass-end', 9.0, status=status)
                self.sender().round()
                self.assertEqual(self.store.lines, [])

    def test_a_copy_that_gives_no_sign_for_5_minutes_stopped_answering_and_is_told_once(self):
        self.started(); self.copy()
        sender = self.sender()
        self.clock = T + 2 + send.SILENT_SECONDS; sender.round()
        self.assertEqual(self.store.lines, [])
        self.event('alive', 200.0, run='r1')
        self.clock = T + 200 + send.SILENT_SECONDS; sender.round()
        self.assertEqual(self.store.lines, [])
        self.clock += 1; sender.round(); sender.round()
        self.assertEqual(self.messages(), [f'copy-stopped-answering chromium={CHROMIUM} pass=owner-13'])

    def test_a_copy_that_ends_or_dies_with_no_report_stopped_answering(self):
        for name, ending in (('ended', lambda: self.event('copy-end', 5.0, run='r1', kept=True, killed=False, peakMb=1)), ('died', lambda: self.ends(COPY_PID))):
            with self.subTest(name):
                self.store.lines.clear()
                self.process(COPY_PID, ['python3', 'copy_limit.py'])
                self.started(); self.copy(); ending()
                self.sender().round()
                self.assertEqual(self.messages(), [f'copy-stopped-answering chromium={CHROMIUM} pass=owner-13'])
                self.event('pass-end', 9.0, status=0); self.sender().round()


class Kept(Reading):
    def test_an_out_dir_name_that_does_not_pass_costs_the_word_and_not_the_line(self):
        self.event('pass-start', pid=PASS_PID, born=7, label='a' * 41); self.copy(); self.page(result='failed', errors=['page-failed']); self.done()
        self.sender().round()
        self.assertEqual(self.messages(), [f'page-failed page=18171 chromium={CHROMIUM}'])

    def test_a_pass_whose_folder_is_gone_reads_no_more(self):
        self.started(); self.copy(); self.sender().round()
        os.remove(os.path.join(self.home, 'passes', 'p1', 'events.jsonl')); os.rmdir(os.path.join(self.home, 'passes', 'p1'))
        self.sender().round()
        self.assertEqual((self.latest('foresay_readings', state='running'), self.latest('foresay_pass_open')), (0, 0))


class ReadAgain(Reading):
    def test_a_dropped_run_counts_no_page_and_gives_one_memory_limit_line(self):
        self.started(); self.copy()
        self.page(); self.page(page=18515, result='failed', errors=['page-failed'])
        self.done(kept=False, killed=True)
        sender = self.sender(); sender.round()
        self.copy('r2', 9.0)
        self.page('r2', at=10.0); self.page('r2', page=18515, result='failed', errors=['page-failed'], at=11.0)
        self.done('r2', at=13.0)
        sender.round()
        self.assertEqual((self.latest('foresay_pages_total', result='read', chromium=CHROMIUM), self.latest('foresay_pages_total', result='failed', chromium=CHROMIUM)), (1, 1))
        self.assertEqual(self.messages(), [f'memory-limit chromium={CHROMIUM} pass=owner-13', f'page-failed page=18515 chromium={CHROMIUM} pass=owner-13'])

    def test_a_page_of_a_dropped_run_that_is_read_after_the_drop_is_not_counted(self):
        self.started(); self.copy(); self.done(kept=False, killed=True)
        sender = self.sender(); sender.round()
        self.page(at=7.0); sender.round()
        self.assertEqual(self.latest('foresay_pages_total', result='read', chromium=CHROMIUM), 0)

    def test_a_pass_that_dies_before_its_run_is_settled_still_sends_its_pages(self):
        self.started(); self.copy(); self.page()
        sender = self.sender(); sender.round()
        self.ends(PASS_PID); sender.round()
        self.assertEqual(self.latest('foresay_pages_total', result='read', chromium=CHROMIUM), 1)


class Privacy(Reading):
    def test_an_address_a_title_and_speech_reach_nothing_that_is_sent(self):
        secret = ('https://example.org/a/private?q=1', 'My private title', 'heading, level 1, private words')
        address, title, speech = secret
        self.event('tree', version=title, commit=address)
        self.event('pass-start', pid=PASS_PID, born=7, label=address, url=address)
        self.event('copy-start', 2.0, run=speech, pid=COPY_PID, born=7, chromium=address, title=title)
        self.event('page', 3.0, run=speech, page=address, result='read', seconds=1.0, errors=['page-failed', speech], title=title, speech=speech)
        self.event('page', 3.0, run=speech, page=18171, result=title, seconds=1.0, errors=[])
        self.event('list-empty', 4.0, run=speech, page=18171, list=speech)
        self.event('discarded', 5.0, reason=speech)
        self.event('figure', 6.0, source='pass', rows=[{'chromium': CHROMIUM, 'set': address, 'percent': 1, 'coverage': 1, 'misses': 1}], valid={title: True})
        self.event('copy-end', 7.0, run=speech, kept=True, killed=False, peakMb=1)
        sender = self.sender(); sender.round(); sender.round()
        sent = b''.join(store.unsnappy(body) if path.startswith('/api/v1/write') else body for path, body in self.store.bodies)
        for words in (*secret, 'example.org', 'private'): self.assertNotIn(words.encode(), sent)
        for what in gate.WHAT: self.assertGreater(self.latest('foresay_lost_total', what=what, reason='word-refused'), 0)
        log = read(os.path.join(self.home, 'sender.log'))
        for words in (*secret, 'example.org', 'private'): self.assertNotIn(words, log)
        for said in ('event=page words=result', 'event=list-empty words=list', 'event=reading-discarded words=reason', 'words=chromium'): self.assertIn(said, log)

    def test_an_event_that_cannot_be_read_is_logged_with_no_word_of_it(self):
        speech = 'heading, level 1, private words'
        self.started(); self.copy()
        self.event(speech, at=3.0)      # no handler: not an event of this sender
        self.event('page', run='r1', chromium=CHROMIUM, page=1, result='read', seconds=speech, errors=[])      # a ValueError quotes the value
        write(os.path.join(self.home, 'passes', 'p1', 'events.jsonl'), json.dumps({'e': speech}) + '\n' + speech + '\n', 'a')
        self.done()
        self.sender().round(); self.sender().round()
        log = read(os.path.join(self.home, 'sender.log'))
        self.assertNotIn('private', log)
        self.assertIn('what=line reason=unreadable count=1 event=page error=ValueError', log)
        self.assertIn('event=unknown error=NoTime', log)
        self.assertNotIn(b'private', b''.join(body for _, body in self.store.bodies))


class Lost(Reading):
    def test_what_a_dead_address_loses_is_counted_and_sent_once_it_answers(self):
        silent_url, listener = store.silent(); self.addCleanup(listener.close)
        for name, url in (('nobody', store.nobody()), ('silent', silent_url)):
            with self.subTest(name), mock.patch.object(send, 'REQUEST_SECONDS', 0.2):
                self.store.samples.clear()
                before = send.Sender(self.home, self.store.config(), self.proc).state['lost']
                line, figure = before.get('line not-sent', 0), before.get('figure not-sent', 0)
                self.started(); self.copy(); self.page(result='failed', errors=['page-failed']); self.done()
                send.Sender(self.home, self.store.config(metrics=url, logs=url), self.proc, lambda: T).round()
                self.sender().round()
                self.assertEqual(self.latest('foresay_lost_total', what='line', reason='not-sent'), line + 1)
                self.assertGreater(self.latest('foresay_lost_total', what='figure', reason='not-sent'), figure + 10)
                for reason in ('word-refused', 'unreadable'): self.assertEqual(self.latest('foresay_lost_total', what='line', reason=reason), 0, reason)
                error = 'ConnectionRefusedError' if name == 'nobody' else 'TimeoutError'
                self.assertIn(f'what=line reason=not-sent count=1 error={error}\n', read(os.path.join(self.home, 'sender.log')))
                self.event('pass-end', 9.0, status=0); self.sender().round()


class Reasons(Reading):
    def lost(self):
        return {(what, reason): self.latest('foresay_lost_total', what=what, reason=reason) for what in gate.WHAT for reason in gate.LOSSES if self.latest('foresay_lost_total', what=what, reason=reason)}

    def log(self): return [line.split(' ', 1)[1] for line in read(os.path.join(self.home, 'sender.log')).splitlines()]

    def rounds(self):
        sender = self.sender(); sender.round(); sender.round()

    def test_with_nothing_lost_every_pair_is_sent_as_0_and_nothing_is_logged(self):
        self.started(); self.rounds()
        for what in gate.WHAT:
            for reason in gate.LOSSES: self.assertEqual(self.latest('foresay_lost_total', what=what, reason=reason), 0, (what, reason))
        self.assertFalse(os.path.exists(os.path.join(self.home, 'sender.log')))

    def test_a_word_refused_for_a_line(self):
        self.started(); self.copy(); self.page(page='/private', result='failed', errors=['page-failed']); self.done()
        self.rounds()
        self.assertEqual(self.lost(), {('line', 'word-refused'): 1})
        self.assertEqual(self.log(), ['what=line reason=word-refused count=1 event=page-failed words=page'])

    def test_a_kind_that_is_not_known_is_not_logged_as_it_came(self):
        self.started(); self.copy(); self.page(errors=['private words']); self.done()
        self.rounds()
        self.assertEqual(self.log(), ['what=line reason=word-refused count=1 event=unknown words=kind'])

    def test_a_word_refused_for_a_figure(self):
        self.started(); self.copy(); self.page(result='private'); self.done()
        self.event('figure', 9.0, source='pass', rows=[{'chromium': CHROMIUM, 'set': 'A private set', 'misses': 1}], valid={})
        self.rounds()
        self.assertEqual(self.lost(), {('figure', 'word-refused'): 2})
        self.assertCountEqual(self.log(), ['what=figure reason=word-refused count=1 event=page words=result', 'what=figure reason=word-refused count=1 event=figure figure=foresay_misses words=set'])

    def test_a_figure_whose_name_is_not_on_the_list_is_not_logged_by_it(self):
        self.started(); sender = self.sender(); sender.scores.append(('private', {}, 1.0, 1)); sender.round()
        self.assertEqual(self.log(), ['what=figure reason=word-refused count=1 event=figure figure=unknown words='])

    def test_a_handler_that_raises_and_a_line_that_is_no_event_are_unreadable(self):
        path = os.path.join(self.home, 'passes', 'p1', 'events.jsonl')
        for case, line, said in (('a handler', json.dumps({'e': 'tree', 't': T}), 'event=tree error=KeyError'), ('not JSON', '{"e": "page"', 'event=unknown error=JSONDecodeError'),
                                 ('not an object', '[1]', 'event=unknown error=NotAnObject'), ('no time', '{"e": "page"}', 'event=page error=NoTime'),
                                 ('a time that is no number', '{"e": "copy-end", "t": "now"}', 'event=copy-end error=NoTime'), ('too large', '{"e": "page", "t": 1, "run": "r", "seconds": 1%s, "result": "read"}' % ('0' * 400), 'event=page error=OverflowError')):
            with self.subTest(case), tempfile.TemporaryDirectory() as home:
                self.home, path = home, os.path.join(home, 'passes', 'p1', 'events.jsonl')
                self.store.samples.clear()
                write(path, line + '\n'); self.rounds()
                self.assertEqual(self.lost(), {('line', 'unreadable'): 1})
                self.assertEqual(self.log(), [f'what=line reason=unreadable count=1 {said}'])

    def test_an_http_status_is_logged(self):
        self.started(); self.copy(); self.page(result='failed', errors=['page-failed']); self.done()
        refusal = send.urllib.error.HTTPError('http://h', 503, 'private', {}, None)
        with mock.patch.object(send, 'post', side_effect=refusal): self.sender().round()
        self.assertIn('what=line reason=not-sent count=1 error=HTTPError status=503', self.log())

    def test_a_state_of_a_sender_before_loads_and_its_counts_with_no_reason_are_dropped(self):
        write(os.path.join(self.home, 'state.json'), json.dumps({'lost': {'figure': 3, 'line': 2}, 'errors': {'page-failed': 4}}))
        self.rounds()
        self.assertEqual((self.lost(), self.latest('foresay_errors_total', kind='page-failed')), ({}, 4))
        self.assertEqual(json.loads(read(os.path.join(self.home, 'state.json')))['lost'], {})

    def test_the_log_is_renamed_past_its_bound_and_one_that_cannot_be_written_is_ignored(self):
        path = os.path.join(self.home, 'sender.log')
        write(path, 'x' * send.LOG_BYTES)
        sender = self.sender()
        sender.lose('line', 'unreadable')
        self.assertFalse(os.path.exists(path + '.1'), 'at the bound it is not past it')
        write(path + '.1', 'older')
        sender.lose('line', 'unreadable')
        self.assertGreater(os.path.getsize(path + '.1'), send.LOG_BYTES)
        self.assertEqual(len(self.log()), 1)
        os.remove(path); os.mkdir(path)
        sender.lose('line', 'unreadable')
        self.assertEqual(sender.state['lost']['line unreadable'], 3)


class Silence(Reading):
    def test_a_clean_end_sends_0(self):
        self.started(); self.copy(); self.done()
        sender = self.sender(); sender.round()
        self.event('pass-end', 9.0, status=0); sender.round()
        self.assertEqual(self.latest('foresay_pass_open'), 0)

    def test_a_computer_that_should_read_all_the_time_sends_no_0(self):
        self.started(); self.copy(); self.done()
        sender = self.sender(alwaysReading=True); sender.round()
        self.event('pass-end', 9.0, status=0); sender.round()
        self.assertEqual({value for name, _, value, _ in self.store.samples if name == 'foresay_pass_open'}, {1})

    def test_a_sender_that_is_killed_leaves_1_as_the_last_word(self):
        self.started(); self.copy(); self.sender().round()
        self.assertEqual(self.latest('foresay_pass_open'), 1)


class OneSender(Reading):
    def config(self): return self.store.config()

    def test_two_passes_at_once_are_one_series(self):
        self.started(); self.copy(); self.started('p2'); self.copy('r2', folder='p2')
        self.sender().round()
        self.assertEqual([value for name, _, value, _ in self.store.samples if name == 'foresay_pass_open'], [1])
        self.assertEqual(self.latest('foresay_readings', state='running'), 2)

    def test_a_second_sender_ends_at_once(self):
        os.makedirs(self.home)
        with open(os.path.join(self.home, 'sender.lock'), 'a') as held, mock.patch.object(send, 'serve') as serve:
            fcntl.flock(held, fcntl.LOCK_EX)
            send.run(self.home, self.config(), 0)
            serve.assert_not_called()

    def test_a_pass_that_starts_as_the_sender_ends_is_still_served(self):
        served = []

        def serve(sender, every):
            served.append(sender.pass_folders())
            if len(served) == 1: self.started('late')
            else: os.remove(os.path.join(self.home, 'passes', 'late', 'events.jsonl')); os.rmdir(os.path.join(self.home, 'passes', 'late'))

        with mock.patch.object(send, 'serve', serve): send.run(self.home, self.config(), 0)
        self.assertEqual([len(folders) for folders in served], [0, 1])

    def test_it_serves_until_no_pass_is_left_and_a_folder_no_pass_started_in_goes(self):
        os.makedirs(os.path.join(self.home, 'passes', 'never'))
        sender = send.Sender(self.home, self.config(), self.proc)
        sender.round()
        self.assertEqual(len(sender.pass_folders()), 1)
        made = os.path.getmtime(os.path.join(self.home, 'passes', 'never'))
        sender.now = lambda: made + send.UNSTARTED_SECONDS + 1
        send.serve(sender, 0)
        self.assertEqual(sender.pass_folders(), [])

    def test_a_line_that_is_not_whole_yet_is_read_once_it_is(self):
        self.started(); self.copy(); self.done()
        path = os.path.join(self.home, 'passes', 'p1', 'events.jsonl')
        whole = json.dumps({'e': 'discarded', 't': T + 9, 'reason': 'memory-limit'}) + '\n'
        write(path, whole[:10], 'a')
        sender = self.sender(); sender.round()
        self.assertEqual(self.store.lines, [])
        write(path, whole[10:], 'a'); sender.round()
        self.assertEqual(len(self.store.lines), 1)


class Waiting(Reading):
    def test_a_development_loop_and_an_exam_that_wait_and_one_of_each_that_reads(self):
        self.ends(PASS_PID); self.ends(COPY_PID)
        self.process(10, ['python3', '/r/reading_turn.py', 'start', '/lock'])      # waits
        self.process(20, ['python3', '/r/reading_turn.py', 'start', '/lock'])      # reads: its pass is under it
        self.process(21, ['atomaut', 'budget', 'run'], parent=20)
        self.process(22, ['python3', '/r/pass_scope.py', 'run', '--', 'sh', '/r/dev_loop.sh'], parent=21)
        self.process(30, ['python3', '/r/reading_turn.py', 'start', '/l', '--', 'env', 'SHARDS=', 'sh', '/r/production_exam.sh', 'read', 'frozen'])      # an exam that waits
        self.process(40, ['python3', '/r/pass_scope.py', 'run', '--', 'sh', '/r/production_exam.sh', 'in-turn'])      # reads
        self.assertEqual(waiting.waiting(self.proc), 2)


class Settings(unittest.TestCase):
    def load(self, text):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, 'm.json')
        if text is not None: write(path, text)
        with contextlib.redirect_stderr(io.StringIO()) as said: return settings.load({'FORESAY_MONITOR': path}), said.getvalue()

    def test_an_address_alone_means_the_stores_ports(self):
        found, _ = self.load('{"name": "agents", "address": "http://127.0.0.1"}')
        self.assertEqual(found, {'name': 'agents', 'metrics': 'http://127.0.0.1:8428/api/v1/write',
                                 'logs': 'http://127.0.0.1:9428/insert/jsonline?_stream_fields=host,unit&_msg_field=message&_time_field=timestamp', 'alwaysReading': False})

    def test_either_url_can_be_named(self):
        found, _ = self.load('{"name": "a", "address": "http://h", "metrics": "http://m", "logs": "http://l", "alwaysReading": true}')
        self.assertEqual((found['metrics'], found['logs'], found['alwaysReading']), ('http://m', 'http://l', True))

    def test_no_file_and_no_address_send_nothing_and_say_nothing(self):
        for text in (None, '{}', '{"name": "agents"}'): self.assertEqual(self.load(text), (None, ''), text)

    def test_a_file_that_cannot_be_used_is_said_once(self):
        for text in ('{', '[]', '{"name": "a b", "address": "http://h"}'):
            found, said = self.load(text)
            self.assertIsNone(found, text); self.assertEqual(said.count('nothing is sent'), 1, text)


class Encoding(unittest.TestCase):
    def test_one_request_byte_by_byte(self):
        name, host = b'\x0a\x0d\x0a\x08__name__\x12\x01m', b'\x0a\x09\x0a\x04host\x12\x01h'
        sample = b'\x12\x0c\x09\x00\x00\x00\x00\x00\x00\xf0\x3f\x10\xac\x02'
        series = name + host + sample
        message = b'\x0a' + bytes([len(series)]) + series
        self.assertEqual(remote_write.request([('m', {'host': 'h'}, 1.0, 300)]), bytes([len(message), (len(message) - 1) << 2]) + message)

    def test_a_long_block_is_whole(self):
        data = bytes(range(256)) * 600
        self.assertEqual(store.unsnappy(remote_write.snappy(data)), data)


class Writers(unittest.TestCase):
    """The places of a reading that write events."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.folder = folder.name
        patcher = mock.patch.dict(os.environ, {events.FOLDER: self.folder}); patcher.start(); self.addCleanup(patcher.stop)

    def written(self):
        return [json.loads(line) for name in sorted(os.listdir(self.folder)) if name.startswith('py-') for line in read(os.path.join(self.folder, name)).splitlines()]

    def copy_run(self, attempts, workers=2):
        made = iter(attempts)
        seen_runs = []

        def attempt(_workers, _each, _over, _command, env, began):
            began(0.0)      # as a copy in a scope
            seen_runs.append(env['FORESAY_RUN'])
            return next(made)

        env = {events.FOLDER: self.folder, 'ANNOUNCEMENT_EMULATOR_PATH': f'/x/cache/{CHROMIUM}'}
        with mock.patch.object(copy_limit, 'attempt', attempt), contextlib.redirect_stderr(io.StringIO()): status = copy_limit.run(workers, 100, ['x'], env)
        return status, seen_runs, self.written()

    def test_a_copy_says_its_start_and_its_end(self):
        status, runs, found = self.copy_run([(0, {'kills': 0, 'peakMb': 50}, [])])
        self.assertEqual(status, 0)
        self.assertEqual([(e['e'], e['run']) for e in found], [('copy-start', runs[0]), ('copy-end', runs[0])])
        self.assertEqual((found[0]['chromium'], found[0]['pid'], found[0]['born']), (CHROMIUM, os.getpid(), events.born(os.getpid())))
        self.assertEqual((found[1]['kept'], found[1]['killed'], found[1]['peakMb']), (True, False, 50))

    def test_a_copy_read_again_drops_the_run_before_and_each_has_its_number(self):
        note = {'address': 'a', 'from': 0}
        _, runs, found = self.copy_run([(1, {'kills': 1, 'peakMb': 1}, [note]), (1, {'kills': 1, 'peakMb': 1}, [note]), (0, {'kills': 0, 'peakMb': 1}, [])])
        self.assertEqual([(e['kept'], e['killed']) for e in found if e['e'] == 'copy-end'], [(False, True), (False, True), (True, False)])
        self.assertEqual(len(set(runs)), len(runs))

    def test_a_refused_copy_is_a_reading_discarded(self):
        _, _, found = self.copy_run([(1, {'kills': 1, 'peakMb': 1}, [])], workers=1)
        self.assertEqual([(e['e'], e.get('reason'), e.get('kept')) for e in found], [('copy-start', None, None), ('copy-end', None, True), ('discarded', 'memory-limit', None)])

    def test_a_spoiled_reading_and_a_figure_are_said_by_dev_loop(self):
        run = os.path.join(self.folder, 'run.json'); write(run, json.dumps({'workers': [{'failure': 'gone'}]}))
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(dev_loop.main(['whole', run]), 1)
        self.assertEqual([(e['e'], e['reason']) for e in self.written()], [('discarded', 'runtime-failed')])

    def test_the_figure_command_says_the_scored_rows(self):
        out = os.path.join(self.folder, 'out'); write(os.path.join(out, 'dev-figure.json'), json.dumps(FIGURE))
        with mock.patch.object(dev_loop, 'figure_command', return_value=''), contextlib.redirect_stdout(io.StringIO()): dev_loop.main(['figure', out, 'r=d'])
        self.assertEqual([(e['e'], len(e['rows']), e['valid']) for e in self.written()], [('figure', 3, {CHROMIUM: True})])

    def test_each_page_of_a_batch_has_its_place_in_the_set(self):
        pages = os.path.join(self.folder, 'pages.json'); write(pages, json.dumps([{'address': a} for a in 'abc']))
        names = dev_loop.write_batches(pages, 2, self.folder)
        self.assertEqual([p['number'] for name in names for p in json.loads(read(name))], [1, 2, 3])

    def test_a_pass_is_named_by_its_out_dir(self):
        self.assertEqual(pass_scope.label_of(['sh', 'dev_loop.sh', '--in-scope', '/x/pass-owner-13/', '--full']), 'pass-owner-13')
        self.assertIsNone(pass_scope.label_of(['sh', 'production_exam.sh', 'in-scope', 'frozen']))

    def test_with_no_folder_nothing_is_written_and_a_folder_that_is_gone_fails_nothing(self):
        with mock.patch.dict(os.environ, {events.FOLDER: ''}): events.emit('x')
        self.assertEqual(os.listdir(self.folder), [])
        with mock.patch.dict(os.environ, {events.FOLDER: os.path.join(self.folder, 'gone')}): events.emit('x')

    def test_a_sender_is_given_no_descriptor_and_no_pass_folder(self):
        with mock.patch.object(start.subprocess, 'Popen') as popen: start.start_sender()
        given = popen.call_args.kwargs
        self.assertTrue(given['close_fds'] and given['start_new_session'])
        self.assertNotIn(events.FOLDER, given['env'])


class ExamScore(Reading):
    """An exam's score: its totals, by exam and build."""
    OLDER = '159.0.8154.6'

    def scored(self):
        score = os.path.join(self.home, 'score')
        for build, agreed in ((CHROMIUM, 90), (self.OLDER, 45)):
            write(os.path.join(score, 'frozen', 'round', 'held-out', build, 'devtools-linux', 'rates.json'), json.dumps({'pages': 22, 'headline': {'agreed': agreed, 'units': 100}}))
            rows = [{'kind': sorted(dev_loop.sweep_plans.UNIT_KINDS)[0], 'address': 'https://sealed.example/private'}] * 125
            write(os.path.join(score, 'frozen', 'work', 'held-out', build, 'devtools-linux', 'agreement.json'), json.dumps({'rows': rows, 'status': {}}))
        return score

    def record(self, score, folder):
        self.started(folder)
        with mock.patch.dict(os.environ, {events.FOLDER: os.path.join(self.home, 'passes', folder)}): dev_loop.main(['exam-figure', score, 'production-exam-4'])
        self.event('pass-end', 99.0, folder, status=0)
        self.sender().round()

    def series(self): return [(name, labels, value) for name, labels, value, _ in self.store.samples if name.startswith(('foresay_figure', 'foresay_coverage', 'foresay_misses'))]

    def test_a_known_exam_result_gives_its_figures_by_exam_and_build_and_nothing_of_a_page(self):
        self.record(self.scored(), 'p1')
        labels = lambda build: {'chromium': build, 'set': 'production-exam-4', 'source': 'exam'}
        self.assertCountEqual(self.series(), [(name, labels(build), value) for build, percent, misses in ((CHROMIUM, 90, 10), (self.OLDER, 45, 55))
                                             for name, value in (('foresay_figure_percent', percent), ('foresay_coverage_percent', 80), ('foresay_misses', misses))])
        self.assertNotIn(b'sealed.example', b''.join(body for _, body in self.store.bodies))

    def test_a_score_recorded_again_is_the_same_figures_on_whichever_computer(self):
        score = self.scored()
        self.record(score, 'p1'); first = self.series()
        self.store.samples.clear(); self.record(score, 'p2')
        self.assertEqual(self.series(), first)
        self.assertFalse([labels for _, labels, _ in first if 'host' in labels])

    def test_a_score_that_ends_or_fails_sends_none_and_nor_does_an_old_walks(self):
        for stops_at, walk, reports, told in ((None, '', True, True), ('promote', '', True, False), ('sides', '', True, False), (None, 'old-walk', True, False), (None, '', False, False)):
            with self.subTest(stops_at=stops_at, walk=walk, reports=reports), tempfile.TemporaryDirectory() as home:
                exam, log, stand_in = os.path.join(home, 'exam'), os.path.join(home, 'calls'), os.path.join(home, 'bin', 'python3')
                for build in ('160', '159'): write(os.path.join(exam, 'readings' + ('-old-walk' if walk else ''), 'frozen', build, 'report.json'), '{}')
                write(stand_in, f'#!/bin/sh\necho "$*" >> "{log}"\n[ "$2" != "{stops_at}" ] || exit 143\nwhile [ $# -gt 1 ]; do [ "$1" != --out ] || mkdir -p "$2"; shift; done\n'); os.chmod(stand_in, 0o755)
                write(os.path.join(home, 'pages.json'), '{}')
                done = subprocess.run(['sh', os.path.join(os.path.dirname(HERE), 'production_exam.sh'), 'in-scope-score', os.path.join(home, 'pages.json'), os.path.join(home, 'out'), walk],
                                      capture_output=True, text=True, timeout=60, env={**os.environ, 'HOME': home, 'FROZEN_HOME': exam, 'EXAM': 'production-exam-4', 'DEV_LOOP_BUILDS': '160=1 159=1',
                                                                                      events.FOLDER: home if reports else '', 'PATH': f'{os.path.dirname(stand_in)}:{os.environ["PATH"]}'})
                self.assertEqual(done.returncode, 143 if stops_at else 0, done.stderr)
                calls = [line.split()[1:] for line in read(log).splitlines() if ' exam-figure ' in line]
                self.assertEqual(calls, [['exam-figure', os.path.join(exam, 'score'), 'production-exam-4']] if told else [])


if __name__ == '__main__': unittest.main()
