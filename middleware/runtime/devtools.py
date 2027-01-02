"""Commands to one browser over its DevTools port, the answers to them, and the script context the browser says each frame has: what the runtime's connection (cdp.py) and the connection of each page's
reader process (page_reader.py) share."""
import functools, json, threading, time, urllib.request

from wsclient import WebSocket

PAGE_CLOSED = 'the page was closed'
BROWSER_GONE = 'the browser went away'


class EndedSession(ConnectionError):
    """A command for a session of a connection that has ended, which was not sent: the browser has been reached again since."""


class AtPort:
    """Where `Cdp` finds its browser when it is told a port (the tests, the fixtures' recordings, agreement/deaf_loads.py): whatever listens there. The middleware never does this (own_browser.py)."""
    def __init__(self, port): self.port = port

    def connect(self, stopped):
        """(socket, what `/json/version` names the browser, its address) as soon as it answers; (None, None, None) once `stopped()`."""
        while not stopped():
            try:
                version = json.load(urllib.request.urlopen(f'http://127.0.0.1:{self.port}/json/version', timeout=1))
                address = version['webSocketDebuggerUrl']
                return WebSocket(address), version.get('Browser'), address
            except (OSError, ValueError, KeyError): time.sleep(0.02)      # Playwright makes its first page a few hundred ms after the browser starts; this is there before it
        return None, None, None


class Devtools:
    """One connection. Whoever extends it holds `ws`, `lock` and `next_id` (the commands are numbered as they are sent), `replies` (what waits for an answer), `wake` and `contexts` ({session: {frame: context}}), and
    reads the socket on one thread, which hands each answer to `_answered`.

    A session is of the connection it was made on. `ws` is replaced when the browser is reached again, while a thread may still hold a session of the connection before: such a command is not sent, and raises `EndedSession` (A11-1268)."""
    def _socket_for(self, session):
        """The socket a command of `session` goes out on: `ws`, unless the session was first spoken to on another one, which raises EndedSession. Called with `lock` held."""
        ws = self.ws
        if session and self._socket_of.setdefault(session, ws) is not ws: raise EndedSession(BROWSER_GONE)
        return ws

    @functools.cached_property
    def _socket_of(self):
        """{session: the socket it was first spoken to on}. Made on first use: whoever extends this does not set it up."""
        return {}

    def _send(self, method, params=None, session=None):
        with self.lock:
            ws = self._socket_for(session)
            self.next_id += 1
            message = {'id': self.next_id, 'method': method, 'params': params or {}}
            if session: message['sessionId'] = session
            ws.send(json.dumps(message))
            return self.next_id

    def _post(self, method, params, session, then=None):
        """Sends a command that is answered into a slot (`replies`), under the lock that numbers them; `then(message)` is called from the thread that reads the socket when the answer comes. Returns the command's number and its slot."""
        with self.lock:
            ws = self._socket_for(session)
            self.next_id += 1
            slot = {'event': threading.Event(), 'method': method, 'session': session, **({'then': then} if then else {})}; self.replies[self.next_id] = slot
            message = {'id': self.next_id, 'method': method, 'params': params or {}}
            if session: message['sessionId'] = session
            ws.send(json.dumps(message))
            return self.next_id, slot

    def call_many(self, commands, session=None, timeout=20):
        """Commands sent at once, and their answers in the order they were sent: one round trip to the browser and not one for each. Called by a thread other than the one that reads the socket, which hands the answers over."""
        slots = [(method, *self._post(method, params, session)) for method, params in commands]
        out = []
        for method, ident, slot in slots:
            if not slot['event'].wait(timeout): self.replies.pop(ident, None); raise TimeoutError(f'{method} did not answer in {timeout} s')
            if 'error' in slot['message']: raise RuntimeError(f'{method}: {slot["message"]["error"].get("message")}')
            out.append(slot['message']['result'])
        return out

    def _answered(self, message):
        slot = self.replies.pop(message['id'], None)
        if slot: self._complete(slot, message)

    @staticmethod
    def _complete(slot, message):
        slot['message'] = message; slot['event'].set()
        if slot.get('then'):
            try: slot['then'](message)
            except Exception: import traceback; traceback.print_exc()      # the reader of the socket must outlive what an answer is used for

    def _abandon_replies(self):
        """Told as soon as the browser is gone, and not when another comes: at the end of a run none does, and a read in flight would be waited for until its timeout."""
        gone = list(self.replies.values()); self.replies.clear()
        for slot in gone: self._complete(slot, {'error': {'message': BROWSER_GONE}})

    def _fail_session(self, session):
        """A page that is closed answers nothing more: what is waiting for it is told so."""
        for ident, slot in list(self.replies.items()):
            if slot.get('session') == session: self.replies.pop(ident, None); self._complete(slot, {'error': {'message': PAGE_CLOSED}})

    def _track_context(self, message):
        """The script context of each frame, for the probe of incremental.py, which is asked in it: kept from what the browser says of the contexts it makes and takes away. Other messages are not its business."""
        method = message.get('method'); session = message.get('sessionId')
        if method == 'Runtime.executionContextCreated':
            context = message['params']['context']; about = context.get('auxData') or {}
            if about.get('frameId') and about.get('isDefault'):
                with self.wake: self.contexts.setdefault(session, {})[about['frameId']] = context['id']
        elif method == 'Runtime.executionContextDestroyed':
            with self.wake:
                for held in self.contexts.values():
                    for frame, ident in list(held.items()):
                        if ident == message['params'].get('executionContextId'): del held[frame]
        elif method == 'Runtime.executionContextsCleared':
            with self.wake: self.contexts.pop(session, None)

    def _contexts_of(self, session):
        with self.wake: return dict(self.contexts.get(session, {}))      # the socket's reader changes them while a read is made: a read has a copy
