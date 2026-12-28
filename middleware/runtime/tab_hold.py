"""The Tab the page holds while the runtime says where NVDA's override goes (A11-1084, page_script.py `__aeHeldTab`), for a test that asked to follow NVDA's focus.

The page's `keydown` is paused at a `debugger` statement of the listener. Two things come, in either order: the pause itself, and the predictor's answer for the key (`Predictor.follow_nvdas_focus`). With both, the
element is handed to the paused listener, which focuses it, and the page is resumed. A pause that is not the listener's (a `debugger` statement of the page's own) is resumed at once."""
import threading

from frame_tree import FRAME_BASE

LISTENER_FUNCTION = '__aeHeldTab'
GUARD_S = 5      # the last guard: a held page is never left paused, and reaching this is recorded

HAND_OVER = 'function () { let w = window; try { while (w !== w.parent && w.parent.document) w = w.parent; } catch (x) {} w.__aeTarget = this; }'


class Hold:
    def __init__(self): self.frame = self.answer = self.timer = self.followed = None; self.answered = False; self.frame_number = 0


class TabHolds:
    """A part of `Cdp`: the held Tabs, one for each session at most, as a page that holds one runs nothing else."""
    def _new_hold(self, session, frame_number=0):
        """The number of the hold of a Tab heard from `session`, which is the page's (`frame_number` 0) or a frame's of another site (frame_tree.py)."""
        with self.holding:
            self.hold_count += 1
            number = self.hold_count
            hold = self.holds[number] = Hold()
            hold.session, hold.frame_number = session, frame_number
            hold.timer = threading.Timer(GUARD_S, self._give_up_hold, (number,)); hold.timer.daemon = True; hold.timer.start()
        return number

    def _paused(self, session, params):
        """The page stopped: at the listener's statement it waits for the answer, and at any other it goes on."""
        frames = params.get('callFrames') or []
        ours = bool(frames) and frames[0].get('functionName') == LISTENER_FUNCTION
        with self.holding:
            number = next((n for n, hold in self.holds.items() if hold.session == session and hold.frame is None), None) if ours else None
            if number is not None: self.holds[number].frame = frames[0]['callFrameId']
        if number is None: return self._send('Debugger.resume', {}, session)
        self._let_go_if_both(number)

    def decide(self, number, backend_node_id, followed=None):
        """The predictor's answer for a held Tab: the element NVDA's override focuses, or None, and the record of the move (`followed`), told once it is made. The first answer is the one."""
        with self.holding:
            hold = self.holds.get(number)
            if hold is None or hold.answered: return
            hold.answer, hold.followed, hold.answered = backend_node_id, followed, True
        self._let_go_if_both(number)

    def _give_up_hold(self, number):
        with self.holding: hold = self.holds.pop(number, None)
        if hold is None: return
        self.on_hold_failed(f'no answer for a held Tab within {GUARD_S} s: the browser\'s own Tab went on')
        if hold.frame is not None: self._resume(hold.session)

    def _let_go_if_both(self, number):
        with self.holding:
            hold = self.holds.get(number)
            if hold is None or hold.frame is None or not hold.answered: return
            del self.holds[number]
        hold.timer.cancel()
        if hold.answer is None: return self._resume(hold.session)
        self._hand_over(hold)

    def _hand_over(self, hold):
        """Gives the paused listener the element, then lets it go. An element that cannot be had (gone, or in another process's frame) lets the browser's Tab go on, and says so."""
        session = hold.session
        frame_number, backend_node_id = divmod(hold.answer, FRAME_BASE)      # a process knows its own nodes by their own numbers, and the same number is another element in another process

        def failed(message):
            self.on_hold_failed(f'the element NVDA\'s Tab goes to could not be focused: {message["error"].get("message")}')
            self._resume(session)

        if frame_number != hold.frame_number: return failed({'error': {'message': 'it is in another process than the key'}})

        def resolved(message):
            if 'error' in message: return failed(message)
            self._post('Runtime.callFunctionOn', {'objectId': message['result']['object']['objectId'], 'functionDeclaration': HAND_OVER}, session, then=handed)

        def handed(message):
            if 'error' in message: return failed(message)
            if hold.followed: self.on_followed(hold.followed)      # before the page goes on, so before the test's `press` returns
            self._resume(session)

        try: self._post('DOM.resolveNode', {'backendNodeId': backend_node_id}, session, then=resolved)
        except (OSError, ConnectionError): pass      # the browser has gone, and its pause with it

    def _resume(self, session):
        try: self._send('Debugger.resume', {}, session)
        except (OSError, ConnectionError): pass
