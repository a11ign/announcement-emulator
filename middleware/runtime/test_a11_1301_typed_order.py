"""A11-1301: with `--mask-typed`, what may repeat typed text is not written before the mask has heard what was typed, or it is written hidden (`typed_order.py`).

No browser: the connection `main.py` would pick is driven message by message over a stand-in socket, in the orders a browser and a busy host can give, and what it hands on goes through the real mask into a real
recording, as the main loop does it."""
import gzip, json, pathlib, queue, socket, subprocess, sys, tempfile, time, unittest
from unittest import mock

import cdp
import main
import typed_mask
import typed_order
from test_a11_1210_masked import finds
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
B = typed_mask.BULLET
SECRET, UNRELATED = 'hunter2', 'Welcome back'


class Socket:
    def __init__(self): self.sent = []
    def send(self, text): self.sent.append(json.loads(text))
    def close(self): pass


class NoBrowser:
    def connect(self, stopped): return None, None, None


def tree(said=f'Echo {SECRET}', url='http://a/form?step=1'):
    """A page that repeats what its password field was given: the field's own value is bullets, so the tree tells the mask nothing."""
    field = {'ix': 1, 'uid': 1, 'role': 'textField', 'htmlTag': 'input', 'inputType': 'password', 'state': {}, 'name': 'Pass word', 'value': B * 7}
    text = lambda ix, name: {'ix': ix, 'uid': ix, 'role': 'staticText', 'state': {}, 'name': name}
    root = {'ix': 0, 'uid': 0, 'role': 'rootWebArea', 'state': {}, 'name': 'Sign in', 'childrenIx': [1, 2, 3]}
    return {'kind': 'snap', 'seq': 1, 't': 1, 'page': 0, 'why': ['mutation'], 'url': url, 'title': 'Sign in', 'nodes': [root, field, text(2, said), text(3, UNRELATED)]}


def typed(value=SECRET): return {'e': 'typed', 'field': 1, 'value': value}


def key(char): return {'e': 'keydown', 'key': char, 'code': 'KeyA', 'at': {'editable': True}}


FOCUS = {'e': 'focusin', 'seq': 1, 'names': ['Pass word']}      # held while the browser is asked which element it is
LIVE = {'e': 'live', 'text': f'Echo {SECRET}'}


class Engine:
    """The connection, the mask and the recording of one run, one page (session `S1`) and, with `frame`, a frame of another site (`S2`)."""
    def __init__(self, test, frame=False, limit=None):
        self.inbox, self.mask = queue.Queue(), typed_mask.TypedMask()
        connection = typed_order.ordered(cdp.Cdp)
        if limit: connection.LIMIT = limit
        put = lambda kind: lambda body: self.inbox.put((kind, body, time.time()))
        with mock.patch.object(cdp.page_reader, 'PageReaders', lambda argv: None):
            self.cdp = connection(NoBrowser(), put('page'), put('snap'), on_heard=put('heard'), on_facts=put('facts'), mask_typed=True)
        self.cdp.on_scope = put('scope')      # as `ScopedCdp` keeps it
        self.cdp.thread.join(10)
        self.cdp.standing = False      # no tree is read: each is given by the case
        self.cdp.ws, self.cdp.generation = Socket(), 1
        self.cdp.target_of['S1'] = 'T1'
        if frame: self.cdp.frames['S2'] = {'page': 'S1', 'id': 'F', 'number': 1}
        folder = tempfile.TemporaryDirectory(); test.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name, 'run.jsonl.gz')
        self.recording = main.Recording(str(self.path))
        self.handed = []
        test.addCleanup(self.stop)

    def stop(self):
        self.cdp.stopped = True
        with self.cdp.wake: self.cdp.wake.notify_all()

    def hears(self, event, session='S1'):
        self.cdp._handle({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'executionContextId': 1, 'payload': json.dumps(event)}})

    def reads(self, snap):
        with self.cdp.wake: self.cdp.on_tree(snap)

    def questions(self, session=None):
        """The questions that wait for an answer, as (number, session): not those a `focusin` asks of its element."""
        return [(m['id'], m['sessionId']) for m in self.cdp.ws.sent if m['id'] in self.cdp.replies and m['params'] == {'expression': '0'} and session in (None, m['sessionId'])]

    def answer(self, session=None, **answer):
        for ident, _ in self.questions(session): self.cdp._handle({'id': ident, **(answer or {'result': {}})})

    def take(self, kind, body, arrived):
        for item_kind, item, at in self.mask.incoming(kind, body, arrived):
            self.handed.append(item)
            self.recording.step(item_kind, arrived=at, body=item)

    def main_loop(self):
        while not self.inbox.empty(): self.take(*self.inbox.get())

    def drain_ends(self): main.take_the_rest(self.inbox, self.take, self.cdp)

    def recorded(self):
        self.recording.close(); self.recording.join(10)
        return gzip.decompress(self.path.read_bytes()).decode()

    def trees(self): return [item for item in self.handed if 'nodes' in item]


class Case(unittest.TestCase):
    def assertNotRecorded(self, engine, secret=SECRET):
        recorded = engine.recorded()
        self.assertEqual(finds('recorded', recorded, {'SECRET': secret}), [])
        return recorded

    def assertTheRestStands(self, engine):
        """The order was a normal one: what was not typed is as the page had it."""
        self.assertIn(UNRELATED, [node['name'] for node in engine.trees()[-1]['nodes']])
        self.assertNotIn(typed_mask.ALL_HIDDEN, engine.trees()[-1])

    def assertAllHidden(self, engine, item):
        self.assertTrue(item[typed_mask.ALL_HIDDEN])
        self.assertEqual([r for r in engine.handed if r.get('where') == 'mask'], [])      # which would say that text may show


class TheOrdersThatLeaked(Case):
    def test_a_tree_read_while_a_focus_move_holds_what_was_typed_after_it(self):
        engine = Engine(self)
        engine.hears(FOCUS); engine.hears(typed()); engine.reads(tree()); engine.main_loop()
        engine.answer(); engine.main_loop()
        self.assertNotRecorded(engine); self.assertTheRestStands(engine)

    def test_a_tree_of_the_reader_s_connection_that_comes_before_what_was_typed(self):
        engine = Engine(self)
        engine.reads(tree()); engine.main_loop()
        engine.hears(typed()); engine.answer(); engine.main_loop()
        self.assertNotRecorded(engine); self.assertTheRestStands(engine)

    def test_a_frame_s_page_that_repeats_what_the_frame_has_not_told_yet(self):
        engine = Engine(self, frame=True)
        engine.hears(LIVE); engine.main_loop()
        engine.hears(typed(), 'S2'); engine.answer('S2'); engine.main_loop()
        self.assertNotRecorded(engine)
        self.assertEqual([item['text'] for item in engine.handed], [f'Echo {B * 7}'])

    def test_a_drain_that_gives_up_with_a_focus_move_still_held(self):
        engine = Engine(self)
        engine.hears(FOCUS); engine.hears(typed()); engine.reads(tree()); engine.drain_ends()
        self.assertNotRecorded(engine)
        self.assertAllHidden(engine, engine.trees()[0])

    def test_a_tree_read_between_two_keys(self):
        engine = Engine(self)
        for char in 'hun': engine.hears(key(char))
        engine.reads(tree('Echo hunte')); engine.main_loop()
        for char in 'te': engine.hears(key(char))
        engine.answer(); engine.main_loop()
        self.assertNotRecorded(engine, 'hunte'); self.assertTheRestStands(engine)


class InDoubt(Case):
    def test_a_session_that_errs(self):
        engine = Engine(self)
        engine.reads(tree()); engine.answer(error={'message': 'no'}); engine.main_loop()
        self.assertNotRecorded(engine)
        [told] = engine.trees()
        self.assertAllHidden(engine, told)
        self.assertEqual([(n['role'], n['name'], n['value'] if 'value' in n else None) for n in told['nodes']],
                         [('rootWebArea', B * 7, None), ('textField', B * 9, B * 7), ('staticText', B * 12, None), ('staticText', B * 12, None)])
        self.assertEqual((told['title'], told['why'], told['url']), (B * 7, ['mutation'], B * len('http://a/form?step=1')))

    def test_an_address_that_was_sent_keeps_the_part_before_its_query(self):
        engine = Engine(self)
        engine.reads(tree(said='x')); engine.answer()
        engine.reads({**tree(url='http://a/form?step=2'), 'seq': 2}); engine.answer(error={'message': 'no'}); engine.main_loop()
        self.assertEqual(engine.trees()[-1]['url'], 'http://a/form' + B * len('?step=2'))

    def test_an_address_of_a_tree_in_doubt_is_decided_again_once_what_was_typed_is_heard(self):
        engine, url = Engine(self), f'http://a/search/{SECRET}'
        engine.reads(tree(url=url)); engine.answer(error={'message': 'no'}); engine.main_loop()
        engine.hears(typed()); engine.main_loop()
        self.assertEqual(engine.mask.hidden({'url': url}), {'url': f'http://a/search/{B * 7}'})

    def test_a_page_that_closes_while_its_tree_waits(self):
        engine = Engine(self)
        engine.reads(tree())
        engine.cdp._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 'S1'}}); engine.main_loop()
        self.assertNotRecorded(engine)
        self.assertAllHidden(engine, engine.trees()[0])

    def test_a_session_that_never_answers(self):
        engine = Engine(self, frame=True, limit=0.1)
        engine.reads(tree()); engine.hears(LIVE)
        cdp_, deadline = engine.cdp, time.monotonic() + 10
        while cdp_.busy() and time.monotonic() < deadline: time.sleep(0.02)
        engine.main_loop()
        self.assertFalse(cdp_.busy())
        self.assertEqual(engine.questions(), [])      # nothing is left to wait for
        self.assertNotRecorded(engine)
        for item in engine.handed: self.assertAllHidden(engine, item)
        self.assertEqual(len(engine.handed), 2)

    def test_a_question_that_cannot_be_sent(self):
        engine = Engine(self)
        engine.cdp.ws.send = mock.Mock(side_effect=OSError)
        engine.reads(tree()); engine.main_loop()
        self.assertAllHidden(engine, engine.trees()[0])

    def test_an_event_that_still_waits_for_another_session_when_a_drain_gives_up(self):
        engine = Engine(self, frame=True)
        engine.hears(LIVE); engine.drain_ends()
        self.assertNotRecorded(engine)
        [event] = engine.handed
        self.assertEqual((event['text'], event['undelivered']), (B * 12, True))
        self.assertAllHidden(engine, event)


class WhatElseTheBrowserTells(Case):
    """A page whose address repeats what was typed in a frame of it, which has not been heard yet."""
    URL = f'http://a/search/{SECRET}'

    def told(self, tell):
        engine = Engine(self, frame=True)
        tell(engine.cdp); engine.main_loop()
        self.assertEqual(engine.handed, [])
        engine.hears(typed(), 'S2'); engine.answer(); engine.main_loop()
        [item] = engine.handed
        self.assertEqual(engine.mask.hidden({'url': self.URL}), {'url': f'http://a/search/{B * 7}'})      # and it was not decided before that
        return engine, item

    def test_page_facts_wait(self):
        engine, facts = self.told(lambda cdp_: cdp_.on_facts({'url': self.URL, 'page': 0}))
        self.assertEqual(facts['url'], f'http://a/search/{B * 7}')
        self.assertNotRecorded(engine)

    def test_what_became_of_a_page_waits_for_its_frames(self):
        _, body = self.told(lambda cdp_: cdp_.on_scope({'state': 'navigated', 'url': self.URL}))
        self.assertEqual(body['state'], 'navigated')

    def test_what_became_of_a_page_with_no_frame_is_told_at_once(self):
        engine = Engine(self)
        engine.cdp.on_scope({'state': 'watching', 'url': 'http://a/'})
        self.assertEqual((engine.questions(), engine.inbox.qsize()), ([], 1))

    def test_facts_and_scope_in_doubt_are_hidden(self):
        for tell in (lambda cdp_: cdp_.on_facts({'url': self.URL, 'page': 0}), lambda cdp_: cdp_.on_scope({'state': 'navigated', 'url': self.URL})):
            engine = Engine(self, frame=True)
            tell(engine.cdp); engine.answer(error={'message': 'no'}); engine.main_loop()
            [item] = engine.handed
            self.assertEqual(item['url'], B * len(self.URL))

    def test_a_run_with_no_page_facts_asked_for_has_none_to_hold(self):
        engine = Engine(self)
        engine.cdp.on_facts = None
        self.assertIsNone(engine.cdp.on_facts)

    def test_a_failed_read_goes_no_further_and_decides_nothing_of_its_address(self):
        mask = typed_mask.TypedMask()
        self.assertEqual(mask.incoming('failed', {'url': self.URL, 'page': 0, 'error': 'x'}, 1), [])
        self.assertEqual(mask.secrets.addresses, {})


class WhatWaits(Case):
    def test_a_tree_and_an_event_keep_the_browser_s_side_busy_until_they_are_handed_on(self):
        engine = Engine(self, frame=True)
        engine.reads(tree()); self.assertTrue(engine.cdp.busy())
        engine.answer('S1'); self.assertTrue(engine.cdp.busy())
        engine.answer('S2'); self.assertFalse(engine.cdp.busy())
        engine.hears(LIVE); self.assertTrue(engine.cdp.busy())
        engine.answer(); self.assertFalse(engine.cdp.busy())

    def test_trees_are_handed_on_in_the_order_they_were_read(self):
        engine = Engine(self)
        engine.reads(tree()); engine.reads({**tree(), 'seq': 2})
        first, second = engine.questions()
        engine.cdp._handle({'id': second[0], 'result': {}}); engine.main_loop()
        self.assertEqual(engine.handed, [])
        engine.cdp._handle({'id': first[0], 'result': {}}); engine.main_loop()
        self.assertEqual([t['seq'] for t in engine.trees()], [1, 2])

    def test_a_tree_of_a_run_with_no_session_left_is_handed_on_at_once(self):
        engine = Engine(self)
        del engine.cdp.target_of['S1']
        engine.reads(tree()); engine.main_loop()
        self.assertNotIn(typed_mask.ALL_HIDDEN, engine.trees()[0])

    def test_an_event_of_the_one_session_asks_nothing_and_of_two_asks_the_other(self):
        engine = Engine(self)
        engine.hears(LIVE); engine.main_loop()
        self.assertEqual((engine.questions(), len(engine.handed)), ([], 1))
        engine = Engine(self, frame=True)
        engine.hears(LIVE, 'S2')
        self.assertEqual([session for _, session in engine.questions()], ['S1'])

    def test_what_was_typed_and_a_page_s_close_wait_for_nothing(self):
        engine = Engine(self, frame=True)
        engine.hears(typed()); engine.cdp._tell_closed(0)
        self.assertEqual(engine.questions(), [])
        self.assertEqual([kind for kind, _, _ in list(engine.inbox.queue)], ['heard', 'page'])

    def test_a_focus_move_asks_the_other_session_once_its_element_is_known_and_goes_on_with_its_answer(self):
        engine = Engine(self, frame=True)
        engine.hears(FOCUS)
        self.assertEqual(engine.questions(), [])      # what the browser says of the element is made after this
        engine.cdp._release(engine.cdp.outbox[0]); engine.main_loop()
        self.assertEqual(([session for _, session in engine.questions()], engine.handed), (['S2'], []))
        engine.answer(); engine.main_loop()
        self.assertEqual([item['e'] for item in engine.handed], ['focusin'])

    def test_a_focus_move_still_unknown_when_a_drain_gives_up_is_hidden_where_there_is_another_session(self):
        engine = Engine(self, frame=True)
        engine.hears(FOCUS); engine.drain_ends()
        self.assertAllHidden(engine, engine.handed[0])

    def test_a_key_is_counted_once_and_a_focus_move_ends_a_run_where_it_was_made(self):
        engine = Engine(self)
        for event in (*map(key, 'user'), FOCUS, *map(key, 'next')): engine.hears(event)
        engine.main_loop()      # the keys after the focus move have been heard, and are still held behind it
        engine.cdp._release(engine.cdp.outbox[0]); engine.main_loop()
        self.assertEqual(engine.mask.secrets.texts, {'user', 'next'})
        self.assertEqual([item.get(typed_mask.HEARD) for item in engine.handed], [None] * 9)

    def test_a_field_that_cannot_be_read_is_still_said(self):
        engine = Engine(self)
        engine.hears({'e': 'typed', 'unread': True}); engine.main_loop()
        self.assertEqual([item['message'] for item in engine.handed], [typed_mask.UNREAD])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithoutTheOption(unittest.TestCase):
    def imported(self, *options):
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0)); port = free.getsockname()[1]
        done = subprocess.run([str(PYTHON), '-I', '-X', 'importtime', str(HERE / 'main.py'), '--cdp', str(port), *options], input='{"cmd": "quit"}\n', capture_output=True, text=True, timeout=90,
                              env={'EMU_DOWNLOADS': str(DOWNLOADS), 'PATH': '/usr/bin:/bin'})
        return [line.split('|')[-1].strip() for line in done.stderr.splitlines() if line.startswith('import time:')]

    def test_typed_order_is_loaded_with_the_option_alone(self):
        plain = self.imported()
        self.assertIn('cdp', plain)
        self.assertNotIn('typed_order', plain)
        self.assertIn('typed_order', self.imported('--mask-typed'))


if __name__ == '__main__': unittest.main()
