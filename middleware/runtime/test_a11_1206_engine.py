"""A11-1206: the engine can serve a long session. `ready` names its protocol, a line it does not know gets an `error` record, the one profile folder of its browser can be named, and it can be drained any number of times
without telling anything twice or keeping what it has told. The predictor's side is run through NVDA's source where it is installed, over pages made from the snapshot of `fixtures/a11-770/nav-buttons`."""
import argparse, collections, glob, json, os, queue, subprocess, threading, unittest

import flags, main, own_browser
from test_a11_871_closed_page import PAGES, run
from test_flags import observe, speech
from test_own_browser import WithProfiles
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))


class TheCommandsOfStdin(unittest.TestCase):
    def test_a_command_the_engine_knows_is_taken_as_it_is(self):
        for command in ({'cmd': 'drain', 'id': 3}, {'cmd': 'quit'}):
            self.assertEqual(main.read_command(json.dumps(command) + '\n', 1.0), ('cmd', command))

    def test_any_other_line_is_an_error_record_and_not_an_exception(self):
        for line in ('{"cmd": "dance"}\n', 'not json\n', '[1]\n', '{}\n', '"drain"\n', '{"cmd": ["drain"]}\n'):
            kind, body = main.read_command(line, 2.5)
            self.assertEqual((kind, body['t'], body['where']), ('error', 2500, 'command'), line)
            self.assertIn(line.strip(), body['message'])

    def test_a_long_line_is_not_repeated_whole(self):
        self.assertLess(len(main.read_command('x' * 10000, 1.0)[1]['message']), 300)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheProtocol(unittest.TestCase):
    def test_ready_names_the_protocol_and_each_command_is_done_though_it_came_while_a_drain_waited(self):
        engine = subprocess.Popen([str(PYTHON), '-I', os.path.join(HERE, 'main.py'), '--no-sweeps'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                  env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        guard = threading.Timer(120, engine.kill); guard.start()
        try:
            ready = json.loads(engine.stdout.readline())
            engine.stdin.write('{"cmd": "dance"}\nnot json\n{"cmd": "drain", "id": 1}\n{"cmd": "drain", "id": 2}\n{"cmd": "quit"}\n'); engine.stdin.flush()
            told = [json.loads(line) for line in engine.stdout]      # to the end: the quit ends the engine, and its input is still open
            code = engine.wait(30)
        finally:
            guard.cancel(); engine.kill(); engine.wait(); engine.stdin.close(); engine.stdout.close()
        self.assertEqual((ready['type'], ready['protocol'], code), ('ready', 1, 0))
        self.assertEqual([m['rec']['where'] for m in told if m['type'] == 'record'], ['command', 'command'])
        self.assertEqual([m['id'] for m in told if m['type'] == 'drained'], [1, 2])


class TheOrderOfCommands(unittest.TestCase):
    def test_a_command_of_a_drain_s_wait_is_kept_and_only_a_quit_ends_the_wait(self):
        later = collections.deque()
        self.assertEqual([main.defer(later, 'cmd', {'cmd': cmd}, 1) for cmd in ('drain', 'quit')], [True, False])
        self.assertEqual([body['cmd'] for _, body, _ in later], ['drain', 'quit'])

    def test_what_waited_for_a_drain_is_done_before_what_came_after_it(self):
        inbox, later = queue.Queue(), collections.deque([('cmd', 'drain 2', 1)])
        inbox.put(('cmd', 'quit', 2))
        self.assertEqual([main.next_item(later, inbox)[1], main.next_item(later, inbox)[1]], ['drain 2', 'quit'])
        with self.assertRaises(queue.Empty): main.next_item(later, inbox, wait=0.001)


class TheNamedProfile(WithProfiles):
    def test_only_the_named_folder_is_read_whatever_its_name_and_its_browser_is_still_proven(self):
        mine, other = self.browser('mine'), self.browser('mine')      # the newer one would be found first by a listing
        named = self.profile(mine.port, mine.path, name='foresay-'); self.profile(other.port, other.path)
        self.finder = own_browser.OwnBrowser('mine', self.profiles, str(named))
        ws, _, address, _ = self.find()
        self.assertEqual((address, other.asked), (f'ws://127.0.0.1:{mine.port}{mine.path}', []))

    def test_a_browser_in_the_named_folder_without_the_mark_is_not_taken(self):
        theirs = self.browser('theirs')
        self.finder = own_browser.OwnBrowser('mine', self.profiles, str(self.profile(theirs.port, theirs.path, name='foresay-')))
        ws, _, _, said = self.find(within=0.5)
        self.assertIsNone(ws)
        self.assertEqual(theirs.asked, ['SystemInfo.getInfo'])
        self.assertIn('is not read', said)

    def test_the_command_line_gives_the_folder_to_the_finder(self):
        args = argparse.Namespace(browser_mark='mine', profiles=None, profile='/somewhere', cdp=0)
        self.assertEqual(main.browser_finder(args).profile, '/somewhere')


class TheFlagsOfALaterDrain(unittest.TestCase):
    def test_speech_already_judged_gets_no_flag_and_still_answers_a_dialog(self):
        judged = [speech(95, 'button', ['ROLE'], name=None, in_dialog=True)]
        self.assertEqual(flags.derive_flags([observe(100, 'dialog')], judged), [])
        self.assertEqual([f['flag'] for f in flags.derive_flags([observe(100, 'dialog')])], ['silent-dialog'])

    def test_what_may_still_answer_is_the_last_moment_of_each_page(self):
        span = flags.WINDOW_MS + flags.LAG_MS
        old, edge, new, other = speech(100, 'a', []), speech(101, 'b', []), speech(101 + span, 'c', []), speech(5, 'd', [], page=2)
        self.assertEqual(flags.still_heard([old, edge, new, other]), [edge, new, other])


TWICE = PAGES + """
records = []
predictor = Predictor(records.append, sweeps=False)
def told():
    new, records[:] = list(records), []
    return [r.get('flag') or r['kind'] for r in new]
def observed(snap, t, errors=()):
    return event(snap, t, 'observe', dialogs=[], errors=[{'tag': 'input', 'id': text, 'names': ['Email'], 'text': text} for text in errors], shared=None, frameDialogs=[])
snap = made(0, 3, 1000)
del snap['nodes'][1]['name']
predictor.on_snapshot(snap); predictor.on_page_event(move(snap, 1010, 'x')); predictor.on_page_event(observed(snap, 1020, ['Zebra missing']))
predictor.finish(); first = told()
predictor.finish(); second = told()
made_so_far = predictor.records_made()
heard = predictor.judged[-1]
predictor.on_page_event(observed(snap, heard['t'] + 5, [heard['text']]))
predictor.finish(); third = told()
print(json.dumps({'first': first, 'second': second, 'third': third, 'kept': len(predictor.records), 'made': made_so_far}))
"""

MANY = PAGES + """
records = []
predictor = Predictor(records.append, sweeps=False)
stays = made(1000, 3, 500)
predictor.on_snapshot(stays); predictor.on_page_event(move(stays, 510))
held, last = [], None
for n in range(200):
    snap = made(n, 3, 2000 * (n + 1))
    predictor.on_snapshot(snap); predictor.on_page_event(move(snap, snap['t'] + 10))
    if n % 2: idle(predictor)      # half are let go at an idle moment before the drain, half by the drain
    predictor.on_page_event(closed(n, snap['t'] + 20))
    if n % 4 < 2: idle(predictor)
    if n % 5 == 4:
        last = predictor.finish()
        held.append([len(predictor.records), len(predictor.judged), len(predictor.heard), len(predictor.pages), len(predictor.gone), len(predictor.driver.SPY.sequences)])
print(json.dumps({'held': held, 'heard': [h['page'] for h in last['heard']], 'spoke': sum(r['kind'] == 'speech' for r in records)}))
"""

AGAIN = PAGES + """
predictor = Predictor(lambda record: None, sweeps=False)
snap = made(0, 3, 1000)
predictor.on_snapshot(snap); predictor.on_page_event(move(snap, 1010))
other = made(5, 3, 2000)
predictor.on_snapshot(other); predictor.on_page_event(move(other, 2010))
predictor.restart()
snap = made(0, 3, 5000)
predictor.on_snapshot(snap); predictor.on_page_event(move(snap, 5010))
first = predictor.finish()
second = predictor.finish()
page = predictor.pages[0]
page.swept = {n: None for n in range(40)}
predictor.stats['sweeps'].append(7)
third = predictor.finish()
print(json.dumps({'heard': [[h['page'] for h in s['heard']] for s in (first, second)], 'swept': list(page.swept), 'sweepMs': [third['sweepMs'], predictor.finish()['sweepMs']]}))
"""

GOES_ON = PAGES + """
records = []
predictor = Predictor(records.append)
def told():
    new, records[:] = list(records), []
    return new
def observed(snap, t, open=(), frames=(), closed=()):
    shared = {'open': [{'id': n, 'role': 'dialog', 'name': 'Sign up', 'modal': True, 'focusInside': False, 'trigger': 'load'} for n in open], 'closed': [{'id': n, 'trigger': 'escape'} for n in closed]}
    return event(snap, t, 'observe', dialogs=[], errors=[], shared=shared, frameDialogs=[{'role': 'dialog', 'name': name, 'modal': True} for name in frames])
def dialogs(found): return [[e['event'] for e in r['events']] if r['kind'] == 'dialogs' else r['what'] for r in found if r['kind'] == 'dialogs' or r.get('what') == 'frame-dialog']
snap = made(0, 3, 1000)
predictor.on_snapshot(snap)
seen = []
for t, more in ((1010, {'open': [1], 'frames': ['Ad']}), (1020, {'open': [1], 'frames': ['Ad']}), (1030, {'closed': [1]})):
    predictor.on_page_event(observed(snap, t, **more)); predictor.finish(); seen.append(dialogs(told()))
def loads(found): return [len(r['lists']['links']) for r in found if r['kind'] == 'sweep' and r['trigger'] == 'load']
predictor.on_snapshot(made(1, 3, 2000)); predictor.finish(); before = loads(told())
predictor.on_snapshot(dict(made(1, 5, 9000), why=[])); idle(predictor)      # a change of the page, and no new document
while predictor.run_sweep(): pass
after = loads(told())
snap = made(2, 3, 20000)
predictor.on_snapshot(snap); predictor.finish(); told()
predictor.on_page_event(event(snap, 20500, 'alert', text='Saved ok')); predictor.finish()
said = [r['text'] for r in told() if r['kind'] == 'speech']
def alerts(snap, **named):
    for ix, name in named.items(): snap['nodes'][int(ix[1:])].update(role='alert', name=name)
    predictor.on_snapshot(snap); predictor.finish()
    return [r['text'] for r in told() if r['kind'] == 'speech' and r['cause'] == 'alert']
again = alerts(made(2, 3, 21000), n2='Disk full', n3='Saved ok')
later = alerts(made(2, 3, 22000), n1='Saved ok')
snap = made(3, 3, 30000)
predictor.on_snapshot(snap); predictor.finish(); told()
predictor.on_page_event(event(snap, 30500, 'alert', text='Saved ok')); predictor.finish(); told()
reloaded = made(3, 3, 30400)
reloaded['nodes'][0]['uid'] = 999
reloaded = alerts(reloaded, n3='Saved ok')
print(json.dumps({'dialogs': seen, 'loads': [before, after], 'said': said, 'again': again, 'later': later, 'reloaded': reloaded}))
"""

RECORDED = """import glob, json, os, sys
sys.path.insert(0, '.')
import replay
from predictor.predictor import Predictor

found = {}
finish = Predictor.finish
def twice(predictor):
    stats = finish(predictor)
    emit, again = predictor.emit_record, []
    predictor.emit_record = again.append
    finish(predictor)
    predictor.emit_record = emit
    found[path] = [r['kind'] for r in again]
    return stats
Predictor.finish = twice
here = os.getcwd()
for path in sorted(glob.glob(os.path.join(here, 'fixtures', '*.jsonl.gz'))):
    replay.replay(path, sweeps=False)
print(json.dumps(found))
"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class DrainedAgainAndAgain(unittest.TestCase):
    def test_a_flag_is_told_once_and_a_drain_with_nothing_new_gives_no_record(self):
        found = run(TWICE)
        self.assertLessEqual({'speech', 'focus-without-name', 'unheard-error'}, set(found['first']))
        self.assertEqual(found['second'], [])
        self.assertEqual(found['third'], ['observe'])      # the speech that an earlier drain judged still answers the error
        self.assertEqual((found['kept'], found['made']), (0, len(found['first'])))      # the history goes on numbering from what was let go

    def test_nothing_is_kept_of_200_pages_that_were_opened_and_closed(self):
        found = run(MANY)
        self.assertGreaterEqual(found['spoke'], 200)
        self.assertEqual(len(found['held']), 40)
        for records, judged, heard, pages, gone, sequences in found['held']:
            self.assertEqual((records, heard, pages, gone, sequences), (0, 1, 1, 0, 0))
            self.assertLessEqual(judged, 3)
        self.assertEqual(sorted(found['heard']), [195, 196, 197, 198, 199, 1000])      # each drain tells of the pages since the one before, and of the open one

    def test_a_number_in_use_again_is_not_forgotten_and_an_open_page_keeps_its_newest_walks(self):
        found = run(AGAIN)
        self.assertEqual([sorted(pages) for pages in found['heard']], [[0, 5], [0]])      # the browser launched again has a page 0 and no page 5
        self.assertEqual(found['swept'], list(range(24, 40)))
        self.assertEqual(found['sweepMs'], [[7], []])

    def test_the_document_goes_on_after_a_drain(self):
        found = run(GOES_ON)
        self.assertEqual(found['dialogs'], [[['dialogOpened'], 'frame-dialog'], [], [['dialogClosed']]])      # an open dialog is told once, and its close is not lost
        self.assertEqual(found['loads'], [[3], [5]])      # a load that the drain found unsettled is swept again as the page changes
        self.assertEqual(found['said'], ['Saved ok'])
        self.assertEqual([('Disk full' in text, 'Saved ok' in text) for text in found['again']], [(True, False)])      # the tree that shows the said alert does not say it again, and says another
        for spoken in (found['later'], found['reloaded']):      # the same words again later, or in a new document, are another alert
            self.assertEqual(['Saved ok' in text for text in spoken], [True])

    def test_a_second_drain_of_a_recorded_run_gives_no_record(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', RECORDED], cwd=HERE, capture_output=True, text=True, timeout=600, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        found = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual(len(found), len(glob.glob(os.path.join(HERE, 'fixtures', '*.jsonl.gz'))))
        self.assertEqual({name: kinds for name, kinds in found.items() if kinds}, {})


if __name__ == '__main__': unittest.main()
