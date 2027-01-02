"""Which element a `focusin` of the test's browser was of, asked as the event arrives (cdp.py)."""
import threading, time

import focus_tree, frame_tree
from devtools import BROWSER_GONE, PAGE_CLOSED


class Resolution:
    """Tells on one `focusin` after asking the browser which element it was, as the event arrives and without holding up the tree: the DOM node (`DOM.describeNode`; the number the accessibility tree holds as
    `backendDOMNodeId`), and the role and name the browser computed for it (`Accessibility.getPartialAXTree`). Matching by these is exact where the page script's guess at a name is not (a name that CSS or a hidden span adds
    to is not in the element's own text). Two round trips, asked before the tree is read again so that the read does not hold them up, and three more for the nearest list or menu (its subtree, its place in the tree and its DOM) (`focusTree`, A11-663), asked at once with the others. A page that is closed first, an element that is gone, a browser that does not answer
    (a page stopped in an alert, a socket that dropped) leave the event as the page sent it. Every answer is handled on the thread that reads the socket; the timers are the only others.

    The browser is given WAIT seconds, and longer while it is busy with the page: a read of the page's tree holds the page's main thread, on which the question is answered. While a read is in flight or wanted when WAIT
    ends, the move goes on waiting, until WAIT after the reads have ended and LIMIT seconds from the question at most. It waits the same way, to WAIT after the latest answer, while the browser is answering the questions
    asked of the page: Tabs faster than it answers leave them queued, and one that waits its turn is not one the browser will not answer (A11-1233: 500 Tabs 40 ms apart, answers up to 8 seconds, and every move given up at
    WAIT was lost as `unanswered`). A move whose element has been named waits for nothing more once WAIT is over."""
    WAIT = 1.5
    LIMIT = 20      # seconds, as long as any call to the browser is given (devtools.py `call_many`)

    def __init__(self, cdp, session, event, entry):
        self.cdp, self.session, self.event, self.entry = cdp, session, event, entry
        self.frame = cdp.frames.get(session); self.context = None; self.held = None; self.root = None; self.identified = False; self.expected = {'node', 'ax'}; self.answers = {}; self.failure = None; self.told = False; self.lock = threading.Lock(); self.began = time.monotonic(); self.answered_at = {}
        self.page = self.frame['page'] if self.frame else session      # whose tree reads hold the question up: a frame's tree is read with its page's
        self.timer = None; self.waited_for_a_read = False; self.as_of = ({}, None)
        self.read_at = None      # the page's time the move's tree was asked for, on a held page (`read_at_the_move`)

    def start(self, context):
        self.context = context; self.began = time.monotonic()
        self.as_of = self.cdp.visited_links.as_of_now(self.cdp.target_of.get(self.session))      # the document the focus moved in, whatever has committed by the time the browser answers
        with self.lock: self.wait_for(self.WAIT)
        with self.cdp.wake: self.event['readInFlight'] = self.session in self.cdp.serving      # whether this page's tree was being read as the question was asked: a read holds the page's main thread
        expression = f'window.__aeFocused && window.__aeFocused.get({self.event["seq"]})'      # the element the listener kept (LISTENER)
        where = {'contextId': context} if context is not None else {}
        self.ask('Runtime.evaluate', {'expression': expression, **where}, self.on_element)
        if not self.frame: self.ask('Runtime.evaluate', {'expression': focus_tree.menu_root_expression(self.event['seq']), **where}, self.on_root)      # answered after the element's, in the order sent. A frame's elements are of another process, and its list or menu is not in the page's focus tree
        if self.cdp.changes_every: self.read_at_the_move()

    def read_at_the_move(self):
        """On a page whose clock is held, asks for the move's tree now, behind the questions. How far the page's time has gone by the time the browser answers is the computer's to say (A11-1254). The event says so,
        for the tree may reach the predictor ahead of it (page_events.py `on_page_event`)."""
        self.read_at = time.time(); self.event['readAtMove'] = True
        self.cdp._want(self.session, 'focusin')

    def wait_for(self, seconds):
        """Has `wait_over` called in `seconds`. Called with the lock held."""
        self.timer = threading.Timer(seconds, self.wait_over); self.timer.daemon = True; self.timer.start()

    def wait_over(self):
        """A wait has ended: the move is told as one the browser did not answer in time, unless the page's reads have held the question up (the class) and it is waited for still."""
        with self.lock:
            if self.told: return
            more = self.seconds_more()
            if more > 0: return self.wait_for(more)
        self.tell('timeout')

    def seconds_more(self):
        """How many seconds more the move is waited for, none or fewer where it is over. Called with the lock held."""
        now = time.monotonic(); left = self.began + self.LIMIT - now
        if self.identified: return 0      # the element is named: all that could still come is its focus tree, which is too late (`add_focus_tree`)
        with self.cdp.wake: busy = self.page in self.cdp.serving or self.cdp._due(self.page); ended = self.cdp.read_ended.get(self.page); answered = self.cdp.focus_answered.get(self.page)
        if busy:
            self.waited_for_a_read = True
            return min(self.WAIT, left)
        latest = [at for at in (ended if self.waited_for_a_read else None, answered) if at is not None]      # `answered` may be a later move's: this one's second questions wait behind it
        return min(max(latest) + self.WAIT - now, left) if latest else 0

    def ask(self, method, params, then, optional=False):
        try: self.cdp._post(method, params, self.session, then)
        except (OSError, ConnectionError, AttributeError):
            if not optional: self.tell('failed')      # a question for the focus tree that cannot be sent leaves the tree out, and is no failure of the resolution

    def stamp(self, stage):
        """Notes when a stage answered, in milliseconds from `start()`: `resolveMs` of the event says which answers came before it was told. Called with the lock held."""
        if not self.told and stage not in self.answered_at: self.answered_at[stage] = round((time.monotonic() - self.began) * 1000, 1)

    def heard_from_browser(self):
        """Notes that the browser has just answered a question about a focus move of this page: what is queued behind it is waited for (`seconds_more`)."""
        with self.cdp.wake: self.cdp.focus_answered[self.page] = time.monotonic()

    def on_element(self, message):
        if 'error' not in message: self.heard_from_browser()
        with self.lock: self.stamp('element')
        self.held = ((message.get('result') or {}).get('result') or {}).get('objectId')
        if not self.held: return self.tell(self.ended_without(message, 'no-element'))
        self.ask('DOM.describeNode', {'objectId': self.held}, lambda reply: self.on_answer('node', reply))
        self.ask('Accessibility.getPartialAXTree', {'objectId': self.held, 'fetchRelatives': False}, lambda reply: self.on_answer('ax', reply))

    def on_root(self, message):
        """The nearest list or menu above the element: its AX subtree, the nodes above it and its DOM are asked at once, and the event is told when they are answered too. The browser answers in the order it was asked, so this answer is in before the element's
        own: an event that has been told by the time it comes, or whose root the browser could not give, goes without a focus tree and is told as it was."""
        with self.lock:
            self.stamp('root')
            if self.told or 'error' in message:
                released = ((message.get('result') or {}).get('result') or {}).get('objectId')
                if released: self.cdp._send('Runtime.releaseObject', {'objectId': released}, self.session)
                return
            self.root = ((message.get('result') or {}).get('result') or {}).get('objectId')
            if self.root: self.expected |= {'subtree', 'relatives', 'described'}
        if self.root:
            self.ask('Accessibility.queryAXTree', {'objectId': self.root}, lambda reply: self.on_answer('subtree', reply), optional=True)
            self.ask('Accessibility.getPartialAXTree', {'objectId': self.root, 'fetchRelatives': True}, lambda reply: self.on_answer('relatives', reply), optional=True)      # the nodes above the root, up to the document
            self.ask('DOM.describeNode', {'objectId': self.root, 'depth': -1}, lambda reply: self.on_answer('described', reply), optional=True)

    @staticmethod
    def ended_without(message, otherwise):
        """How a resolution ended whose answer held no element: `closed` where the page was closed or the browser went, `failed` for any other error of the command, else `otherwise`."""
        error = (message.get('error') or {}).get('message')
        if error is None: return otherwise
        return 'closed' if error in (PAGE_CLOSED, BROWSER_GONE) else 'failed'

    def on_answer(self, name, reply):
        """An answer that comes after the event was told changes nothing of it (it has been handed on, and what the predictor and the recording saw would depend on timing); it still lets the browser's objects go."""
        if 'error' not in reply: self.heard_from_browser()      # an error can be the socket's own, as the browser goes
        try:
            with self.lock:
                self.answers[name] = reply.get('result'); self.stamp(name)
                if 'error' in reply and name in ('node', 'ax'): self.failure = self.failure or self.ended_without(reply, 'failed')      # a failed question for the focus tree leaves it out and is no failure of the resolution
                named = {'node', 'ax'} <= self.answers.keys() and not self.identified
                if named: self.identified = True
                late = time.monotonic() - self.began > self.WAIT
            if named:
                self.let_go_of_element()      # first: a browser that has gone leaves the event as the page sent it, and `closed`
                with self.lock:
                    if not self.told: self.event.update(self.said_by_browser())      # the element is named as soon as the browser has said so: where the focus tree is not answered in time, the move is told with the node and not as the page sent it
                if late: self.tell(self.failure or self.how_it_ended())      # named after WAIT: its focus tree would not be added
            if not self.expected <= self.answers.keys(): return
            if self.root: self.cdp._send('Runtime.releaseObject', {'objectId': self.root}, self.session)
            with self.lock:
                if not self.told: self.add_focus_tree()
        except OSError: self.failure = self.failure or 'closed'      # the browser has gone, and its answers with it (`_abandon_replies`)
        finally:
            if self.expected <= self.answers.keys(): self.tell(self.failure or self.how_it_ended())

    def said_by_browser(self):
        """What the answers so far say of the element (`what_is`); an answer of a shape it does not read says nothing, and the event is told as it was."""
        try: return self.of_frame(self.what_is(self.answers.get('node'), self.answers.get('ax')))
        except (KeyError, IndexError, TypeError, AttributeError, ValueError): return {}

    def of_frame(self, said):
        """What was said of an element of a frame, with its DOM node as the page's spliced tree holds it (frame_tree.py `namespaced`)."""
        if self.frame and said.get('backendNodeId') is not None: return {**said, 'backendNodeId': frame_tree.namespaced(said['backendNodeId'], self.frame['number'])}
        return said

    def let_go_of_element(self):
        """The browser's object for the element is released, and the page is not kept holding it."""
        self.cdp._send('Runtime.releaseObject', {'objectId': self.held}, self.session)
        self.cdp._send('Runtime.evaluate', {'expression': f'window.__aeFocused && window.__aeFocused.delete({self.event["seq"]})', **({'contextId': self.context} if self.context is not None else {})}, self.session)

    def add_focus_tree(self):
        """The part of the browser's tree that holds the element, on the event as `focusTree`: only for an element the browser has in its tree, and where every answer it needs came within WAIT and no command failed (`focus_tree.capture`). Later it may show a menu that has closed since."""
        if time.monotonic() - self.began > self.WAIT: return
        if self.failure or 'axIgnored' in self.event or self.event.get('backendNodeId') is None or 'subtree' not in self.answers: return
        try: found = focus_tree.capture(self.event['backendNodeId'], self.answers['relatives'], self.answers['subtree'], self.answers['described'])
        except (KeyError, IndexError, TypeError, ValueError) as error:      # an answer of a shape the converter does not read: the focus tree is an addition, and the event is told without it
            self.event['focusTreeError'] = type(error).__name__; return
        if found: self.event['focusTree'] = self.with_visited(found)

    def with_visited(self, found):
        """The focus tree with its links marked as the trees' are (visited_links.py): those of the document the `focusin` was in."""
        frame = next((frame for frame, context in self.cdp._contexts_of(self.session).items() if context == self.context), None)
        return {**found, 'nodes': self.cdp.visited_links.marked_nodes(self.cdp.target_of.get(self.session), frame, found['nodes'], self.as_of)}

    def how_it_ended(self):
        """`node` where the browser named the element's DOM node, `ignored` where it is out of the accessibility tree, else `failed`: it answered, and named no node."""
        if 'axIgnored' in self.event: return 'ignored'
        return 'node' if self.event.get('backendNodeId') is not None else 'failed'

    def tell(self, how='failed'):
        """Told on, once, with how the resolution ended (`resolution` of the event; the predictor's `lost` record says it): `node`, `ignored`, `timeout` (no answer in the time the class gives), `no-element` (the listener no longer held the element), `failed` (a command failed), `closed` (the page or the browser went first)."""
        with self.lock:
            if self.told: return
            self.told = True      # from here on no answer writes to the event
            if how == 'timeout' and self.event.get('backendNodeId') is None and 'node' in self.answers: self.event.update(self.said_by_browser())      # the timer: the browser named the element and has not yet said its role and name, and the node alone matches it exactly
            self.event['resolution'] = self.how_it_ended() if self.event.get('backendNodeId') is not None else how      # a node the browser named is a `node`, whatever else failed
            self.event['resolveMs'] = dict(self.answered_at)
        if self.timer: self.timer.cancel()
        self.cdp._release(self.entry)
        if self.event.get('backendNodeId') is not None and not self.frame:      # the reader reads the nodes the focus has been on again (the page's reader: not those of a frame)
            with self.cdp.wake: self.cdp.visited.setdefault(self.session, set()).add(self.event['backendNodeId'])
        if self.read_at is None or self.read_at == time.time(): self.cdp._want(self.session, 'focusin')      # and now the tree is read, unless a held page's time has gone on since its move's tree was asked for

    @staticmethod
    def what_is(node, ax):
        """What the browser said of an element: `{backendNodeId, axName, axRole}`, and `axDescription` and `axDescriptionFrom` where it describes the element, with what it could not say left out. For an element it leaves out of the accessibility tree there is no name or role, and its
        answer is `{backendNodeId, axIgnored}`: the names of its reasons, in its order. It is asked some milliseconds after the focus, so that is how the element is by then, and not how it was when it was focused."""
        import node_facts
        backend = ((node or {}).get('node') or {}).get('backendNodeId')
        if backend is None: return {}
        of_element = [n for n in (ax or {}).get('nodes') or [] if n.get('backendDOMNodeId') == backend]
        if not of_element: return {'backendNodeId': backend}
        own = next((n for n in of_element if not n.get('ignored')), None)
        if own is None: return {'backendNodeId': backend, 'axIgnored': [reason['name'] for reason in of_element[0].get('ignoredReasons') or []]}
        said = {'backendNodeId': backend, 'axName': own['name'].get('value', '') if isinstance(own.get('name'), dict) else '', 'axRole': node_facts.role_of(own)}
        description = own['description'].get('value') if isinstance(own.get('description'), dict) else None
        if not description: return said
        listed = node['node'].get('attributes') or []      # name, value, name, value
        return {**said, 'axDescription': description, 'axDescriptionFrom': node_facts.description_from(dict(zip(listed[::2], listed[1::2])))}
