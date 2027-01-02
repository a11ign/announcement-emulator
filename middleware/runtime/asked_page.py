"""What the runtime says to the page of a test that called `readListsAsNvda` (lists-as-nvda.ts, A11-1127): where to scroll, or that the call is over.

The element is handed over as `tab_hold.py` hands one, but with nothing paused: it is put in a global of its own in its document's window, where the helper looks for it in each frame. The question itself goes to the
page's main window, which is where the helper waits."""
import json

from frame_tree import FRAME_BASE

HAND_ELEMENT = 'function (n) { (this.ownerDocument || this).defaultView.__aeScrollTarget = {n, element: this}; }'
TELL = '(message => { window.__aeAsked = message; window.__aeAskHear && window.__aeAskHear(message); })(%s)'
# in a name of its own: it would otherwise take the place of a question the helper has not read yet
TELL_AT_WORK = '(word => { window.__aeAtWork = word; window.__aeAskHear && window.__aeAskHear(word); })(%s)'


class AskedPage:
    """A part of `Cdp`."""
    def ask_page(self, number, message, backend_node_id=None):
        """Tells the page numbered `number` `message`, with the element of its DOM node `backend_node_id` handed over first. An element that cannot be had is not handed over, and the helper finds none.
        A question holds the page for its call's walk, where the document that made the call is still the page's, and `done` of that call ends the hold (cdp.py `_due`).
        A message of `readChanges` tells the page nothing: it says whether a read of the held page was begun for it (`_read_what_changed`)."""
        session = self._session_of(number)
        if session is None: return
        if message.get('readChanges'): return self._read_what_changed(session)
        if message.get('done'): self._unhold(session, message.get('id'))
        else:
            with self.wake:
                self.retried.pop(session, None)
                if self.calling.get(session) == message.get('id'): self.held[session] = message.get('id')
        def tell(_=None): self._say(session, TELL, message)
        if backend_node_id is None: return tell()
        frame_number, node = divmod(backend_node_id, FRAME_BASE)
        of = session if not frame_number else next((s for s, frame in list(self.frames.items()) if frame['page'] == session and frame['number'] == frame_number), None)
        if of is None: return tell()

        def resolved(answer):
            if 'error' in answer: return tell()
            self._post('Runtime.callFunctionOn', {'objectId': answer['result']['object']['objectId'], 'functionDeclaration': HAND_ELEMENT, 'arguments': [{'value': message.get('n')}]}, of, then=tell)

        try: self._post('DOM.resolveNode', {'backendNodeId': node}, of, then=resolved)
        except (OSError, ConnectionError): pass

    def _read_what_changed(self, session):
        """Begins a read of a page held for a walk where the page has told of a change since its last read (a timer's turn), which the hold would otherwise keep back (cdp.py `_due`). Whether one was begun."""
        with self.wake:
            if not self.wanted.get(session): return False
        self._want(session, 'asked-scrolled')      # the one reason a held page is read for
        return True

    def tell_at_work(self, number, word):
        """Tells the page that the runtime is still at its call, so that the helper waits on."""
        session = self._session_of(number)
        if session is not None: self._say(session, TELL_AT_WORK, word)

    def _say(self, session, expression, message):
        try: self._post('Runtime.evaluate', {'expression': expression % json.dumps(message)}, session)
        except (OSError, ConnectionError): pass      # the browser has gone, and the call with it

    def _session_of(self, number):
        with self.wake: target = next((target for (generation, target), n in self.page_numbers.items() if n == number and generation == self.generation), None)
        return next((session for session, held in list(self.target_of.items()) if held == target), None)
