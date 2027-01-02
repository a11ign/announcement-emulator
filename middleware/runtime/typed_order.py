"""With `--mask-typed`, what the browser's side tells is given to the mask only once the engine has heard what was typed before it was made (A11-1301). `main.py` puts this over the connection it picks; without the
option this module is not loaded.

The mask takes each thing with what it knows at that moment, and a recording's row is written then. So:
  * what was typed is learned when it is heard: a copy of each `typed`, `keydown` and `focusin` goes to `on_heard` at once, past the queue that a `focusin` holds while its element is asked for;
  * a tree and an event wait until each session that can have heard of a key has answered one question. A binding call is told before the answer to a question asked after it on the same DevTools session, so by then all
    that was typed before has been heard. An event's own session is in order already, and is not asked;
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
        self.ordering = threading.Lock(); self.waiting_trees = []      # each tree that waits, in the order they were read: main.py takes a later number for the loss of an earlier one
        self.speaking = None      # the session of the message the socket's reader is at
        super().__init__(*args, **kwargs)

    def _handle(self, message):
        self.speaking = message.get('sessionId')
        super()._handle(message)

    def _sessions(self): return [*list(self.target_of), *list(self.frames)]

    # -------------------------------------------------------------------------------------------- trees

    @property
    def on_tree(self): return self._tree_waits

    @on_tree.setter
    def on_tree(self, hand_on): self._hand_tree_on = hand_on

    def _tree_waits(self, snap):
        waiting = {'tree': snap, 'heard': None}
        with self.ordering: self.waiting_trees.append(waiting)
        sessions = self._sessions()
        if not sessions: return self._tree_heard(waiting, True)
        Question(self, sessions, lambda heard: self._tree_heard(waiting, heard)).send()

    def _tree_heard(self, waiting, heard):
        with self.ordering:
            if waiting['heard'] is None: waiting['heard'] = heard
            self._hand_trees_on()

    def _hand_trees_on(self):
        """Called under `ordering`. A tree leaves the list after it has been handed on, so that `busy` holds until it has."""
        while self.waiting_trees and self.waiting_trees[0]['heard'] is not None:
            tree, heard = self.waiting_trees[0]['tree'], self.waiting_trees[0]['heard']
            self._hand_tree_on(tree if heard else {**tree, typed_mask.ALL_HIDDEN: True})
            self.waiting_trees.pop(0)

    # -------------------------------------------------------------------------------------------- events

    def _deliver(self, event, pending=False, then=None):
        name = event.get('e')
        if name in HEARD_FIRST:
            self.on_heard(dict(event))
            if name == 'typed': return None      # for the mask alone: it has it
            event[typed_mask.HEARD] = True
        others = [] if name == 'closed' else [session for session in self._sessions() if session != self.speaking]
        if not others: return super()._deliver(event, pending, then)
        entry = super()._deliver(event, pending=True, then=then)
        with self.out: entry.update(unheard=True, resolved=not pending)
        Question(self, others, lambda heard: self._event_heard(entry, heard)).send()
        return entry

    def _event_heard(self, entry, heard):
        with self.out:
            if not heard: entry['event'][typed_mask.ALL_HIDDEN] = True
            entry['unheard'] = False
            if not entry['resolved']: return
        super()._release(entry)

    def _release(self, entry):
        """A `focusin` goes on once its element is known and the other sessions have answered."""
        with self.out:
            entry['resolved'] = True
            if entry.get('unheard'): return
        super()._release(entry)

    # -------------------------------------------------------------------------------------------- what waits

    def busy(self): return super().busy() or bool(self.waiting_trees)

    def undelivered(self):
        """At a drain's end: what still waits for an answer is written hidden. The trees are handed on, the events are returned."""
        with self.ordering:
            for waiting in self.waiting_trees:
                if waiting['heard'] is None: waiting['heard'] = False
            self._hand_trees_on()
        with self.out:
            for entry in self.outbox:
                if entry.get('unheard'): entry['event'][typed_mask.ALL_HIDDEN] = True
        return super().undelivered()


def ordered(connection):
    """`connection` (a class) with what it tells held until what was typed has been heard."""
    return type(f'Ordered{connection.__name__}', (TypedOrder, connection), {})
