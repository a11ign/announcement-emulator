"""One page of a browser that was open before the runtime came, and nothing else in it (A11-1209).

`Cdp` asks its browser for every page. Here the browser is named by its exact WebSocket address, whose path carries an identifier it makes anew at each start, and the page by its target, and the browser is never
asked about any other: no `Target.setAutoAttach` or `Target.setDiscoverTargets` on the browser's connection, and on the page's own session auto-attach is for frames alone. What was put in the page is taken out
again when the runtime is told to end (`detach`). What the runtime's side hears of all this is `scope` messages (`on_scope`); they are no records."""
import json, socket, threading, time
from urllib.parse import urlsplit

import cdp
from devtools import BROWSER_GONE
from own_browser import ANSWER_LIMIT, ask
from wsclient import Refused, WebSocket

GONE_AFTER = 2.0       # seconds an address nobody listens on is tried: a browser that lives keeps its port
MUTE_AFTER = 30.0      # seconds an address that takes the connection and does not answer is tried
TRY_EVERY = 0.1
DETACH_LIMIT = 1.5     # seconds the detach has: the process is ended 2 s after its input is (main.py `END_WAIT`)
AFTER_STOP = 0.3       # seconds of DETACH_LIMIT kept for what follows the stop of the listeners
# Takes a listener that an earlier connection left in the page out before this one's goes in: with it in, the new one would not run (`__aeKeys`), and no tree would be read for it.
STOP_LEFT_OVER = 'window.__aeStop && window.__aeStop()'
# The same at a detach, with the binding's function, which the browser leaves in the document when the binding is removed
TAKE_OUT = 'window.__aeStop && window.__aeStop(); delete window.__ae;'

# Foresay's own launch flags, as a browser's command line holds them (launch.ts `browserArgs`, session/chromium.ts): only whether each is there ever leaves this module, as the command line can name a person's profile
SWITCHES = ('--force-renderer-accessibility', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding')
DISABLED_FEATURES = '--disable-blink-features='
WHITESPACE_ALT = 'AccessibilityWhitespaceOnlyAltIsEmpty'


def flags_in(command_line):
    """Which of Foresay's own flags `command_line` (`SystemInfo.getInfo`) has, by name. Of a switch given twice Chromium takes the last."""
    words = command_line.replace('"', ' ').split()
    found = [switch for switch in SWITCHES if switch in words]
    features = next((word[len(DISABLED_FEATURES):] for word in reversed(words) if word.startswith(DISABLED_FEATURES)), '')
    if WHITESPACE_ALT in features.split(','): found.append(DISABLED_FEATURES + WHITESPACE_ALT)
    return found


class Pinned:
    """Where `ScopedCdp` finds its browser: at this address and no other. `gone` once it is not there to be had."""
    def __init__(self, address): self.address, self.gone = address, False

    def connect(self, stopped):
        """(socket, the browser's `product`, its address), or (None, None, None) once `stopped()` or `gone`. A handshake that is refused says another browser has the port."""
        began = time.monotonic(); refused_since = None
        while not stopped():
            try: return (*self._open(), self.address)
            except Refused: break
            except ConnectionRefusedError:
                refused_since = refused_since or time.monotonic()
                if time.monotonic() - refused_since >= GONE_AFTER: break
            except (OSError, ValueError, KeyError):
                refused_since = None
                if time.monotonic() - began >= MUTE_AFTER: break
            time.sleep(TRY_EVERY)
        else: return None, None, None
        self.gone = True
        return None, None, None

    def _open(self):
        ws = WebSocket(self.address, timeout=ANSWER_LIMIT)
        try:
            ws.sock.settimeout(ANSWER_LIMIT)
            version = ask(ws, 0, 'Browser.getVersion')
            ws.sock.settimeout(None)
        except BaseException:
            ws.close()
            raise
        return ws, version.get('product')


class ScopedCdp(cdp.Cdp):
    """`Cdp` for the one page `target` of the browser at `address`. `leaving` is set once the runtime is to end: the detach begins then, on a thread of its own, whatever the main loop is doing.
    `on_scope(body)` is told what became of the page, and `on_left_behind()`, from the detach's thread, that a listener could not be taken out."""
    def __init__(self, address, target, *args, leaving, on_scope, on_left_behind, **kwargs):
        self.target, self.leaving, self.on_scope, self.on_left_behind = target, leaving, on_scope, on_left_behind
        self.page_session = None; self.installed_page = threading.Event(); self.detached = threading.Event()
        self.detaching = False; self.ended = False; self.put_in = False; self.flags = []; self.new_document_scripts = {}
        self.putting = threading.RLock()      # held while what the browser says is acted on, and while the detach begins: nothing is put in once it has
        super().__init__(Pinned(address), *args, **kwargs)
        threading.Thread(target=self._detach_when_leaving, daemon=True, name='detach').start()

    # -------------------------------------------------------------------------------------------- attaching

    def _connect(self):
        if self.ended: return None
        ws = super()._connect()
        if ws is None and self.finder.gone: self._end('browser-gone')
        return ws

    def _ask_for_pages(self):
        """The one page is asked after, checked and attached to, each answer leading to the next: this is the thread that reads them."""
        self.page_session = None; self.installed_page.clear(); self.new_document_scripts.clear()
        self._post('Target.getTargetInfo', {'targetId': self.target}, None, then=self._checked)

    def _checked(self, message):
        if (message.get('error') or {}).get('message') == BROWSER_GONE: return
        info = message.get('result', {}).get('targetInfo') or {}
        if info.get('targetId') != self.target or info.get('type') != 'page': return self._end('page-closed')
        self.url_of[self.target] = info['url']
        if self.generation > 1: self.on_scope({'state': 'reconnected', 'url': info['url']})      # ahead of anything read on this connection
        self._post('SystemInfo.getInfo', {}, None, then=self._attach_to_the_page)

    def _attach_to_the_page(self, message):
        if 'error' in message and message['error'].get('message') == BROWSER_GONE: return
        self.flags = flags_in(message.get('result', {}).get('commandLine', ''))
        first = not self.put_in
        self.put_in = True      # before `detaching` is looked at: a detach that begins now waits for what goes in
        if self.detaching and first: self.put_in = False; return      # nothing is in the page, and nothing is to go in
        self._post('Target.attachToTarget', {'targetId': self.target, 'flatten': True}, None, then=self._attach_answered)

    def _attach_answered(self, message):
        if 'error' in message and message['error'].get('message') != BROWSER_GONE: self._end('page-closed')

    def _install(self, session, target):
        if self.detaching and self.installed_page.is_set(): return
        if target in self.installed: return
        self.page_session = session
        self._post('Runtime.evaluate', {'expression': STOP_LEFT_OVER}, session)
        super()._install(session, target)
        self.installed_page.set()

    def _install_frame(self, session, page_session, frame_id):
        if self.detaching: return self._send('Runtime.runIfWaitingForDebugger', {}, session)      # the frame is let go as it is
        self._post('Runtime.evaluate', {'expression': STOP_LEFT_OVER}, session)
        super()._install_frame(session, page_session, frame_id)

    def _run_listener(self, session, *tries):
        """Not once the detach has begun: a run that is tried again, or a frame's cure, would put the listener back behind its stop."""
        if not self.detaching: super()._run_listener(session, *tries)

    def _cure(self, session, context, state):
        if not self.detaching: super()._cure(session, context, state)

    def _attach_frames(self, session):
        self._send('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True, 'filter': [{'type': 'iframe'}]}, session)

    def _for_new_documents(self, session):
        def added(message):
            identifier = message.get('result', {}).get('identifier')
            if identifier is not None: self.new_document_scripts[session] = identifier
        self._post('Page.addScriptToEvaluateOnNewDocument', {'source': self.listener}, session, then=added)

    def _tell_listening(self, session):
        """The first time on a connection that the listener is in the page, what a reader of its speech has to know of the page is told, ahead of its number."""
        if session != self.page_session: return
        tell = super()._tell_listening
        def answered(message):
            viewport = message.get('result', {}).get('cssLayoutViewport') or {}
            self.on_scope({'state': 'watching', 'url': self.url_of.get(self.target), 'width': viewport.get('clientWidth'), 'height': viewport.get('clientHeight'), 'build': self.browser, 'flags': self.flags})
            tell(session)
        self._post('Page.getLayoutMetrics', {}, session, then=answered)

    # -------------------------------------------------------------------------------------------- what is heard

    def _handle(self, message):
        with self.putting: self._heard_of_the_page(message)

    def _heard_of_the_page(self, message):
        method = message.get('method'); params = message.get('params') or {}; session = message.get('sessionId')
        if method == 'Target.attachedToTarget' and not self._wanted_target(params['targetInfo'], session): return self._let_go(params, session)
        if method == 'Target.detachedFromTarget' and params.get('sessionId') == self.page_session and not self.detaching:
            super()._handle(message)
            return self._page_detached()
        if session is not None and (session == self.page_session or session in self.frames):
            if method == 'Page.windowOpen': self.on_scope({'state': 'window-opened'})      # not watched, and its address is not told
        if session == self.page_session and session is not None: self._moved(method, params)
        super()._handle(message)

    def _wanted_target(self, info, parent):
        """The chosen page, attached to by name, or a frame of it."""
        if info['type'] == 'iframe': return parent is not None and parent == self.page_session
        return info['type'] == 'page' and info['targetId'] == self.target and parent is None

    def _let_go(self, params, parent):
        """A target of any other kind that is attached all the same is let run and detached, and nothing is put in it."""
        if params.get('waitingForDebugger'): self._send('Runtime.runIfWaitingForDebugger', {}, params['sessionId'])
        self._send('Target.detachFromTarget', {'sessionId': params['sessionId']}, parent)

    def _moved(self, method, params):
        """The page's address, which target events would tell and discovery is not asked for."""
        url = None
        if method == 'Page.frameNavigated' and not params['frame'].get('parentId'): url = params['frame']['url'] + params['frame'].get('urlFragment', '')
        elif method == 'Page.navigatedWithinDocument' and params.get('frameId') == self.target: url = params['url']
        if url is None or url == self.url_of.get(self.target): return
        self.url_of[self.target] = url
        self.on_scope({'state': 'navigated', 'url': url})

    def _page_detached(self):
        """The page's session has ended. A browser that is still there to answer says that the page closed; one that is going says nothing, and what became of it is found by reaching for it again."""
        def answered(message):
            if 'error' not in message: self._end('page-closed')
        try: self._post('Browser.getVersion', {}, None, then=answered)
        except (OSError, ConnectionError): pass

    def _end(self, state):
        """Nothing more is reached for."""
        if self.ended: return
        self.ended = True
        self.on_scope({'state': state})

    def _abandon_replies(self):
        self.page_session = None; self.installed_page.clear()
        super()._abandon_replies()

    def _tell_closed(self, number):
        if not self.detaching: super()._tell_closed(number)      # a page that is left is not a page that closed

    def _read_here(self, session, target, generation, cost):
        if self.detaching: raise RuntimeError('the page is being left')
        return super()._read_here(session, target, generation, cost)

    # -------------------------------------------------------------------------------------------- detaching

    def _detach_when_leaving(self):
        self.leaving.wait()
        with self.putting: self.detaching = True
        deadline = time.monotonic() + DETACH_LIMIT
        try: self._take_out(deadline)
        finally:
            self.stopped = True
            if self.ws: self.ws.close()
            self.detached.set()

    def _take_out(self, deadline):
        """The reader processes are told to end; in every frame the listener is stopped and its names deleted; then the script for new documents, the binding and the domains go, and the session."""
        self.stand(False)
        if self.page_readers: self.ending = self.page_readers.close()
        if not self.put_in or self.ended: return
        if not self.installed_page.wait(max(0, deadline - AFTER_STOP - time.monotonic())):
            if not self.ended: self._left_behind()
            return
        page = self.page_session
        try:
            if not self._stop_and_remove(page, deadline): self._left_behind()
            _, slot = self._post('Target.detachFromTarget', {'sessionId': page}, None)
            slot['event'].wait(max(0, deadline - time.monotonic()))
        except (OSError, ConnectionError): self._left_behind()

    def _sessions_of(self, page):
        return [page, *(session for session, held in list(self.frames.items()) if held['page'] == page)]

    def _stop_and_remove(self, page, deadline):
        """Whether every listener was stopped. It is stopped again once nothing puts it in any more: a document made meanwhile has it."""
        sessions = self._sessions_of(page)
        stopped = self._stop_listeners(sessions, deadline - AFTER_STOP)
        for session in sessions:
            if session in self.new_document_scripts: self._post('Page.removeScriptToEvaluateOnNewDocument', {'identifier': self.new_document_scripts[session]}, session)
            self._post('Runtime.removeBinding', {'name': '__ae'}, session)
        if stopped: stopped = self._stop_listeners(sessions, deadline - AFTER_STOP / 2)
        for session in sessions:
            for method in ('Accessibility.disable', 'Page.disable', 'Runtime.disable'): self._post(method, {}, session)
        return stopped

    def _left_behind(self):
        """Says that a listener could not be taken out, unless the browser that held it has gone."""
        address = urlsplit(self.finder.address)
        try: socket.create_connection((address.hostname, address.port), timeout=AFTER_STOP / 2).close()
        except ConnectionRefusedError: return
        except OSError: pass
        self.on_left_behind()

    @staticmethod
    def _stop_failed(answer):
        """Whether a frame that answered still has its listener: the browser went, or the stop itself threw. A frame that has gone took its listener with it."""
        return (answer.get('error') or {}).get('message') == BROWSER_GONE or 'exceptionDetails' in answer.get('result', {})

    def _stop_listeners(self, sessions, deadline):
        """Whether every frame of the page ran the stop in time. The first round is answered after what the browser had to say of the frames' contexts, which the second is run in."""
        def run(asked):
            slots = [self._post('Runtime.evaluate', {'expression': TAKE_OUT, **where}, session)[1] for session, where in asked]
            done = True
            for slot in slots:
                if not slot['event'].wait(max(0, deadline - time.monotonic())): done = False
                elif self._stop_failed(slot['message']): done = False
            return done
        if not run([(session, {}) for session in sessions]): return False
        return run([(session, {'contextId': context}) for session in sessions for context in self._contexts_of(session).values()])

    def stop(self):
        """Waits for the detach, which the end of the input may have begun well before this."""
        self.leaving.set()
        self.detached.wait(DETACH_LIMIT + AFTER_STOP)
        super().stop()
