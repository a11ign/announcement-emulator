"""What the runtime hears from the test's browser: the keys the test presses and the changes the page makes, as the page reports them, and the accessibility tree, read through the browser's DevTools port.

The middleware adds `--remote-debugging-port` beside Playwright's pipe, and this connects to it, attaches to every page (the contexts a suite opens with `browser.newContext()` included) and installs a listener that reports
each trusted `keydown`, each `focusin`, each live region that changed and a note that something did, for the tree to be read again after (`Cdp`, incremental.py, axtree.py). The page itself sees every focus move and every key, which a tree
that is read after the fact does not: a test that presses Tab three times in ten milliseconds leaves one tree update for the three. Nothing is sent to a page but that listener, and, for each `focusin`, questions that change nothing:
which DOM node the element is and what the browser calls it, and the small part of its tree that holds the element, which a menu shown only while it has the focus has no other tree to be read from (`Resolution`, focus_tree.py).

Each page's tree is read and converted in a process of its own (page_reader.py, A11-613), so that a very large page does not hold back the events and trees of the others; what the page says is heard here.
"""
import datetime, json, math, os, re, sys, threading, time

import page_reader
from devtools import Devtools
from frame_listening import FrameListening
from page_script import PAGE_FACTS_JS
from tab_hold import TabHolds
from asked_page import AskedPage
from page_clock import real_time
from predictor.clock import is_time      # what the predictor orders events by
from resolution import Resolution
from visited_links import VisitedLinks

# How far a page's `Date.now()` may be from the runtime's receipt of its event and still be the real clock. The delivery of the binding call takes tens of milliseconds, and a page that is busy, or a runtime that is reading a
# tree or sweeping, takes seconds over a burst of them: at 1000 the first Tabs of a walk of 18176 were dated by their receipt, later than the page's own time that the Tabs after them kept, and the predictor told them in the
# wrong order (A11-761, `order, stops`: 13 and 9 units that were a miss in one of two readings of one code). A clock that a test has moved (`page.clock`) is hours or years from the real one, never seconds.
PAGE_CLOCK_TOLERANCE_MS = 10_000


def stamp_time(event, received_ms):
    """The time of a page's event, as a number of milliseconds on the runtime's clock (A11-619, A11-655). The page makes it: the listener runs in the page, with the page's own `Date.now` and `JSON.stringify`, and a page that patches either sends a `t`
    that is not a number: cornell.edu gives `Date.now` an old shim, `function () { return new Date(); }`, and `JSON.stringify` writes the Date as `"2026-12-15T14:50:17.867Z"`. One such time among the numbers of the others made the
    predictor's sort of its events raise, for every event after it. A number is kept; a string that reads as a finite number, or as a date with its zone, becomes that many milliseconds; anything else is dated by when the
    runtime received it, and says so (`clock: 'runtime'`), as a reader of the record may want to know.

    A time more than `PAGE_CLOCK_TOLERANCE_MS` from the receipt, either way, is the clock of a page that a test has moved (`page.clock`): every tree, page fact and test window is on the runtime's clock, so the event is dated by the
    receipt too, and says so. Within the tolerance the page's own time is kept."""
    t = event.get('t')
    if not is_time(t):
        t = read_time(t) if isinstance(t, str) else None
        if t is None: return {**event, 't': received_ms, 'clock': 'runtime'}
        event = {**event, 't': t}
    return event if abs(t - received_ms) <= PAGE_CLOCK_TOLERANCE_MS else {**event, 't': received_ms, 'clock': 'runtime'}


def read_time(text):
    """What a page's time `text` says, in milliseconds, or None: a number, or an ISO 8601 date with a zone (what `Date.prototype.toJSON` writes)."""
    try: number = float(text)
    except ValueError:
        try: moment = datetime.datetime.fromisoformat(text.strip())
        except ValueError: return None
        if not moment.tzinfo: return None      # a date without a zone is of no clock we know
        try: return round(moment.timestamp() * 1000)
        except (OverflowError, OSError, ValueError): return None      # a year the clock has no number for
    if not math.isfinite(number): return None
    return int(number) if number == int(number) else number
READ_AGAIN_REST = 0.5      # seconds before a read that failed while a walk held its page is made again (A11-1155)
READ_AGAIN_TIMES = 5      # reads made again for one question of a walk: a page that cannot be read is not read for the walk's whole time
LOAD_SAID_TWICE = 2.0      # seconds: a load that both this connection and a page's process say they heard is one load
RAW_LOG = os.environ.get('AE_RAW')      # a file to append the raw answers of each tree read to: how a DevTools fixture is made
CONVERSATION_LOG = os.environ.get('AE_CONVERSATION')      # a file to append one line to for each tree read: the commands it sent, what the browser answered, and the tree it made (middleware/runtime/fixtures/incremental)
PROFILE_LOG = os.environ.get('AE_PROFILE')      # a file to append one line to for each tree read: what it cost (the round trip to the browser, the conversion, the whole read) and how it was made (A11-229)


# The keys that give Chromium no user gesture: Escape and the modifiers (`keyboard_event_manager.cc:249-262/277-290`, the list in `keycode_converter.cc:451`, both builds)
NO_GESTURE_KEYS = frozenset(('Escape', 'Accel', 'Alt', 'AltGraph', 'CapsLock', 'Control', 'Fn', 'FnLock', 'Hyper', 'Meta', 'NumLock', 'ScrollLock', 'Shift', 'Super', 'Symbol', 'SymbolLock'))


def gives_gesture(event):
    """Whether what the listener tells of gave the page a user gesture: a key other than those, or a press."""
    return event.get('e') == 'activated' or (event.get('e') == 'keydown' and event.get('key') not in NO_GESTURE_KEYS)


def browser_build(version):
    """The Chromium build a browser names in `Browser.getVersion`'s `product`, or `/json/version`'s `Browser` ('HeadlessChrome/156.0.8078.4', 'Chrome/156.0.8078.4', 'Edg/155.0.4283.1'), or None when it names none."""
    found = re.search(r'/(\d+\.\d+\.\d+\.\d+)\b', version or '')
    return found.group(1) if found else None



CHANGES_EVERY_MS = 250      # `Cdp.stand`
IN_PAGE_TIME = {'Accessibility.queryAXTree'}      # answered once the tree is clean, which Chromium makes it with a drawn frame and 150 ms of the page's time after the last (inspector_accessibility_agent.cc:429, ax_object_cache_impl.cc:3601)

class Cdp(FrameListening, TabHolds, AskedPage, Devtools):
    """Calls `on_event(event)` for each trusted keydown and focusin in any page of the browser that `finder` connects to (`own_browser.OwnBrowser`, or `devtools.AtPort`). Reconnects when the browser is launched again (a Playwright worker is restarted).

    It is also where the trees come from (axtree.py, the only tree source): each note that a page changed makes it read the page's accessibility tree and
    DOM through the same port (incremental.py: whole, or from what changed when only the focus did), and `on_tree(snapshot)` is called with the node list the emulator reads. With `verify`, each incremental read is
    checked against one from scratch, and `on_verify(record)` is called where they differ. `on_connect()` is called each time the browser is reached (the first, and again after a launch),
    and `on_read_failed(body)` for each tree read that raised. With `on_facts`, each document's page is asked for PAGE_FACTS_JS after its first loaded tree is handed on, and `on_facts(body)` is called with the answer. Each event carries the number of its page, which is the one its trees carry (`page`).

    A page is read by a process of its own (`page_reader.PageReaders`). It is read here instead where no process can be had for it, and in a run that keeps what each read was given (AE_RAW, AE_CONVERSATION), which
    is written from this process; `reads['inProcess']` counts the trees read here."""
    on_facts = None      # until `__init__` says otherwise

    standing = True      # whether pages may be read now: not while a walk with the page's clock in its hand moves it (`stand`)
    changes_every = 0      # milliseconds of the page's time between two reads for nothing but changes: `CHANGES_EVERY_MS` while a walk holds the page's clock

    on_page_closed = None      # as a test that makes a `Cdp` without `__init__` has it
    def __init__(self, finder, on_event, on_tree, on_attach=lambda target, browser: None, on_connect=lambda: None, verify=False, on_verify=lambda body: None, on_read_failed=lambda body: None, on_facts=None, follow=False, on_followed=lambda record: None, on_hold_failed=lambda message: None, on_listening=None, on_page_closed=None, mask_typed=False):
        self.mask_typed = mask_typed      # the listener then says what a field holds as it is typed into (`typed`), for typed_mask.py alone
        self.follow, self.on_hold_failed, self.holds, self.handed_over, self.hold_count, self.holding = follow, on_hold_failed, {}, {}, 0, threading.Lock()
        self.finder, self.on_event, self.on_attach, self.on_tree, self.on_connect = finder, on_event, on_attach, on_tree, on_connect
        self.on_page_closed = on_page_closed      # told the number of a page that has closed, where a session asks (A11-1206)
        self.on_listening = on_listening      # told `(target, page number)` once a page's listener is in, where a session asks (A11-1206); a run does not, and its pages are numbered as they were
        self.verify, self.on_verify, self.on_read_failed = verify, on_verify, on_read_failed
        self.on_facts, self.facts_asked = on_facts, {}      # `facts_asked`: session -> the root of the document whose facts have been asked for
        self.on_followed = on_followed      # told a `focus-followed` record once a held Tab's move is seen (tab_hold.py)
        self.ws = None; self.browser = None; self.next_id = 0; self.stopped = False; self.installed = set(); self.lock = threading.Lock(); self.outbox = []; self.out = threading.Lock(); self.target_of = {}; self.url_of = {}
        self.replies = {}; self.wanted = {}; self.begun = {}; self.wake = threading.Condition(); self.seq = 0; self.page_numbers = {}; self.readers = {}; self.generation = 0; self.hints = {}; self.loaded = set(); self.visited = {}; self.contexts = {}; self.reading = {}; self.serving = set(); self.read_ended = {}; self.focus_answered = {}; self.tree_threads = {}; self.heard_load = {}; self.reads = {'full': 0, 'incremental': 0, 'verified': 0, 'differing': 0, 'failed': 0, 'inProcess': 0, 'fullMs': 0.0, 'incrementalMs': 0.0}
        self.ending = None
        self.visited_links = VisitedLinks()      # the links a normal profile would hold as visited (A11-1164); `visited` above is the elements the focus has been on
        self.held = {}      # a page's session -> the call whose walk it is read for alone (`ask_page`, A11-1155)
        self.calling = {}      # a page's session -> the call that the document now in it made: no other may hold the page
        self.retried = {}      # a page's session -> how many reads of the question out have been made again
        self.asked = 0; self.heard_answers = set()      # `_check_heard`: how many times a frame has been asked, and the numbers of the questions whose answers have come through `__ae`
        self.checking = set()      # (session, context) of each frame's document that is being asked, or was given up on
        self.frames = {}; self.frame_count = {}; self.focus_frame = {}      # frames: a frame's session -> {'page': the page's session, 'id': the frame's id, 'number': its number in the page}; frame_count: a page's session -> how many frames it has had; focus_frame: a page's session -> the session of the frame that has the focus
        self.page_readers = None if RAW_LOG or CONVERSATION_LOG else page_reader.PageReaders(page_reader.command(verify))
        self.thread = threading.Thread(target=self._run, daemon=True, name='cdp'); self.thread.start()
        self.trees = threading.Thread(target=self._trees, daemon=True, name='trees'); self.trees.start()

    def _connect(self):
        ws, product, address = self.finder.connect(lambda: self.stopped)
        if ws:
            self.browser = browser_build(product)      # the build that is running, which is not always the one Playwright's browsers.json names (a team's channel or executablePath)
            if self.page_readers: self.page_readers.browser = address      # before any page of it is attached, so before any reader is given one
        return ws

    def _run(self):
        while not self.stopped:
            self.ws = self._connect()
            if self.ws is None: return
            self.installed.clear(); self.target_of.clear(); self.url_of.clear(); self.frames.clear(); self.frame_count.clear(); self.focus_frame.clear(); self.visited_links.forget_all(); self.generation += 1
            if self.page_readers and self.generation > 1: self.page_readers.restart()      # the processes of the browser before are of no use
            with self.wake: self.wanted.clear(); self.held.clear(); self.calling.clear()      # the tree reader takes from them under this lock
            try:
                self.on_connect()
                self._ask_for_pages()
                while True: self._handle(json.loads(self.ws.recv()))
            except (ConnectionError, OSError): pass
            finally:
                self.ws.close(); self._abandon_replies()
                if not self.stopped: self._detach_all()      # the pages of a browser that has gone are closed ones, and are let go before it is reached again

    def _ask_for_pages(self):
        """What is asked of a browser that has just been reached: every page it has and will have."""
        # A page is held until its listener is in, so that a test that is quick still has its first tree read (everything but a page is let go at once, `_handle`)
        self._send('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True})
        self._send('Target.setDiscoverTargets', {'discover': True})

    def _handle(self, m):
        if 'id' in m: return self._answered(m)
        method = m.get('method')
        if method == 'Target.targetInfoChanged' and m['params']['targetInfo']['type'] == 'page': self.url_of[m['params']['targetInfo']['targetId']] = m['params']['targetInfo']['url']
        if method == 'Target.attachedToTarget' and m['params']['targetInfo']['type'] == 'iframe' and m.get('sessionId') in self.target_of: self._install_frame(m['params']['sessionId'], m['sessionId'], m['params']['targetInfo']['targetId'])      # a frame of another site, in a page that is read (the page's own session says so)
        elif method == 'Target.attachedToTarget' and m['params']['targetInfo']['type'] != 'page' and m['params'].get('waitingForDebugger'):
            self._send('Runtime.runIfWaitingForDebugger', {}, m['params']['sessionId'])      # a worker, a frame of no page that is read: not read here, and not to be kept waiting
        if method == 'Target.attachedToTarget' and m['params']['targetInfo']['type'] == 'page':
            info = m['params']['targetInfo']
            self.target_of[m['params']['sessionId']] = info['targetId']; self.url_of[info['targetId']] = info['url']
            if info['targetId'] not in self.installed: self.visited_links.attached(info['targetId'], info.get('browserContextId'), info.get('openerId'), info.get('openerFrameId'))
            self._install(m['params']['sessionId'], m['params']['targetInfo']['targetId'])
        elif method == 'Target.targetCreated' and m['params']['targetInfo']['type'] == 'page' and m['params']['targetInfo']['targetId'] not in self.installed:
            self._send('Target.attachToTarget', {'targetId': m['params']['targetInfo']['targetId'], 'flatten': True})
        elif method == 'Target.detachedFromTarget': self._detached(m['params'].get('sessionId'))
        elif method == 'Target.targetDestroyed': self._forget_target(m['params'].get('targetId'))      # a late `targetInfoChanged` can put the address back after the detach
        elif method in ('Runtime.executionContextCreated', 'Runtime.executionContextDestroyed', 'Runtime.executionContextsCleared'):
            self._track_context(m)
            if method == 'Runtime.executionContextsCleared' and m.get('sessionId') in self.target_of: self._new_document(m['sessionId'])      # the page's own document is gone, not a frame's
        elif method == 'Debugger.paused': self._paused(m.get('sessionId'), m['params'])
        elif method in ('Page.frameRequestedNavigation', 'Page.frameStartedNavigating', 'Page.frameNavigated', 'Page.navigatedWithinDocument', 'Page.frameDetached', 'Page.windowOpen'): self._navigated(m.get('sessionId'), method, m['params'])
        elif method == 'Page.frameStoppedLoading': self._loaded_frame(m.get('sessionId'), m['params']['frameId'])
        elif method == 'Page.javascriptDialogOpening' and m['params'].get('type') != 'beforeunload':      # a native alert, confirm or prompt: not in the DOM, so the page cannot tell of it. Not a `DialogEvent` (its role is a DOM one); a mark of its own (dialog_events.py)
            target = self.target_of.get(m.get('sessionId'))
            if target is not None: self._deliver({'e': 'native-dialog', 'type': m['params'].get('type'), 't': round(time.time() * 1000), 'pageUrl': self.url_of.get(target), 'url': self.url_of.get(target), 'page': self._page_number(self.generation, target)})
        elif method == 'Accessibility.nodesUpdated':      # a node the reader asked after has changed, whatever raised no event of the page's (a CSS rule, the browser's own state): read again, with what the browser says
            session = m.get('sessionId')
            with self.wake: self.hints.setdefault(session, []).append(m['params'].get('nodes') or [])
            self._want(session, 'nodesUpdated')
        elif method == 'Accessibility.loadComplete':
            session = m.get('sessionId')
            with self.wake: self.loaded.add(session); self.heard_load[session] = time.time()
            self._unhold(session)      # a new document is read whoever's walk was on the one before
            self._want(session, 'loadComplete')
        elif method == 'Runtime.bindingCalled' and m['params']['name'] == '__ae':
            try: event = json.loads(m['params']['payload'])
            except ValueError: return
            if event.get('e') == 'heard': self.heard_answers.add(event.get('n')); return      # an answer to `_check_heard`, not an event of the page's
            session = m.get('sessionId')
            if event.get('e') == 'tick': self._want(session, event.get('why', 'tick')); return      # a note for the tree reader, not an event for the predictor
            if event.get('e') == 'moved': self.saw_the_move(session, event.get('seen') is True); return      # nor this: what the listener saw of a held Tab's move (tab_hold.py)
            if gives_gesture(event): self._heard_gesture(session)
            if event.get('e') == 'activated': return      # a press that is no key: nothing to tell of and nothing to read for
            event = stamp_time(event, round(time.time() * 1000))      # before anything else is done with it: the page chose what `t` is
            frame = self.frames.get(session)      # told by the listener of a frame of another site: it is the page's event, from a frame
            target = self.target_of.get(frame['page'] if frame else session)
            if frame: event['inFrame'] = True
            self._note_focus(frame['page'] if frame else session, session if frame else None, event)
            event['pageUrl'] = self.url_of.get(target)      # the address of the page the frame is in: a frame's own address is not the page's
            if target is not None: event['page'] = self._page_number(self.generation, target)
            if event.get('held'): event['hold'] = self._new_hold(session, frame['number'] if frame else 0)
            if event.get('e') in ('reading', 'at-focus', 'typed'): self._deliver(event); return      # what the page holds at one of NVDA's moments (LISTENER), for a `focusin` before it: no change of the page's, so no tree is read for it
            if event.get('e') == 'asked-scrolled' and (event.get('more') or not (event.get('moved') or event.get('fresh'))): return self._deliver(event)      # nothing moved, or more scrolls follow: there is no tree to read for it
            if event.get('e') == 'asked-lists':
                with self.wake: self.calling[session] = event.get('id')
            if event.get('e') == 'focusin' and type(event.get('seq')) is int: self._resolve(session, m['params'].get('executionContextId'), event)      # told on, and the tree read, once the browser has said which DOM node it is
            elif event.get('e') == 'asked-scrolled': self._deliver(event, then=lambda: self._want(session, 'asked-scrolled'))      # a tree of a held page handed on ahead of this event would be nobody's, and no other would be read
            elif event.get('e') == 'asked-left': self._deliver(event)      # the test has stopped waiting: there is no tree to read
            else: self._deliver(event); self._want(session, event.get('e'))

    def _navigated(self, session, method, params):
        """What the browser says of a navigation in a page, or in a frame of another site, told to the account of the links followed (visited_links.py)."""
        frame = self.frames.get(session)
        page = self.target_of.get(frame['page'] if frame else session)
        if page is None: return
        known = self.visited_links.known_while_open()
        if method == 'Page.windowOpen': self.visited_links.opening(page, params['url'])
        elif method == 'Page.frameDetached':
            if params['reason'] == 'remove': self.visited_links.removed(params['frameId'])      # `swap`: it has moved to a process of its own
        elif method == 'Page.frameRequestedNavigation': self.visited_links.requested(page, params['frameId'], params['url'], params['reason'], params['disposition'], asker=frame and frame['id'])
        elif method == 'Page.frameStartedNavigating': self.visited_links.starting(params['frameId'], params['url'], params['loaderId'], params['navigationType'])
        elif method == 'Page.frameNavigated':
            question = self.visited_links.committed(page, params['frame'])
            if question: self._ask_referrer(session, params['frame']['id'], question)
        else:
            held = self.visited_links.moved_within(page, params['frameId'], params['url'])
            if held: self._ask_gesture(session, page, params['frameId'], held)
        learned = self.visited_links.pages_that_learned(known, but_for=page)
        for held_by, target in list(self.target_of.items()):
            if target in learned: self._want(held_by, 'visited')      # read again: the document that opened a tab has changed

    def _heard_gesture(self, session):
        """A key or a press that gives the page of `session` a user gesture (`gives_gesture`), heard ahead of whatever the page then did with it."""
        frame = self.frames.get(session)
        page = self.target_of.get(frame['page'] if frame else session)
        if page is not None: self.visited_links.acted(page)

    def _ask_gesture(self, session, page, frame_id, held):
        """Asks the page whether it has a user gesture, as the event arrives and without giving it one. No answer is taken as none. A driver's script gives one too (Playwright's `evaluate`), which no person did, so it
        counts only where a key or a press was heard before the call: the listener tells of each ahead of the call that it leads to, on the same connection."""
        person = self.visited_links.had_gesture(page)
        context = self._contexts_of(session).get(frame_id)
        where = {'contextId': context} if context is not None else {}
        def answered(message):
            if self.visited_links.gesture(held, person and message.get('result', {}).get('result', {}).get('value') is True): self._want(session, 'visited')      # read again: the open document has changed
        try: self._post('Runtime.evaluate', {'expression': 'navigator.userActivation.isActive', 'returnByValue': True, **where}, session, then=answered)
        except (RuntimeError, ConnectionError, OSError): pass

    def _ask_referrer(self, session, frame_id, question):
        """Asks the document that `frame_id` now holds who its referrer is, in a world made in that frame: the browser names the frame's own context only after the commit."""
        def answered(message):
            if self.visited_links.referred(question, message.get('result', {}).get('result', {}).get('value')): self._want(session, 'referrer')      # read again: a tree may have been marked before this
        def post(method, params, then):
            try: self._post(method, params, session, then=then)
            except (RuntimeError, ConnectionError, OSError): answered({})
        def made(message):
            context = message.get('result', {}).get('executionContextId')
            if context is None: return answered({})
            post('Runtime.evaluate', {'expression': 'document.referrer', 'returnByValue': True, 'contextId': context}, answered)
        post('Page.createIsolatedWorld', {'frameId': frame_id}, made)

    def _detached(self, gone):
        """A page or frame that is closed answers nothing more: what waits for it is told so, and nothing is kept of it. With the last session of a page the predictor is told that the page has closed (`closed`, once, and only of a
        page it has heard of: one with a number). A tree read in flight is let finish, as it may be the page's only one (`_serve`)."""
        frame = self.frames.pop(gone, None)
        if frame and self.focus_frame.get(frame['page']) == gone: self.focus_frame.pop(frame['page'], None)      # a frame that is gone holds the focus no more
        its_frames = [session for session, held in self.frames.items() if held['page'] == gone]
        with self.wake:      # with `_serve`, which numbers a page under this lock: one of the two tells of the close
            target = self.target_of.pop(gone, None)
            closed = target is not None and not self._attached(target)
            number = self.page_numbers.get((self.generation, target)) if closed else None
        self._drop_reader((self.generation, target))
        sessions = (gone, *its_frames)
        for session in sessions: self._fail_session(session)
        for session in sessions: self._forget_session(session)      # after what waited has been told: an answer that ends a `Resolution` asks for a tree again
        if closed: self._forget_target(target); self.visited_links.closed(target)
        if number is not None: self._tell_closed(number)

    def _detach_all(self):
        for session in list(self.target_of): self._detached(session)

    def _attached(self, target): return target in list(self.target_of.values())

    def _drop_reader(self, page):
        self.readers.pop(page, None)      # its uids are of no use to a page that is gone
        if self.page_readers: self.page_readers.drop(page)

    def _forget_session(self, session):
        with self.wake:
            for held in (self.wanted, self.begun, self.hints, self.visited, self.contexts, self.heard_load, self.read_ended, self.focus_answered, self.held, self.calling, self.retried): held.pop(session, None)
            self.loaded.discard(session)
        for held in (self.frames, self.frame_count, self.focus_frame, self.facts_asked): held.pop(session, None)

    def _forget_target(self, target):
        self.installed.discard(target); self.url_of.pop(target, None)

    def _tell_closed(self, number):
        self._deliver({'e': 'closed', 't': round(time.time() * 1000), 'page': number})
        if self.on_page_closed: self.on_page_closed(number)

    def _deliver(self, event, pending=False, then=None):
        """Hands an event to `on_event` in the order its page made them: one that waits for the browser's answer (a `focusin`, see `Resolution`) holds back the events after it of that page, so that a key typed after a focus move is heard after it, and those of no other. Returns the entry to `_release`. `then` is called once the event has been handed on."""
        entry = {'event': event, 'ready': not pending, 'then': then}
        with self.out: self.outbox.append(entry); self._flush()
        return entry

    def _release(self, entry):
        with self.out: entry['ready'] = True; self._flush()

    def _flush(self):
        waiting, at = set(), 0      # `waiting`: the pages that have an event held
        while at < len(self.outbox):
            page = self.outbox[at]['event'].get('page')
            if self.outbox[at]['ready'] and page not in waiting:
                entry = self.outbox.pop(at)
                self.on_event(entry['event'])
                if entry.get('then'): entry['then']()
            else: waiting.add(page); at += 1

    def busy(self):
        """Whether the browser's side still has something to give: an event that waits (for its own `Resolution`, or behind one), or a tree that is due or being read."""
        with self.out:
            if self.outbox: return True
        with self.wake: return any(map(self._due, self.wanted)) or bool(self.serving)

    def waits_for_page_time(self):
        """Whether all the browser's side still waits for is a question that is answered only as the page's time goes on, and an event is held for it: a walk with the page's clock in its hand has to move it (page_clock.py)."""
        with self.out:
            if not self.outbox: return False
        with self.lock: asked = [slot.get('method') for slot in self.replies.values()]
        with self.wake: reading = any(map(self._due, self.wanted)) or bool(self.serving)
        return bool(asked) and not reading and all(method in IN_PAGE_TIME for method in asked)

    def stand(self, standing, is_held=True):
        """Told by a walk that holds the page's clock (page_clock.py) whether the page's time stands. A read is begun only while it does: how far the page had got by a read begun in between is the computer's to say.
        And while the clock `is_held`, what only changes is read once in `CHANGES_EVERY_MS`: by the real clock the time a read takes gathers the changes of a page that never rests, and here a read takes none."""
        with self.wake: self.standing = standing; self.changes_every = CHANGES_EVERY_MS if is_held else 0; self.wake.notify_all()

    def _due(self, session):
        """Whether a read of the page is to be begun. A page held for a walk is read for the walk alone, after a scroll of it: any other tree is thrown away (predictor/asked.py `take_walk_tree`), and the walk
        would wait for that read to end before its own began (A11-1155). What else is wanted of it is kept, for the next read or the hold's end. Called under `wake`."""
        why = self.wanted.get(session)
        if why is None or not self.standing: return False
        if self.changes_every and why == {'mutation'} and round((time.time() - self.begun.get(session, 0)) * 1000) < self.changes_every: return False
        return session not in self.held or 'asked-scrolled' in why

    def _new_document(self, session):
        """The document that made a call is gone: what is in its place is read as any page is, whatever the walk goes on to ask."""
        with self.wake: self.calling.pop(session, None)
        self._unhold(session)

    def _unhold(self, session, ident=None):
        """Ends the hold of a page, of the call `ident` alone where one is named, and has what was kept read."""
        with self.wake:
            if ident is None or self.held.get(session) == ident: self.held.pop(session, None); self.wake.notify_all()

    def undelivered(self):
        """Takes the events that have not been handed on, as they are."""
        with self.out: held, self.outbox = self.outbox, []
        return [dict(entry['event']) for entry in held]

    def _page_number(self, generation, target):
        with self.wake: return self.page_numbers.setdefault((generation, target), len(self.page_numbers))

    def _resolve(self, session, context, event):
        """Tells on a `focusin` after asking the browser which element it is: see `Resolution`."""
        entry = self._deliver(event, pending=True); entry['session'] = session
        Resolution(self, session, event, entry).start(context)

    def _want(self, session, why):
        if not session: return
        if session in self.frames: session = self.frames[session]['page']      # what a frame says is for the tree of the page that holds it
        with self.wake: self.wanted.setdefault(session, set()).add(why); self.wake.notify_all()      # the page's reader may be at rest, and `_trees` waits on the same

    def _read(self, session, target, generation, cost=None):
        """The converted tree of one page, with what reading it cost put into `cost`: read by the page's own process, or here where it has none."""
        process = self._process_of(session, target, generation)
        if process:
            try: return self._read_apart(process, session, target, cost)
            except page_reader.Died as e:
                if self.stopped: raise RuntimeError(f'the run ended while the page was read: {e}')      # the process was ended by `stop`: not a read to make again here
                print(f'the reader process of a page is given up, and the page read in the runtime: {e}', file=sys.stderr)
                self.page_readers.give_up((generation, target))
        return self._read_here(session, target, generation, cost)

    def _process_of(self, session, target, generation):
        if not self.page_readers or session not in self.target_of: return None
        return self.page_readers.of((generation, target), target, lambda why: self._process_wants(session, why))

    def _process_wants(self, session, why):
        """What a page's process says: the page is to be read again. Of a load it says what this connection may not have heard (it did not ask for the page's tree, which the browser says a load of it for); the same load is not read twice."""
        if session not in self.target_of: return      # the page has been closed: nothing is kept of it
        if why == 'loadComplete':
            self._unhold(session)
            with self.wake:
                if time.time() - self.heard_load.get(session, 0) > LOAD_SAID_TWICE: self.loaded.add(session)
        self._want(session, why)

    def _read_apart(self, process, session, target, cost):
        _, visits, loaded = self._heard(session)      # the browser tells this connection of no node it has not been asked about: what it says of the page's nodes, the process hears itself
        self.reading[session] = process
        try: answer = process.read(visits, loaded)
        finally: self.reading.pop(session, None)
        self._account(target, answer, answer.tree)
        if cost is not None: cost.update(answer.cost)
        return answer.tree

    def _read_here(self, session, target, generation, cost):
        """The page's reader (incremental.py) is taken before the read: a page that is closed while it is read forgets its reader (`Target.detachedFromTarget`), and a tree made by a new one
        numbers every node again, which the predictor takes for a new document and speaks again."""
        import incremental
        reader = self.readers.get((generation, target)) or incremental.Reader(verify=self.verify, keep=self._keep if RAW_LOG else None)
        told = self._tell(reader, session)
        talk = []
        def ask(commands):
            answers = self.call_many(commands, session)
            if CONVERSATION_LOG and not reader.checking: talk.append([commands, answers])      # what `verify` asks for itself is not part of the read
            return answers
        contexts = self._contexts_of(session)
        self.reading[session] = reader
        try: converted = reader.read(ask, contexts.get)
        finally: self.reading.pop(session, None)
        self._account(target, reader, converted)
        with self.wake: self.reads['inProcess'] += 1
        if CONVERSATION_LOG: self._talk(target, reader, talk, contexts, converted, told)
        if session in self.target_of: self.readers.setdefault((generation, target), reader)      # a page that went while it was read leaves nothing behind
        if cost is not None: cost.update(reader.cost)
        return converted

    def wait_for_first_reads(self, limit=6.0):
        """Returns when no page is being read for the first time, but for those whose read began more than `limit` seconds ago: each is waited for by itself, so that a very large page does not end the wait for the page that came after it. The predictor's work (speech, sweeps) and the reading of a tree share one Python's lock: a page of twenty thousand
        nodes is read in 1.5 s alone and 4 s beside a sweep, which is longer than a test that walks it lasts, and a page that is closed before it has been read has no prediction at all."""
        while True:
            began = [r.urgent_since for r in list(self.reading.values())]      # each read once: its own thread clears it
            if not any(since is not None and real_time() - since <= limit for since in began): return
            time.sleep(0.02)

    def _tell(self, reader, session):
        """What the browser said of the page since its last read, given to the reader (and returned as it was said, for AE_CONVERSATION)."""
        hints, visits, loaded = self._heard(session)
        page_reader.tell(reader, hints, visits, loaded)
        return {'hints': hints, 'visits': visits, 'loaded': loaded}

    def _heard(self, session):
        """What the reader of the socket has put down of a page since its last read: the nodes said to have changed, the elements the focus has been on, and whether a document has loaded. It is told once."""
        with self.wake:
            hints = self.hints.pop(session, []); visits = self.visited.pop(session, ()); loaded = session in self.loaded; self.loaded.discard(session)
        return list(hints), sorted(visits), loaded

    def _account(self, target, reader, converted):
        """The counts of the run's reads (the run summary's `treeReads`), and a record where `verify` found the incremental tree differ from a read from scratch."""
        how = reader.cost.get('how')
        with self.wake:      # the reads of several pages count into the same totals
            self.reads[how] += 1; self.reads[how + 'Ms'] = round(self.reads[how + 'Ms'] + reader.cost.get('totalMs', 0), 1)
            if reader.mismatches: self.reads['differing'] += 1
            elif self.verify and how == 'incremental' and reader.cost.get('verified') == 'same': self.reads['verified'] += 1
        if reader.mismatches: self.on_verify({'ok': False, 'page': target, 'diff': reader.mismatches, 'ax': reader.ax_found, 'nodes': len(converted['nodes'])})

    def _keep(self, raw):
        """AE_RAW=<file>: what each read was given, whole, one line each (as AE_RECORD keeps what the runtime was told), for the fixtures `test_axtree.py` converts."""
        with self.out, open(RAW_LOG, 'a') as f: f.write(json.dumps(raw, separators=(',', ':')) + '\n')

    def _talk(self, target, reader, talk, contexts, converted, told):
        """AE_CONVERSATION=<file>: each read as it was had, for a test to have it again: what the browser said since the last read, the commands sent and the answers, and the tree made. Every read is kept, so that the reader's
        state is the same when they are played in order; `verified` says whether `verify` found an incremental read the same as one from scratch."""
        with self.out, open(CONVERSATION_LOG, 'a') as f:
            f.write(json.dumps({'page': target, 'how': reader.cost.get('how'), 'reason': reader.cost.get('reason'), 'verified': reader.cost.get('verified'), 'contexts': contexts, 'told': told, 'conversation': talk, 'tree': converted}, separators=(',', ':')) + '\n')

    def _profile(self, page, why, took, cost):
        """AE_PROFILE=<file>: one line for each tree read, with what it cost."""
        with self.out, open(PROFILE_LOG, 'a') as f: f.write(json.dumps({'at': round(time.time() * 1000), 'page': page, 'why': why, 'totalMs': round(took * 1000, 1), **cost}, separators=(',', ':')) + '\n')

    def _trees(self):
        """Gives each page that has changed, and has none, a reader of its own (`_page_trees`), so that the first tree of one page is not waited for behind a slow read of another."""
        while not self.stopped:
            with self.wake:
                unread = [session for session in self.wanted if session not in self.tree_threads and self._due(session)]
                if not unread: self.wake.wait(0.5)
                for session in unread:
                    self.tree_threads[session] = threading.Thread(target=self._page_trees, args=(session,), daemon=True, name='trees')
                    self.tree_threads[session].start()

    def _rest(self, session, seconds):
        """Waits `seconds` before the page is read again, but not where a walk of the live page has scrolled it: the walk and its test wait for that read, once for each scroll (A11-1127)."""
        with self.wake: self.wake.wait_for(lambda: self.stopped or 'asked-scrolled' in self.wanted.get(session, ()), seconds)

    def _page_trees(self, session):
        """Reads one page's tree until nothing more is wanted of it, one read at a time (its `incremental.Reader` holds what the last read left), and rests as long as a read took when that was more than a tenth of
        a second (so that reading is at most half the time of a busy page)."""
        try:
            while not self.stopped:
                with self.wake:
                    if not self._due(session): return
                    why = self.wanted.pop(session); self.begun[session] = time.time()
                    self.serving.add(session)
                try: took = self._serve(session, why)
                finally:
                    with self.wake:
                        self.serving.discard(session)      # after the tree has been handed on, so that `busy` holds until it has
                        if session in self.target_of: self.read_ended[session] = time.monotonic()      # what waits for this read's page counts from here (`Resolution`)
                if took > 0.1: self._rest(session, min(took, 0.5))      # a page that is slow to read is not read more than half the time; a quick one is read again at once, because a test that is quick is closed in a few tens of milliseconds
        finally:
            with self.wake: self.tree_threads.pop(session, None); self.wake.notify()      # what was wanted of it since is for another reader to take

    def _serve(self, session, why):
        """Reads one page's tree and hands it on. Returns how long the read took, or 0 where there is no tree to hand on."""
        target = self.target_of.get(session)
        if target is None: return 0
        generation = self.generation
        try: return self._read_and_hand_on(session, target, generation, why)
        finally:
            if not self._attached(target): self._drop_reader((generation, target))      # closed while it was read, however the read ended: a reader may have been taken for it since `_detached`

    def _read_and_hand_on(self, session, target, generation, why):
        started = time.time(); cost = {}; as_of = self.visited_links.as_of_now(target)
        try: converted = self._read_frame(session, self._read(session, target, generation, cost), cost)
        except (RuntimeError, TimeoutError, ConnectionError, OSError, ValueError) as e: return self._read_failed(generation, target, e, session, why)      # the page is gone, or navigating: the next note reads it again
        except Exception as e:      # a tree this cannot convert is one tree lost, and not the end of the trees
            import traceback; traceback.print_exc(); return self._read_failed(generation, target, e, session, why)
        if cost.get('unheard'): self._tell_failed(generation, target, cost['unheard'])      # the tree is handed on, with the flag's word where the page's was wanted
        if generation != self.generation: return 0
        if len(converted['nodes']) <= 1: return 0      # a document with nothing in it yet (the blank page a navigation starts from): its language, which the page has not set yet, would be taken for the page's
        converted = self.visited_links.marked(target, converted, as_of)
        took = time.time() - started
        with self.wake:      # numbered and handed on in one step: `Ordered` (main.py) starts from the first number it is given, and drops a lower one that comes after it
            unheard = (generation, target) not in self.page_numbers
            number = self._page_number(generation, target)
            closed = not self._attached(target)      # closed while it was read
            self.seq += 1
            self.on_tree({'kind': 'snap', 'seq': self.seq, 't': round(started * 1000), 'page': number, 'why': sorted(w for w in why if w), 'ms': round(took * 1000, 1), **converted})
        if PROFILE_LOG: self._profile(number, sorted(w for w in why if w), took, cost)
        if closed and unheard: self._tell_closed(number)      # `_detached` found no number to tell of
        if self.on_facts and not closed: self._ask_page_facts(session, converted, {'t': round(started * 1000), 'page': number, 'url': converted['url']})
        return took

    def _ask_page_facts(self, session, tree, of):
        """Asks a document's page for PAGE_FACTS_JS, once its first loaded tree has been handed on, and waits for nothing: the tree is not held up, and `on_facts` is called when the answer comes, with `of` (the
        tree's time, page and address). A page that does not answer is asked again after its next tree."""
        root = tree['nodes'][0]
        if not root.get('docLoaded', True) or self.facts_asked.get(session) == root['uid']: return
        self.facts_asked[session] = root['uid']
        def answered(message):
            found = message.get('result', {}).get('result', {}).get('value')
            if found is None: self.facts_asked.pop(session, None)
            else: self.on_facts({**found, **of})
        try: self._post('Runtime.evaluate', {'expression': PAGE_FACTS_JS, 'returnByValue': True}, session, then=answered)
        except (RuntimeError, ConnectionError, OSError): self.facts_asked.pop(session, None)

    def _read_failed(self, generation, target, error, session, why):
        self._tell_failed(generation, target, f'{type(error).__name__}: {error}')
        if 'asked-scrolled' in why: self._read_again(session)
        return 0

    def _tell_failed(self, generation, target, error):
        """What a read could not do, counted and told: the whole read, or a part of it (page_raw.py `unheard`)."""
        with self.wake: self.reads['failed'] += 1
        self.on_read_failed({'t': round(time.time() * 1000), 'page': self._page_number(generation, target), 'url': self.url_of.get(target), 'error': error})

    def _read_again(self, session):
        """A walk's read that failed is made again where the walk still holds the page: the page's next change, which would otherwise read it, is kept back by the hold (A11-1155)."""
        with self.wake:
            self.wake.wait_for(lambda: self.stopped or session not in self.held, READ_AGAIN_REST)
            if session not in self.held or session not in self.target_of or self.retried.get(session, 0) >= READ_AGAIN_TIMES: return
            self.retried[session] = self.retried.get(session, 0) + 1
            self._want(session, 'asked-scrolled')

    def stop(self):
        self.stopped = True
        with self.wake: self.wake.notify()
        self.ending = self.page_readers.close() if self.page_readers else None
        if self.ws: self.ws.close()

    def join(self):
        """Waits for what `stop` began: the reader processes ending."""
        if self.ending: self.ending.join()
