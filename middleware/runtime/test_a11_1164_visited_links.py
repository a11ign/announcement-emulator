"""A11-1164: what is entered as visited, for which links, and how a tree is marked, from made-up browser events. No browser and no NVDA; test_a11_1164_live.py has both."""
import unittest

from predictor.trees import tree_signature
from resolution import Resolution
from test_cdp import reader
from visited_links import Account, VisitedLinks

SITE, OTHER = 'https://site.test', 'https://other.test'
PAGE, X = 'page', SITE + '/x'


def committed(links, address, frame=PAGE, page=PAGE, origin=SITE, **more):
    base, hash_, fragment = address.partition('#')
    links.committed(page, {'id': frame, 'url': base, 'securityOrigin': origin, **({'urlFragment': hash_ + fragment} if hash_ else {}), **more})


def clicked(links, address, frame=PAGE, page=PAGE, reason='anchorClick', ends_at=None, disposition='currentTab'):
    links.requested(page, frame, address, reason, disposition)
    links.starting(frame, address, 'L', 'differentDocument')
    committed(links, ends_at or address, frame, page)


def loaded(links, address, kind='differentDocument', **more):
    """A navigation the page did not ask for: a test's `goto`, a reload, back or forward."""
    links.starting(more.get('frame', PAGE), address, 'T', kind)
    committed(links, address, **more)


def started(context='c1'):
    links = VisitedLinks(); links.attached(PAGE, context)
    loaded(links, SITE + '/')
    return links


def node(depth, role, url=None, **state):
    return {'depth': depth, 'role': role, 'name': role, 'state': dict(state), **({'url': url} if url else {})}


def tree(*urls, address=SITE + '/'):
    return {'nodes': [node(0, 'rootWebArea', address), *(node(1, 'link', url) for url in urls)], 'url': address}


def mark(links, read, page=PAGE): return links.marked(page, read, links.as_of_now(page))


def visited(links, *urls, page=PAGE):
    """Which of `urls` the open document of `page` says are visited."""
    return [n['url'] for n in mark(links, tree(*urls), page)['nodes'][1:] if n['state'].get('visited')]


def next_document(links, *urls):
    loaded(links, SITE + '/next')
    return visited(links, *urls)


class WhatIsEntered(unittest.TestCase):
    def test_a_link_the_page_followed_is_visited_by_each_reason_it_may_have(self):
        for reason in ('anchorClick', 'scriptInitiated', 'reload', 'formSubmissionGet', 'metaTagRefresh'):
            links = started(); clicked(links, X, reason=reason); self.assertEqual(next_document(links, X), [X], reason)

    def test_an_address_the_test_opened_is_not(self):
        links = started(); loaded(links, X); loaded(links, X, 'reload'); loaded(links, X, 'historyDifferentDocument')
        self.assertEqual(next_document(links, X), [])

    def test_the_first_load_of_a_frame_is_not(self):
        links = started(); committed(links, SITE + '/inner', frame='inner')      # the blank document a frame starts from
        clicked(links, X, frame='inner', reason='initialFrameNavigation')
        self.assertEqual(next_document(links, X), [])

    def test_a_link_of_a_frame_is_entered_for_the_origin_of_the_frame(self):
        links = started(); committed(links, OTHER + '/inner', frame='inner', origin=OTHER)
        third = 'https://third.test/x'      # of neither site, so that the address's own link to itself says nothing here
        clicked(links, third, frame='inner')
        loaded(links, SITE + '/next'); committed(links, OTHER + '/inner', frame='inner', origin=OTHER)
        both = {'nodes': [node(0, 'rootWebArea', SITE + '/next'), node(1, 'link', third), node(1, 'iframe'), node(2, 'rootWebArea', OTHER + '/inner'), node(3, 'link', third), node(1, 'link', third)]}
        self.assertEqual([n['state'].get('visited', False) for n in mark(links, both)['nodes']], [False, False, False, False, True, False])

    def test_a_frame_the_runtime_heard_no_document_of_marks_nothing(self):
        links = started(); clicked(links, X)
        unknown = {'nodes': [node(0, 'rootWebArea', X), node(1, 'iframe'), node(2, 'rootWebArea', OTHER), node(3, 'link', X)]}
        self.assertEqual(mark(links, unknown)['nodes'][3]['state'], {})

    def test_an_address_is_also_a_link_of_its_own_site_to_itself(self):
        account = Account(); account.enter(OTHER + '/a', SITE, SITE)
        self.assertTrue(account.knows(OTHER + '/a', OTHER, OTHER, account.made))
        self.assertFalse(account.knows(OTHER + '/a', SITE, OTHER, account.made))
        self.assertFalse(account.knows(OTHER + '/a', OTHER, SITE, account.made))

    def test_only_what_a_history_holds_is_entered(self):
        for address, kept in ((X, True), ('http://site.test/', True), ('file:///tmp/a.html', True), ('about:blank', False), ('data:text/html,a', False), ('javascript:void(0)', False)):
            account = Account(); account.enter(address, SITE, SITE)
            self.assertEqual(account.knows(address, SITE, SITE, account.made), kept, address)

    def test_an_address_followed_again_later_is_still_known_to_the_documents_that_knew_it(self):
        links = started(); clicked(links, X); loaded(links, SITE + '/next')
        links.moved_within(PAGE, PAGE, X)
        self.assertEqual(visited(links, X), [X])

    def test_the_fragment_is_part_of_the_address(self):
        links = started(); clicked(links, X + '#a')
        self.assertEqual(next_document(links, X, X + '#a', X + '#b'), [X + '#a'])

    def test_both_ends_of_a_redirect_are_entered(self):
        links = started(); clicked(links, X, ends_at=SITE + '/y')
        self.assertEqual(next_document(links, X, SITE + '/y'), [X, SITE + '/y'])

    def test_a_navigation_that_does_not_commit_makes_no_entry(self):
        links = started(); links.requested(PAGE, PAGE, X, 'anchorClick', 'currentTab')      # a download
        self.assertEqual(visited(links, X), [])
        loaded(links, SITE + '/y')      # the test's goto takes its place
        self.assertEqual(next_document(links, X), [])

    def test_a_navigation_another_replaced_while_it_was_under_way_makes_no_entry(self):
        links = started(); links.requested(PAGE, PAGE, X, 'anchorClick', 'currentTab'); links.starting(PAGE, X, 'one', 'differentDocument')
        loaded(links, X)      # the test's goto of the same address
        self.assertEqual(next_document(links, X), [])

    def test_an_error_page_makes_no_entry(self):
        links = started(); links.requested(PAGE, PAGE, X, 'anchorClick', 'currentTab')
        committed(links, 'chrome-error://chromewebdata/', unreachableUrl=X)
        self.assertEqual(next_document(links, X), [])

    def test_a_link_opened_in_a_new_tab_is_told_by_the_tab_and_not_by_its_opener(self):
        links = started(); links.requested(PAGE, PAGE, X, 'anchorClick', 'newTab')
        loaded(links, X)
        self.assertEqual(next_document(links, X), [])

    def test_the_first_document_of_a_page_another_opened_is_entered_under_its_opener(self):
        for opener_frame in (PAGE, None):
            links = started(); links.opening(PAGE, X); links.attached('tab', 'c1', PAGE, opener_frame)
            committed(links, X, frame='tab', page='tab', origin=SITE)
            committed(links, SITE + '/y', frame='tab', page='tab')      # the tab's next: its own affair
            self.assertEqual(next_document(links, X, SITE + '/y'), [X], opener_frame)

    def test_a_page_the_test_opened_has_no_opener_and_enters_nothing(self):
        links = started(); links.attached('tab', 'c1')
        committed(links, X, frame='tab', page='tab')
        self.assertEqual(next_document(links, X), [])

    def test_a_redirect_in_a_new_tab_enters_what_was_clicked_too(self):
        links = started(); links.attached('tab', 'c1', PAGE, PAGE)
        links.starting('tab', X, 'L', 'differentDocument')
        committed(links, SITE + '/y', frame='tab', page='tab')
        self.assertEqual(next_document(links, X, SITE + '/y'), [X, SITE + '/y'])

    def test_a_blank_window_the_test_then_navigates_enters_nothing(self):
        for blank in ('', 'about:blank'):
            links = started(); links.opening(PAGE, blank); links.attached('tab', 'c1', PAGE, PAGE)
            loaded(links, X, frame='tab', page='tab')
            self.assertEqual(next_document(links, X), [], blank)

    def test_and_one_the_opener_s_script_navigates_does(self):
        links = started(); links.opening(PAGE, ''); links.attached('tab', 'c1', PAGE, PAGE)
        clicked(links, X, frame='tab', page='tab', reason='scriptInitiated')
        self.assertEqual(next_document(links, X), [X])

    def test_a_blank_window_is_the_next_page_only(self):
        links = started(); links.opening(PAGE, ''); links.attached('one', 'c1', PAGE); links.attached('two', 'c1', PAGE)
        committed(links, X, frame='two', page='two')
        self.assertEqual(next_document(links, X), [X])

    def test_a_frame_that_is_removed_is_forgotten(self):
        links = started(); committed(links, OTHER + '/inner', frame='inner', origin=OTHER); links.removed('inner')
        self.assertEqual(list(links.documents), [PAGE])

    def test_two_contexts_are_kept_apart_and_the_pages_of_one_share(self):
        links = started(); links.attached('same', 'c1'); links.attached('apart', 'c2'); clicked(links, X)
        for page, expected in (('same', [X]), ('apart', [])):
            committed(links, SITE + '/', frame=page, page=page)
            self.assertEqual(visited(links, X, page=page), expected, page)

    def test_a_lost_connection_forgets_everything(self):
        links = started(); clicked(links, X); links.forget_all()
        links.attached(PAGE, 'c1')
        self.assertEqual(next_document(links, X), [])


class WithinADocument(unittest.TestCase):
    def test_a_move_to_another_address_is_entered_and_the_open_document_does_not_change(self):
        links = started()
        self.assertIsNone(links.moved_within(PAGE, PAGE, X))
        self.assertEqual(visited(links, X), [])
        self.assertEqual(next_document(links, X), [X])

    def test_a_test_s_goto_to_a_fragment_is_not(self):
        links = started(); links.starting(PAGE, SITE + '/#a', 'T', 'sameDocument')
        self.assertIsNone(links.moved_within(PAGE, PAGE, SITE + '/#a'))
        self.assertEqual(next_document(links, SITE + '/#a'), [])
        loaded(links, SITE + '/'); links.moved_within(PAGE, PAGE, X)      # and the page's own move after it still is
        self.assertEqual(next_document(links, X), [X])

    def test_a_navigation_that_never_commits_does_not_hide_the_page_s_next_move(self):
        links = started(); links.starting(PAGE, SITE + '/no-content', 'T', 'differentDocument')
        links.moved_within(PAGE, PAGE, X)
        self.assertEqual(next_document(links, X), [X])

    def test_a_call_to_the_same_address_counts_at_once_with_a_gesture(self):
        links = started(); held = links.moved_within(PAGE, PAGE, SITE + '/'); links.gesture(held, True)
        self.assertEqual(next_document(links, SITE + '/'), [SITE + '/'])

    def test_the_entry_takes_the_place_of_the_call_not_of_the_answer(self):
        links = started(); held = links.moved_within(PAGE, PAGE, SITE + '/')
        loaded(links, SITE + '/next'); links.gesture(held, True)
        self.assertEqual(visited(links, SITE + '/'), [SITE + '/'])

    def test_without_a_gesture_it_counts_once_the_entry_is_loaded_again(self):
        for kind in ('reload', 'historyDifferentDocument'):
            links = started(); links.gesture(links.moved_within(PAGE, PAGE, SITE + '/'), False)
            loaded(links, SITE + '/')      # a goto is not that entry
            self.assertEqual(visited(links, SITE + '/'), [], kind)
            loaded(links, SITE + '/', kind)
            self.assertEqual(visited(links, SITE + '/'), [SITE + '/'], kind)

    def test_and_so_does_back_within_the_document(self):
        links = started(); links.moved_within(PAGE, PAGE, SITE + '/')
        links.starting(PAGE, SITE + '/', 'T', 'historySameDocument'); links.moved_within(PAGE, PAGE, SITE + '/')
        self.assertEqual(next_document(links, SITE + '/'), [SITE + '/'])

    def test_a_frame_with_no_document_makes_nothing(self):
        links = started()
        self.assertIsNone(links.moved_within(PAGE, 'unheard', X))
        self.assertEqual(next_document(links, X), [])


class TheMarks(unittest.TestCase):
    def test_a_navigation_that_commits_during_a_read_does_not_mark_the_tree_of_the_document_before(self):
        links = started(); as_of = links.as_of_now(PAGE)
        clicked(links, X)
        self.assertEqual(links.marked(PAGE, tree(X), as_of)['nodes'][1]['state'], {})

    def test_a_page_closed_during_a_read_still_has_its_marks(self):
        links = started(); clicked(links, X); as_of = links.as_of_now(PAGE); links.closed(PAGE)
        self.assertEqual(links.marked(PAGE, tree(X), as_of)['nodes'][1]['state'], {'visited': True})

    def test_the_readers_own_nodes_are_left_as_they_were(self):
        links = started(); clicked(links, X)
        read = tree(X); out = mark(links, read)
        self.assertEqual((read['nodes'][1]['state'], out['nodes'][1]['state']), ({}, {'visited': True}))

    def test_what_is_no_link_is_not_marked(self):
        links = started(); clicked(links, X)
        image = {'nodes': [node(0, 'rootWebArea', X), node(1, 'image', X)]}
        self.assertEqual(mark(links, image)['nodes'][1]['state'], {})

    def test_a_link_to_the_top_that_the_tree_leaves_out_is_marked(self):
        links = started(); clicked(links, X)
        out = mark(links, {**tree(), 'topLinks': [{'parentIx': 0, 'before': None, 'nodes': [node(1, 'link', X)]}]})
        self.assertEqual(out['topLinks'][0]['nodes'][0]['state'], {'visited': True})

    def test_a_focus_tree_is_marked_for_its_frame(self):
        links = started(); clicked(links, X)
        [marked] = links.marked_nodes(PAGE, None, [node(1, 'link', X)], links.as_of_now(PAGE))
        self.assertEqual(marked['state'], {'visited': True})
        self.assertEqual(links.marked_nodes(PAGE, 'unheard', [node(1, 'link', X)], links.as_of_now(PAGE))[0]['state'], {})

    def test_a_document_that_differs_only_in_a_visited_link_is_another_state_to_sweep(self):
        plain = tree(X); plain['focusIx'] = -1
        for i, n in enumerate(plain['nodes']): n.update(ix=i, childrenIx=[1] if not i else [])
        links = started(); clicked(links, X)
        self.assertNotEqual(tree_signature(mark(links, plain)), tree_signature(plain))


def told(method, session='s', **params): return {'method': method, 'sessionId': session, 'params': params}


class TheRuntimesConnection(unittest.TestCase):
    def setUp(self):
        self.c = reader(); self.c.installed = {PAGE}; self.c.target_of = {'s': PAGE}
        self.c.visited_links.attached(PAGE, 'c1')
        self.c._handle(told('Page.frameNavigated', frame={'id': PAGE, 'url': SITE + '/', 'securityOrigin': SITE}))

    def open_next(self):
        self.c._handle(told('Page.frameNavigated', frame={'id': PAGE, 'url': SITE + '/next', 'securityOrigin': SITE}))

    def test_the_browser_s_events_reach_the_account(self):
        self.c._handle(told('Page.frameRequestedNavigation', frameId=PAGE, url=X, reason='anchorClick', disposition='currentTab'))
        self.c._handle(told('Page.frameStartedNavigating', frameId=PAGE, url=X, loaderId='L', navigationType='differentDocument'))
        self.c._handle(told('Page.frameNavigated', frame={'id': PAGE, 'url': X, 'securityOrigin': SITE}))
        self.assertEqual(visited(self.c.visited_links, X), [X])

    def test_a_page_is_asked_for_its_gesture_in_the_frame_that_called_without_being_given_one(self):
        self.c.contexts = {'s': {PAGE: 7}}
        # A11-1223: the page's answer counts only after a key or a press. On 18535 `navigator.userActivation.isActive` was false untouched and true after one `evaluate` of a driver, which no person does
        # (`keyboard_event_manager.cc:249-262/277-290`, `user_activation_state.h:23`)
        self.c.visited_links.acted(PAGE)      # a key was heard
        for value, expected in ((False, []), (True, [SITE + '/'])):
            self.c._handle(told('Page.navigatedWithinDocument', frameId=PAGE, url=SITE + '/'))
            asked = self.c.ws.sent[-1]
            self.assertEqual((asked['method'], asked['params']), ('Runtime.evaluate', {'expression': 'navigator.userActivation.isActive', 'returnByValue': True, 'contextId': 7}))
            self.c._handle({'id': asked['id'], 'result': {'result': {'value': value}}})
            self.open_next()
            self.assertEqual(visited(self.c.visited_links, SITE + '/'), expected, value)

    def test_a_frame_of_another_site_is_heard_for_its_page(self):
        self.c.frames = {'f': {'page': 's', 'id': 'oopif', 'number': 1}}
        self.c._handle(told('Page.frameNavigated', 'f', frame={'id': 'oopif', 'url': OTHER + '/', 'securityOrigin': OTHER}))
        self.assertEqual(self.c.visited_links.documents['oopif'].page, PAGE)

    def test_a_tree_is_handed_on_marked_as_its_document_was_when_the_read_began(self):
        links = self.c.visited_links; clicked(links, X)
        read = {**tree(X, address=X), 'nodes': tree(X, address=X)['nodes'], 'focusIx': -1}
        handed = []; self.c.on_tree = handed.append; self.c.page_numbers = {}
        links.forget_all(); links.attached(PAGE, 'c1'); committed(links, SITE + '/')
        def during(*a): clicked(links, X); return read
        self.c._read = during
        self.c._serve('s', {'load'})
        self.assertEqual(handed[-1]['nodes'][1]['state'], {}, 'followed while the tree was being read')

    def test_a_focusin_keeps_the_document_it_arrived_in(self):
        links = self.c.visited_links
        resolution = Resolution(self.c, 's', {'e': 'focusin', 'seq': 1}, {'ready': False, 'event': {}}); resolution.wait_for = lambda seconds: None
        resolution.start(None)
        clicked(links, X)
        self.assertEqual(resolution.with_visited({'nodes': [node(1, 'link', X)]})['nodes'][0]['state'], {})

    def test_a_window_opened_blank_and_a_frame_removed_are_heard(self):
        self.c._handle(told('Page.windowOpen', url=''))
        self.assertEqual(self.c.visited_links.blank, {PAGE})
        self.c._handle(told('Page.frameNavigated', frame={'id': 'inner', 'url': OTHER + '/', 'securityOrigin': OTHER}))
        for reason, held in (('swap', True), ('remove', False)):
            self.c._handle(told('Page.frameDetached', frameId='inner', reason=reason))
            self.assertEqual('inner' in self.c.visited_links.documents, held, reason)

    def test_a_link_of_another_site_s_frame_that_loads_the_top_page_is_entered_for_the_frame(self):
        links = self.c.visited_links; third = 'https://third.test/x'
        self.c.frames = {'f': {'page': 's', 'id': 'oopif', 'number': 1}}
        self.c._handle(told('Page.frameNavigated', 'f', frame={'id': 'oopif', 'url': OTHER + '/', 'securityOrigin': OTHER}))
        self.c._handle(told('Page.frameRequestedNavigation', 'f', frameId=PAGE, url=third, reason='anchorClick', disposition='currentTab'))
        self.c._handle(told('Page.frameNavigated', frame={'id': PAGE, 'url': third, 'securityOrigin': 'https://third.test'}))
        self.assertTrue(links.accounts['c1'].knows(third, SITE, OTHER, links.accounts['c1'].made))

    def test_a_page_that_closes_leaves_its_entries_and_not_its_documents(self):
        self.c.page_numbers = {}; self.c.visited_links.moved_within(PAGE, PAGE, X); self.c._detached('s')
        links = self.c.visited_links
        self.assertEqual(links.documents, {})
        links.attached('two', 'c1'); committed(links, SITE + '/', frame='two', page='two')
        self.assertEqual(visited(links, X, page='two'), [X])

    def test_a_focus_tree_is_marked_as_the_document_of_the_focusin_has_it(self):
        links = self.c.visited_links; clicked(links, X)
        self.c.contexts = {'s': {'inner': 3, PAGE: 1}}
        committed(links, OTHER + '/', frame='inner', origin=OTHER)
        for context, expected in ((1, {'visited': True}), (3, {})):
            resolution = Resolution(self.c, 's', {}, {}); resolution.context = context; resolution.as_of = links.as_of_now(PAGE)
            self.assertEqual(resolution.with_visited({'nodes': [node(1, 'link', X)]})['nodes'][0]['state'], expected, context)


THIRD = 'https://third.test/x'      # of neither site, so that the address's own link to itself says nothing here


class AFrameInThePagesProcess(unittest.TestCase):
    """The browser names no asker for a frame of another origin that it keeps in the page's process (A11-1184): the document loaded is asked for its referrer."""
    def setUp(self):
        self.c = reader(); self.c.installed = {PAGE}; self.c.target_of = {'s': PAGE}; self.c.page_numbers = {}
        self.links = self.c.visited_links; self.links.attached(PAGE, 'c1')
        self.commit(SITE + '/', SITE)

    def commit(self, address, origin, frame=PAGE, **more):
        self.c._handle(told('Page.frameNavigated', frame={'id': frame, 'url': address, 'securityOrigin': origin, **more}))

    def framed(self, origin=OTHER): self.commit(origin + '/inner', origin, frame='inner')

    def follow(self, address=THIRD, frame=PAGE, session='s', **more):
        self.c._handle(told('Page.frameRequestedNavigation', session, frameId=frame, url=address, reason='anchorClick', disposition='currentTab'))
        before = len(self.c.ws.sent)
        self.commit(address, 'https://third.test', frame, **more)
        return self.c.ws.sent[before:]

    def answer(self, asked, **result): self.c._handle({'id': asked['id'], 'result': result})

    def world(self, sent):
        """The browser makes the world asked for; what is then asked in it."""
        self.answer(sent[0], executionContextId=9)
        return self.c.ws.sent[-1]

    def known(self, frame_origin, address=THIRD):
        account = self.links.accounts['c1']
        return account.knows(address, SITE, frame_origin, account.made)

    def entered_for(self, origin):
        self.assertEqual((self.known(SITE), self.known(OTHER)), (origin == SITE, origin == OTHER))

    def test_the_document_is_asked_in_its_own_frame(self):
        self.framed()
        sent = self.follow()
        self.assertEqual([(m['method'], m['params'], m['sessionId']) for m in sent], [('Page.createIsolatedWorld', {'frameId': PAGE}, 's')])
        asked = self.world(sent)
        self.assertEqual((asked['method'], asked['params']), ('Runtime.evaluate', {'expression': 'document.referrer', 'returnByValue': True, 'contextId': 9}))

    def test_a_referrer_of_the_frame_s_origin_enters_it_for_the_frame(self):
        self.framed()
        self.answer(self.world(self.follow()), result={'value': OTHER + '/'})
        self.entered_for(OTHER)

    def test_the_top_page_s_own_link_is_its_own_though_such_a_frame_is_there(self):
        self.framed()
        self.answer(self.world(self.follow()), result={'value': SITE + '/'})
        self.entered_for(SITE)

    def test_no_referrer_or_one_the_page_did_not_hold_leaves_the_origin_taken(self):
        for referrer in ('', 'https://elsewhere.test/'):
            self.setUp(); self.framed()
            self.answer(self.world(self.follow()), result={'value': referrer})
            self.entered_for(SITE)
            self.assertFalse(self.known('https://elsewhere.test'), referrer)

    def test_and_so_does_a_world_or_a_referrer_the_browser_does_not_give(self):
        self.framed()
        self.answer(self.follow()[0])
        self.entered_for(SITE)
        self.setUp(); self.framed()
        self.c._handle({'id': self.world(self.follow())['id'], 'error': {'message': 'gone'}})
        self.entered_for(SITE)

    def test_and_a_connection_that_takes_no_question(self):
        self.framed()
        def refused(message): raise ConnectionError('closed')
        self.c.ws.send = refused
        self.follow()
        self.entered_for(SITE)

    def test_a_page_that_closes_unanswered_leaves_the_origin_taken(self):
        self.framed(); self.follow()
        self.c._detached('s')
        self.entered_for(SITE)

    def test_an_answer_after_the_next_commit_does_not_count(self):
        self.framed()
        asked = self.world(self.follow())
        self.commit(SITE + '/next', SITE)
        self.entered_for(SITE)
        self.answer(asked, result={'value': OTHER + '/'})
        self.entered_for(SITE)

    def test_nor_for_the_question_the_next_commit_asks(self):
        self.framed()
        first = self.world(self.follow())
        self.follow(SITE + '/again')
        self.answer(first, result={'value': OTHER + '/'})
        account = self.links.accounts['c1']      # the second's top page is the one the first loaded
        self.assertFalse(account.knows(SITE + '/again', 'https://third.test', OTHER, account.made))

    def test_a_frame_that_is_removed_unanswered_leaves_the_origin_taken(self):
        self.framed(); self.follow(frame='inner')
        self.c._handle(told('Page.frameDetached', frameId='inner', reason='remove'))
        self.assertTrue(self.known(OTHER))      # the frame's own origin, taken for a link it follows itself

    def test_and_so_does_a_page_the_account_is_told_has_closed(self):
        self.framed(); self.follow()
        self.links.closed(PAGE)
        self.entered_for(SITE)

    def test_the_entry_takes_the_place_of_the_commit(self):
        self.framed()
        asked = self.world(self.follow())
        as_of = self.links.as_of_now(PAGE)      # the document that was loaded
        self.answer(asked, result={'value': OTHER + '/'})
        self.assertEqual(as_of[0][PAGE].upto, self.links.accounts['c1'].entries[THIRD, SITE, OTHER])

    def test_both_ends_of_a_redirect_are_entered_for_the_frame(self):
        self.framed()
        self.c._handle(told('Page.frameRequestedNavigation', frameId=PAGE, url=X, reason='anchorClick', disposition='currentTab'))
        before = len(self.c.ws.sent)
        self.commit(THIRD, 'https://third.test')
        self.answer(self.world(self.c.ws.sent[before:]), result={'value': OTHER + '/'})
        self.assertEqual((self.known(OTHER, X), self.known(OTHER)), (True, True))

    def test_a_page_with_no_document_of_another_origin_is_asked_nothing(self):
        self.framed(SITE)
        self.assertEqual(self.follow(), [])
        self.entered_for(SITE)

    def test_a_frame_of_another_page_does_not_count(self):
        self.links.attached('tab', 'c1'); committed(self.links, OTHER + '/', frame='tab', page='tab', origin=OTHER)
        self.assertEqual(self.follow(), [])

    def test_an_asker_the_session_names_is_kept(self):
        self.framed()
        self.c.frames = {'f': {'page': 's', 'id': 'oopif', 'number': 1}}
        self.c._handle(told('Page.frameNavigated', 'f', frame={'id': 'oopif', 'url': OTHER + '/', 'securityOrigin': OTHER}))
        self.assertEqual(self.follow(session='f'), [])
        self.entered_for(OTHER)

    def test_a_reload_is_asked_nothing_and_stays_the_frame_s_own(self):
        self.framed()      # after a reload the referrer is the reloaded document's own address: nothing to ask
        self.c._handle(told('Page.frameRequestedNavigation', frameId='inner', url=OTHER + '/inner', reason='reload', disposition='currentTab'))
        before = len(self.c.ws.sent)
        self.commit(OTHER + '/inner', OTHER, frame='inner')
        self.assertEqual(self.c.ws.sent[before:], [])
        self.assertTrue(self.known(OTHER, OTHER + '/inner'))

    def test_the_address_s_link_to_itself_does_not_wait_for_the_answer(self):
        self.framed(); self.follow()
        account = self.links.accounts['c1']
        self.assertTrue(account.knows(THIRD, 'https://third.test', 'https://third.test', self.links.documents[PAGE].upto))

    def test_the_page_is_read_again_where_the_answer_changes_the_origin(self):
        for referrer, wanted in ((OTHER + '/', {'s': {'referrer'}}), (SITE + '/', {}), ('', {})):
            self.setUp(); self.framed()
            self.answer(self.world(self.follow()), result={'value': referrer})
            self.assertEqual(self.c.wanted, wanted, referrer)

    def test_a_page_that_is_not_reached_is_asked_nothing(self):
        self.framed()
        self.assertEqual(self.follow(unreachableUrl=THIRD), [])


if __name__ == '__main__': unittest.main()
