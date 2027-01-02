"""With `--mask-typed`, what the browser's side tells is given to the mask only once the engine has heard what was typed before it was made (A11-1301). `main.py` puts this over the connection it picks; without the
option this module is not loaded.

The mask takes each thing with what it knows at that moment, and a recording's row is written then. So:
  * what was typed is learned when it is heard: a copy of each `typed`, `keydown` and `focusin` goes to `on_heard` at once, past the queue that a `focusin` holds while its element is asked for;
  * a tree, an event, a page's facts and a scope message wait until each session that can have heard of a key has answered one question. A binding call is told before the answer to a question asked after it on the
    same DevTools session, so by then all that was typed before has been heard. An event's own session is in order already, and is not asked, so a `focusin` asks the others once the browser has said what its element is;
  * where an answer cannot be had (the session errs or closes, or does not answer in `LIMIT`), the thing is marked `allHidden`, and the mask writes all its texts as bullets.

Lock order: `on_tree` is called with `wake` held, so the tree's path takes `ordering` under it and never `out`."""
import threading

import typed_mask
from resolution import Resolution

HEARD_FIRST = ('typed', 'keydown', 'focusin')      # the events the mask learns what was typed from


class Question:
    """One question to each of `sessions`. `then(heard)` is called once: True when all have answered, False when one errs or has not answered in time."""
    def __init__(self, connection, sessions, then):
        self.connection, self.sessions, self.then = connection, sessions, then
        self.lock = threading.Lock(); self.left = len(sessions); self.settled = False; self.asked = []
        self.timer = threading.Timer(connection.LIMIT, self.settle, (False,)); self.timer.daemon = True

    def send(self):
        self.timer.start()
        for session in self.sessions:
            try: ident, _ = self.connection._post('Runtime.evaluate', {'expression': '0'}, session, then=self.answer)
            except (OSError, ConnectionError, AttributeError): return self.settle(False)
            self.asked.append(ident)

    def answer(self, message):
        if 'error' in message: return self.settle(False)
        with self.lock:
            self.left -= 1
            if self.left: return
        self.settle(True)

    def settle(self, heard):
        with self.lock:
            if self.settled: return
            self.settled = True
        self.timer.cancel()
        for ident in self.asked: self.connection.replies.pop(ident, None)
        self.then(heard)


class TypedOrder:
    """A part of the connection (`cdp.Cdp`, `scoped.ScopedCdp`). `on_heard(event)` is given what the mask learns from, ahead of the event itself."""
    LIMIT = Resolution.LIMIT

    def __init__(self, *args, on_heard, **kwargs):
        self.on_heard = on_heard
        self.ordering = threading.Lock(); self.waiting = []      # what waits that is no event, in the order it was told: main.py takes a later tree's number for the loss of an earlier one
        self.speaking = None      # the session of the message the socket's reader is at
        super().__init__(*args, **kwargs)

    def _handle(self, message):
        self.speaking = message.get('sessionId')
        super()._handle(message)

    def _sessions(self): return [*list(self.target_of), *list(self.frames)]

    def _others(self, own): return [session for session in self._sessions() if session != own]

    # -------------------------------------------------------------------------------------------- trees, page facts and what became of a page
    # `Cdp` and `ScopedCdp` keep the function each of these is told to, and call it: what they are given back holds the thing until it may go

    @property
    def on_tree(self): return lambda snap: self._wait_to_tell(self._tell_tree, snap, self._sessions())

    @on_tree.setter
    def on_tree(self, tell): self._tell_tree = tell

    @property
    def on_facts(self): return self._tell_facts and (lambda facts: self._wait_to_tell(self._tell_facts, facts, self._sessions()))

    @on_facts.setter
    def on_facts(self, tell): self._tell_facts = tell

    @property
    def on_scope(self): return lambda body: self._wait_to_tell(self._tell_scope, body, list(self.frames))      # the page's own session is in order, and `watching` stays ahead of its number

    @on_scope.setter
    def on_scope(self, tell): self._tell_scope = tell

    def _wait_to_tell(self, tell, body, sessions):
        waiting = {'tell': tell, 'body': body, 'heard': None}
        with self.ordering: self.waiting.append(waiting)
        if not sessions: return self._heard_for(waiting, True)
        Question(self, sessions, lambda heard: self._heard_for(waiting, heard)).send()

    def _heard_for(self, waiting, heard):
        with self.ordering:
            if waiting['heard'] is None: waiting['heard'] = heard
            self._tell_waiting()

    def _tell_waiting(self):
        """Called under `ordering`. A thing leaves the list after it has been told, so that `busy` holds until it has."""
        while self.waiting and self.waiting[0]['heard'] is not None:
            tell, body, heard = (self.waiting[0][name] for name in ('tell', 'body', 'heard'))
            tell(body if heard else {**body, typed_mask.ALL_HIDDEN: True})
            self.waiting.pop(0)

    # -------------------------------------------------------------------------------------------- events

    def _deliver(self, event, pending=False, then=None):
        name = event.get('e')
        if name in HEARD_FIRST:
            self.on_heard(dict(event))
            if name == 'typed': return None      # for the mask alone: it has it
            event[typed_mask.HEARD] = True
        own = self.speaking
        others = [] if name == 'closed' else self._others(own)
        entry = super()._deliver(event, pending=pending or bool(others), then=then)
        if pending or others:
            with self.out: entry.update(own=own, unheard=bool(others))
        if others and not pending: self._ask_for_event(entry, others)
        return entry

    def _release(self, entry):
        """A `focusin` whose element is known is held on until the other sessions have answered. They are asked now, and not when it came: what the browser said of the element is newer than that."""
        others = self._others(entry['own'])
        with self.out: entry['unheard'] = bool(others)
        if not others: return super()._release(entry)
        self._ask_for_event(entry, others)

    def _ask_for_event(self, entry, others):
        Question(self, others, lambda heard: self._event_heard(entry, heard)).send()

    def _event_heard(self, entry, heard):
        with self.out:
            if not heard: entry['event'][typed_mask.ALL_HIDDEN] = True
            entry['unheard'] = False
        super()._release(entry)

    # -------------------------------------------------------------------------------------------- what waits

    def busy(self): return super().busy() or bool(self.waiting)

    def undelivered(self):
        """At a drain's end: what still waits for an answer is written hidden. Trees, facts and scope are told, the events are returned."""
        with self.ordering:
            for waiting in self.waiting:
                if waiting['heard'] is None: waiting['heard'] = False
            self._tell_waiting()
        with self.out:
            for entry in self.outbox:
                if entry.get('unheard'): entry['event'][typed_mask.ALL_HIDDEN] = True
        return super().undelivered()


def ordered(connection):
    """`connection` (a class) with what it tells held until what was typed has been heard."""
    return type(f'Ordered{connection.__name__}', (TypedOrder, connection), {})
