"""A11-871: nothing is kept of a page that has closed. cdp.py forgets what it holds of its sessions and tells the predictor `closed`; the predictor lets the page go at an idle moment, and tells then what `finish` would have told.

The browser's side is tried on a `Cdp` with no browser. The predictor's side is run through NVDA's source where it is installed, over pages made from the snapshot of `fixtures/a11-770/nav-buttons`."""
import json, os, pathlib, subprocess, sys, time, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cdp, page_reader
from test_cdp import reader
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))


class Readers:
    def __init__(self): self.dropped = []
    def drop(self, page): self.dropped.append(page)


def browser(*sessions):
    """A `Cdp` that has attached to one page for each session, `s1` to target `t1`, with what it is told in `told`."""
    c = reader(); c.told = []; c.on_event = c.told.append; c.page_readers = Readers(); c.stopped = False
    for session, target in sessions: attach(c, session, target)
    return c


def attach(c, session, target):
    c.target_of[session] = target; c.url_of[target] = 'http://x/'; c.installed.add(target)


def heard(c, session, **event):
    c._handle({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'executionContextId': 7, 'payload': json.dumps(event)}})


def detach(c, session): c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': session}})


def kinds(c): return [(e['e'], e['page']) for e in c.told]


class TheBrowsersSide(unittest.TestCase):
    def test_nothing_is_kept_of_the_sessions_of_a_page_that_has_closed(self):
        c = browser(('s1', 't1'), ('s2', 't2'))
        c.frames['f1'] = {'page': 's1', 'id': 'F', 'number': 1}
        for session in ('s1', 'f1', 's2'):
            for held in (c.wanted, c.hints, c.visited, c.contexts, c.heard_load, c.frame_count, c.focus_frame, c.facts_asked, c.held, c.calling, c.retried): held[session] = {'x'}
            c.loaded.add(session); c._post('Runtime.evaluate', {}, session)
        heard(c, 's1', e='focusin', seq=1)
        c.readers[(0, 't1')] = c.readers[(0, 't2')] = object()
        detach(c, 's1')
        for name in ('wanted', 'hints', 'visited', 'contexts', 'heard_load', 'frame_count', 'focus_frame', 'facts_asked', 'held', 'calling', 'retried', 'loaded', 'frames', 'target_of'):
            self.assertEqual({'s1', 'f1'} & set(getattr(c, name)), set(), name)
        self.assertEqual({slot['session'] for slot in c.replies.values()}, {'s2'})
        self.assertEqual((list(c.readers), c.page_readers.dropped, list(c.url_of), c.installed), ([(0, 't2')], [(0, 't1')], ['t2'], {'t2'}))

    def test_closed_is_told_once_after_the_focus_move_that_was_waiting(self):
        c = browser(('s1', 't1'))
        heard(c, 's1', e='focusin', seq=1)
        self.assertEqual(c.told, [])
        detach(c, 's1'); detach(c, 's1')
        self.assertEqual(kinds(c), [('focusin', 0), ('closed', 0)])

    def test_a_frame_and_a_page_with_no_number_give_no_closed(self):
        c = browser(('s1', 't1'))
        c.frames['f1'] = {'page': 's1', 'id': 'F', 'number': 1}
        detach(c, 'f1'); detach(c, 's1')
        self.assertEqual((c.told, c.page_numbers), ([], {}))

    def test_the_first_of_two_sessions_on_a_page_does_not_close_it(self):
        c = browser(('s1', 't1'), ('s2', 't1'))
        heard(c, 's1', e='keydown', key='a')
        detach(c, 's1')
        self.assertEqual((kinds(c), c.installed, list(c.url_of)), ([('keydown', 0)], {'t1'}, ['t1']))
        detach(c, 's2')
        self.assertEqual(kinds(c), [('keydown', 0), ('closed', 0)])

    def test_an_address_that_comes_back_late_is_dropped_when_the_target_is_destroyed(self):
        c = browser(('s1', 't1'))
        detach(c, 's1')
        c._handle({'method': 'Target.targetInfoChanged', 'params': {'targetInfo': {'type': 'page', 'targetId': 't1', 'url': 'http://x/'}}})
        c._handle({'method': 'Target.targetDestroyed', 'params': {'targetId': 't1'}})
        self.assertEqual(c.url_of, {})

    def test_a_page_closed_while_its_first_tree_was_read_is_told_closed_after_the_tree_is_handed_on(self):
        c = browser(('s1', 't1')); order = []
        c.on_tree = lambda snap: order.append('tree'); c.on_event = lambda event: order.append((event['e'], event['page']))
        def read(session, target, generation, cost):
            detach(c, session)
            return {'nodes': [{'uid': 1}, {'uid': 2}], 'url': 'http://x/'}
        c._read = read; c.on_facts = order.append; c.facts_asked = {}
        c._serve('s1', {'mutation'})
        self.assertEqual(order, ['tree', ('closed', 0)])
        self.assertEqual((c.facts_asked, c.replies, c.page_readers.dropped), ({}, {}, [(0, 't1'), (0, 't1')]))      # a reader taken as the page closed is dropped too, and nothing is asked of the page

    def test_a_reader_taken_for_a_page_as_it_closed_is_dropped_though_the_read_fails(self):
        c = browser(('s1', 't1'))
        def read(session, target, generation, cost):
            detach(c, session)
            c.readers[(0, 't1')] = object()      # taken after the detach dropped the page's
            raise RuntimeError('the page is gone')
        c._read = read
        c._serve('s1', {'mutation'})
        self.assertEqual((c.readers, c.page_readers.dropped), ({}, [(0, 't1'), (0, 't1')]))

    def test_an_ended_reader_process_does_not_keep_the_last_tree(self):
        process = page_reader.PageProcess([sys.executable, '-c', 'import sys; sys.stdin.read()'])
        process.nodes = [{'uid': 1}]
        process.end()
        for _ in range(500):
            if not process.nodes: break
            time.sleep(0.01)
        self.assertEqual(process.nodes, [])

    def test_a_browser_that_has_gone_closes_each_page_it_had(self):
        c = browser(); sockets = []
        class Gone:
            def send(self, text): pass
            def recv(self): raise ConnectionError('gone')
            def close(self): pass
        def connected():
            for session, target in (('s1', 't1'), ('s2', 't2'), ('s3', 't3')): attach(c, session, target)
            for session in ('s1', 's2'): heard(c, session, e='keydown', key='a')      # `s3` has no number
        c.generation = 0; c.page_readers = None; c.on_connect = connected
        c._connect = lambda: None if sockets else (sockets.append(Gone()) or sockets[0])
        c._run()
        self.assertEqual(kinds(c), [('keydown', 0), ('keydown', 1), ('closed', 0), ('closed', 1)])
        self.assertEqual((c.target_of, c.url_of, c.installed), ({}, {}, set()))


PAGES = """import copy, json, os, sys, time, weakref
sys.path.insert(0, '.')
from predictor import trees
from predictor.predictor import Predictor

FIXTURE = json.load(open(sys.argv[1]))
ROOT, LINK = FIXTURE['nodes'][0], next(n for n in FIXTURE['nodes'] if n['role'] == 'link')

def made(page, nodes, t):
    "A page of `nodes` links, each with a name of its own, the first of them focused."
    links = [dict(copy.deepcopy(LINK), ix=i, uid=i, depth=1, indexInParent=i - 1, childrenIx=[], name=f'Link {i} of page {page}', state={'focusable': True, 'linked': True, **({'focused': True} if i == 1 else {})}) for i in range(1, nodes + 1)]
    root = dict(copy.deepcopy(ROOT), childrenIx=list(range(1, nodes + 1)), name=f'Page {page}', docTitle=f'Page {page}')
    return {**{k: v for k, v in FIXTURE.items() if k != 'nodes'}, 'nodes': [root, *links], 'focusIx': 1, 'sel': None, 't': t, 'page': page, 'url': f'http://fixture.invalid/{page}', 'ms': 1}

def event(snap, t, e, **more):
    url = trees.address_of(snap)
    return {'e': e, 't': t, 'page': snap['page'], 'url': url, 'pageUrl': url, **more}

def move(snap, t, name=None):
    return event(snap, t, 'focusin', tag='a', id=None, role=None, names=[name or snap['nodes'][1]['name']], drawn='', inDialog=False)

def closed(page, t): return {'e': 'closed', 't': t, 'page': page}

def idle(predictor):
    later = time.time() + 10
    predictor.settle_events(later); predictor.settle_states(later); predictor.settle_events(later)
"""

HOLDS = PAGES + """
predictor = Predictor(lambda record: None, sweeps=False)
first, second = made(0, 5, 1000), made(1, 5, 1100)
for snap in (second, first):
    predictor.on_snapshot(snap); predictor.on_page_event(move(snap, snap['t'] + 10))
    predictor.on_page_event(event(snap, snap['t'] + 20, 'keydown', key='a', at={'editable': True}))
page, doc = weakref.ref(predictor.pages[0]), weakref.ref(predictor.doc)
def holds():
    return {'pages': list(predictor.pages), 'events': sorted({e['page'] for e in predictor.events}), 'typed': list(predictor.typed), 'moves': sorted({e['page'] for e in predictor.moves_heard}), 'doc': predictor.doc_page}
now = round(time.time() * 1000)
predictor.on_page_event(event(first, now, 'keydown', key='b'))
predictor.on_page_event(closed(0, now))
predictor.settle_events(now / 1000)
waiting = holds()
predictor.settle_events(now / 1000 + 10)      # the event has been answered; the state of the load is not yet over
state = holds()
predictor.settle_states(now / 1000 + 10); predictor.settle_events(now / 1000 + 10)
print(json.dumps({'waiting': waiting['pages'], 'state': state['pages'], 'after': holds(), 'freed': [page() is None, doc() is None], 'open': predictor.pages[1].last is not None and len(predictor.pages[1].trees) > 0}))
"""

SAME = PAGES + """
def run(closes):
    records = []
    predictor = Predictor(records.append, sweeps=False)
    def close(page, t):
        if closes: predictor.on_page_event(closed(page, t))
    told, late, lost, held = (made(n, 5, 1000 * (n + 1)) for n in range(4))
    dialog = {'open': [{'id': 1, 'role': 'dialog', 'name': 'Sign up', 'modal': True, 'focusInside': False, 'trigger': 'load'}], 'closed': []}
    predictor.on_snapshot(told); predictor.on_page_event(move(told, 1010)); predictor.on_page_event(event(told, 1020, 'observe', dialogs=[], errors=[], shared=dialog, frameDialogs=[])); close(0, 1030); idle(predictor)
    close(1, 2000); predictor.on_page_event(move(late, 2010)); predictor.on_snapshot(late); idle(predictor)      # a tree that is handed on after the close
    predictor.on_snapshot(lost); predictor.on_page_event(move(lost, 3010, 'No such element')); close(2, 3020); idle(predictor)
    predictor.on_page_event(move(held, 4010)); predictor.on_page_event(event(held, 4020, 'keydown', key='a')); close(3, 4030); idle(predictor)      # a page that is never read
    released = sorted(predictor.pages)
    totals = predictor.finish()
    for timed in ('speechMs', 'sweepMs'): totals.pop(timed)
    return released, sorted(json.dumps({k: v for k, v in r.items() if k != 'ms'}, sort_keys=True) for r in records), totals

with_closes, without = run(True), run(False)
print(json.dumps({'released': [with_closes[0], without[0]], 'records': [with_closes[1], without[1]], 'totals': [with_closes[2], without[2]]}))
"""

RELAUNCH = PAGES + """
records = []
predictor = Predictor(records.append, sweeps=False)
snap = made(0, 5, 1000)
predictor.on_snapshot(snap)
predictor.on_page_event(event(snap, 1010, 'observe', dialogs=[], errors=[], frameDialogs=[], shared={'open': [{'id': 1, 'role': 'dialog', 'name': 'Sign up', 'modal': True, 'focusInside': False, 'trigger': 'load'}], 'closed': []}))
predictor.restart()
print(json.dumps([e['name'] for r in records if r['kind'] == 'dialogs' for e in r['events']]))
"""

UNTOLD = PAGES + """
predictor = Predictor(lambda record: None, sweeps=False)
predictor.on_snapshot(made(0, 5, 1000)); predictor.on_page_event(closed(0, 1010))
def fails(page): raise RuntimeError('cannot be told')
predictor.tell_dialogs = fails
try: idle(predictor)
except RuntimeError: pass
print(json.dumps([list(predictor.pages), list(predictor.closed)]))
"""

MEMORY = PAGES + """
import sweeper

def resident():
    with open('/proc/self/statm') as f: return int(f.read().split()[1]) * os.sysconf('SC_PAGE_SIZE')

NODES, sweeping = int(sys.argv[2]), sweeper.Sweeper() if sys.argv[3] == 'sweeps' else None
predictor = Predictor(lambda record: None, sweeps=bool(sweeping), sweep_with=sweeping)
after = {}
try:
    for n in range(100):
        snap = made(n, NODES, 1000 * (n + 1))
        predictor.on_snapshot(snap); predictor.on_page_event(move(snap, snap['t'] + 10)); predictor.on_page_event(closed(n, snap['t'] + 20))
        del snap
        idle(predictor)
        while predictor.run_sweep() or predictor.sweeping: predictor.collect_sweeps(wait=True)
        after[n + 1] = resident()
finally:
    if sweeping: sweeping.close()
print(json.dumps({'ten': after[10], 'hundred': after[100], 'pages': len(predictor.pages), 'sweeps': len(predictor.stats['sweeps'])}))
"""


def run(script, *args):
    out = subprocess.run([str(PYTHON), '-I', '-c', script, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json'), *args], cwd=HERE, capture_output=True, text=True, timeout=300,
                         env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    if out.returncode: raise AssertionError(out.stderr[-2000:])
    return json.loads(out.stdout.splitlines()[-1])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ThePredictor(unittest.TestCase):
    def test_a_closed_page_is_let_go_once_nothing_more_can_be_told_of_it_and_an_open_one_is_kept(self):
        found = run(HOLDS)
        self.assertEqual((found['waiting'], found['state']), ([1, 0], [1, 0]))      # an event that still waits, and a state that is not over, each keep it
        self.assertEqual(found['after'], {'pages': [1], 'events': [], 'typed': [1], 'moves': [1], 'doc': None})
        self.assertEqual((found['freed'], found['open']), ([True, True], True))

    def test_the_same_is_told_with_the_closes_as_without_them(self):
        found = run(SAME)
        self.assertEqual(found['released'], [[], [0, 1, 2]])
        self.assertEqual(found['records'][0], found['records'][1])
        self.assertEqual(found['totals'][0], found['totals'][1])
        records = [json.loads(r) for r in found['records'][0]]
        self.assertLessEqual({'speech', 'dialogs', 'lost'}, {r['kind'] for r in records})
        self.assertLessEqual({'no-node', 'no-tree'}, {r['cause'] for r in records if r['kind'] == 'lost'})

    def test_the_dialogs_of_a_page_are_told_when_the_browser_is_launched_again(self):
        self.assertEqual(run(RELAUNCH), ['Sign up'])

    def test_a_page_whose_last_records_cannot_be_told_is_let_go_all_the_same(self):
        self.assertEqual(run(UNTOLD), [[], []])

    def assert_no_growth(self, nodes, sweeps):
        found = run(MEMORY, str(nodes), sweeps)
        self.assertEqual(found['pages'], 0)
        self.assertEqual(found['sweeps'], 100 if sweeps == 'sweeps' else 0)
        self.assertLessEqual(found['hundred'], found['ten'] * 1.1, f'{found["ten"] / 1e6:.1f} MB after 10 pages, {found["hundred"] / 1e6:.1f} MB after 100')

    @unittest.skipUnless(os.path.exists('/proc/self/statm'), 'reads the resident size from /proc')
    def test_memory_after_100_pages_is_within_a_tenth_of_memory_after_10(self): self.assert_no_growth(300, 'none')

    @unittest.skipUnless(os.path.exists('/proc/self/statm'), 'reads the resident size from /proc')
    def test_memory_does_not_grow_with_the_sweeper_either(self): self.assert_no_growth(25, 'sweeps')


if __name__ == '__main__': unittest.main()
