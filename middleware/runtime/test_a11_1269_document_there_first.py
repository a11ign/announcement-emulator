"""A11-1269: a document that a page already holds when the runtime attaches is known, so what is followed from it is said as `visited`.

A load that committed before `Page.enable` took effect is told by no `Page.frameNavigated`: the runtime asks the browser which documents the page holds (`Page.getFrameTree`). The live test makes that order happen without a delay, by
loading the page before the runtime is started; the others are made-up browser messages."""
import contextlib, io, json, tempfile, unittest

import frame_listening
from devtools import BROWSER_GONE, PAGE_CLOSED
from test_a11_1110_typed import NODE, driven
from test_a11_1164_live import DRIVE, MEASURE, PAGES, RUNTIME, listed
from test_a11_1164_visited_links import OTHER, PAGE, SITE, X, clicked, next_document, visited
from test_cdp import reader
from test_replay import HAVE, PYTHON

HOME = SITE + '/'
CASES = {
    'key': [['already', 'key'], ['press', 'r'], MEASURE, ['goto', 'key'], MEASURE],
    'clicked': [['already', 'clicked'], MEASURE, ['click', 'a'], ['goto', 'clicked'], MEASURE],
}
EXPECTED = {'key': [True, True], 'clicked': [False, True]}


@unittest.skipUnless(HAVE and NODE, "needs node, the emulator's virtualenv and NVDA's source (setup.sh)")
class APageThatWasThereFirst(unittest.TestCase):
    def test_the_words_at_the_tab_stop_at_nvda_tab_and_in_the_links_list(self):
        with tempfile.TemporaryDirectory() as folder:
            got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(PAGES), folder, json.dumps(CASES))
        for name, expected in EXPECTED.items():
            with self.subTest(name):
                measured = got[name]['documents']
                self.assertEqual(len(measured), len(expected))
                for number, (document, visited_) in enumerate(zip(measured, expected)):
                    where = f'{name}, document {number}: {document["focus"]} {document["repeat"]} {listed(document["sweeps"])}'
                    self.assertEqual(document['errors'], [], where)
                    for said in (document['focus'], document['repeat'], listed(document['sweeps'])):
                        self.assertTrue(said, where)
                        self.assertEqual('visited' in json.dumps(said), visited_, where)


def frame(address, ident=PAGE, origin=SITE, *below):
    base, hash_, fragment = address.partition('#')
    return {'frame': {'id': ident, 'url': base, 'securityOrigin': origin, **({'urlFragment': hash_ + fragment} if hash_ else {})}, **({'childFrames': list(below)} if below else {})}


def attached(target=PAGE):
    c = reader(); c.browser = '161.0.8219.4'; c.on_attach = lambda target, browser: None; c._want = lambda session, why: None
    c.target_of = {'s': target}; c.visited_links.attached(target, 'c1')
    c._install('s', target)
    return c


def asked(c, session='s'): return [m for m in c.ws.sent if m['method'] == 'Page.getFrameTree' and m.get('sessionId') == session]


def answer(c, message, tree=None, error=None):
    c._handle({'id': message['id'], 'sessionId': message['sessionId'], **({'error': {'code': -32000, 'message': error}} if error else {'result': {'frameTree': tree}})})


def navigated(c, address, session='s'): c._handle({'method': 'Page.frameNavigated', 'sessionId': session, 'params': frame(address)})


class WhatIsAskedAtTheAttach(unittest.TestCase):
    def test_it_is_asked_once_the_page_s_navigations_are_told_and_before_the_listener_goes_in(self):
        sent = [m['method'] for m in attached().ws.sent]
        self.assertLess(sent.index('Page.enable'), sent.index('Page.getFrameTree'))
        self.assertLess(sent.index('Page.getFrameTree'), sent.index('Runtime.evaluate'))

    def test_a_history_call_after_a_key_makes_the_link_of_that_document_visited(self):
        c = attached(); links = c.visited_links
        answer(c, asked(c)[0], frame(HOME + '#a'))
        held = links.moved_within(PAGE, PAGE, HOME + '#a')
        self.assertTrue(links.gesture(held, True))
        self.assertEqual(visited(links, HOME + '#a'), [HOME + '#a'])

    def test_a_link_followed_from_it_is_visited(self):
        c = attached(); answer(c, asked(c)[0], frame(HOME))
        clicked(c.visited_links, X)
        self.assertEqual(next_document(c.visited_links, X), [X])

    def test_it_knows_what_was_entered_before_the_answer(self):
        c = attached(); links = c.visited_links
        links._account(PAGE).enter(X, SITE, SITE)
        answer(c, asked(c)[0], frame(HOME))
        self.assertEqual(visited(links, X), [X])

    def test_the_answer_makes_no_entry(self):
        c = attached(); answer(c, asked(c)[0], frame(HOME))
        self.assertEqual(c.visited_links._account(PAGE).entries, {})

    def test_a_document_that_was_heard_of_is_left_alone(self):
        c = attached(); navigated(c, X)
        answer(c, asked(c)[0], frame(HOME))
        self.assertEqual(c.visited_links.documents[PAGE].address, X)

    def test_a_blank_document_is_not_taken(self):
        for address in ('about:blank', ''):      # '': what Chromium answers for a popup or a frame of another site that is held
            c = attached(); answer(c, asked(c)[0], frame(address))
            self.assertEqual(c.visited_links.documents, {}, address)

    def test_a_frame_in_the_answer_is_known_at_any_depth(self):
        c = attached()
        answer(c, asked(c)[0], frame(HOME, PAGE, SITE, frame('about:blank', 'blank', SITE, frame(OTHER + '/in#x', 'inner', OTHER))))
        documents = c.visited_links.documents
        self.assertEqual(list(documents), [PAGE, 'inner'])
        self.assertEqual((documents['inner'].page, documents['inner'].address, documents['inner'].origin), (PAGE, OTHER + '/in#x', OTHER))

    def test_a_document_has_the_origin_the_browser_gives_it_not_that_of_its_address(self):
        c = attached(); answer(c, asked(c)[0], frame(HOME, PAGE, SITE, frame('about:srcdoc', 'inner', SITE)))
        self.assertEqual(c.visited_links.documents['inner'].origin, SITE)

    def test_the_frame_of_another_site_is_asked_and_held_for_its_page(self):
        c = attached(); c._install_frame('f', 's', 'oopif')
        answer(c, asked(c, 'f')[0], frame(OTHER + '/', 'oopif', OTHER))
        self.assertEqual(c.visited_links.documents['oopif'].page, PAGE)

    def test_an_opener_is_still_counted_at_the_first_commit(self):
        c = attached(); answer(c, asked(c)[0], frame(HOME))
        c.visited_links.attached('new', 'c1', PAGE)
        c.target_of['n'] = 'new'; c._install('n', 'new')
        answer(c, asked(c, 'n')[0], frame('about:blank', 'new'))
        c._handle({'method': 'Page.frameNavigated', 'sessionId': 'n', 'params': frame(X, 'new')})
        self.assertEqual(visited(c.visited_links, X, page='new'), [X])

    def test_the_documents_are_known_again_after_a_reconnect(self):
        c = attached(); answer(c, asked(c)[0], frame(HOME))
        c.installed.clear(); c.visited_links.forget_all(); c.visited_links.attached(PAGE, 'c1'); c.ws.sent.clear()
        c._install('s', PAGE)
        answer(c, asked(c)[0], frame(HOME))
        self.assertEqual(c.visited_links.documents[PAGE].address, HOME)


class AnErrorInPlaceOfTheAnswer(unittest.TestCase):
    def test_it_is_asked_again(self):
        c = attached(); answer(c, asked(c)[0], error='Inspected target navigated or closed')
        answer(c, asked(c)[-1], frame(HOME))
        self.assertIn(PAGE, c.visited_links.documents)

    def test_a_page_or_a_browser_that_has_gone_is_not_asked_again(self):
        for error in (PAGE_CLOSED, BROWSER_GONE):
            c = attached(); before = len(asked(c))
            answer(c, asked(c)[0], error=error)
            self.assertEqual(len(asked(c)), before, error)

    def test_it_is_given_up_after_a_few_tries_and_said_so(self):
        c = attached()
        said, answered = io.StringIO(), []
        with contextlib.redirect_stderr(said):
            for _ in range(frame_listening.LISTEN_TRIES):
                # `_check_frames` asks the same command, and its questions are left unanswered
                question = asked(c)[-1] if answered else asked(c)[0]
                answered.append(question['id']); answer(c, question, error='Inspected target navigated or closed')
        self.assertEqual(len(set(answered)), frame_listening.LISTEN_TRIES)
        self.assertEqual(len(asked(c)), frame_listening.LISTEN_TRIES + 1)
        self.assertIn('what is followed from it', said.getvalue())


if __name__ == '__main__': unittest.main()
