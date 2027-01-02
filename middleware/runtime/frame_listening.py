"""The runtime's listener (page_script.py) put in the pages and frames of the test's browser, and the tree of the frame that has the focus (cdp.py)."""
import sys

import frame_tree
from devtools import BROWSER_GONE, PAGE_CLOSED
from page_script import LISTENER, MASKING_LISTENER

LISTEN_TRIES = 5      # times LISTENER is run in a target whose documents are replaced as it is run (`Cdp._run_listener`)


def answered_without_error(message, tries, ask_again, lost):
    """Whether `message` is an answer. An error is asked again, `ask_again(tries left)`, as a target whose documents are replaced under a command gives one; after the last try `lost` is said on stderr. A page or browser that
    has gone is not asked again."""
    error = (message.get('error') or {}).get('message')
    if error is None: return True
    if error not in (PAGE_CLOSED, BROWSER_GONE):
        if tries > 1: ask_again(tries - 1)
        else: print(f'{lost}: {error}', file=sys.stderr)
    return False


class FrameListening:
    """A part of `Cdp`: putting the script in pages and frames, and hearing from a frame."""
    follow = False      # until `Cdp.__init__` says otherwise
    mask_typed = False      # likewise

    @property
    def listener(self):
        script = MASKING_LISTENER if self.mask_typed else LISTENER
        return f'window.__aeFollowsNvda = true;\n{script}' if self.follow else script

    def _enable_holds(self, session):
        if self.follow: self._send('Debugger.enable', {}, session)      # without it the listener's `debugger` statement stops nothing

    def _install(self, session, target):
        if target in self.installed: return
        self.installed.add(target); self.on_attach(target, self.browser)
        self._send('Runtime.enable', {}, session)      # without it the browser does not send `Runtime.bindingCalled`
        self._send('Runtime.addBinding', {'name': '__ae'}, session)
        self._send('Accessibility.enable', {}, session)      # the browser then says when a node it was asked about has changed (nodesUpdated) and when a document has loaded (loadComplete), and answers getChildAXNodes
        self._send('Page.enable', {}, session)      # the script below is run on each new document only while the Page domain is enabled
        self._ask_documents(session, target)      # a document that committed before that is told by no `Page.frameNavigated`
        self._enable_holds(session)
        self._for_new_documents(session)
        self._run_listener(session)      # the document already there
        self._check_frames(session)      # and the documents of its frames that are
        self._attach_frames(session)
        self._send('Runtime.runIfWaitingForDebugger', {}, session)

    def _for_new_documents(self, session):
        """The listener in each document the target has from now on."""
        self._send('Page.addScriptToEvaluateOnNewDocument', {'source': self.listener}, session)

    def _attach_frames(self, session):
        """A frame of another site is a target, and the browser says so to the page that holds it."""
        self._send('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True}, session)

    def _install_frame(self, session, page_session, frame_id):
        """A frame of another site is a target of its own, and its listener is the page's (LISTENER): the keys and focus moves in it are told as the page's own, with `inFrame`, and its tree is read where it holds the focus (`_read_frame`). The frame is
        held until its listener is in, as a page is (`Runtime.runIfWaitingForDebugger`)."""
        number = self.frame_count[page_session] = self.frame_count.get(page_session, 0) + 1
        self.frames[session] = {'page': page_session, 'id': frame_id, 'number': number}
        self._send('Runtime.enable', {}, session)
        self._send('Runtime.addBinding', {'name': '__ae'}, session)
        self._send('Accessibility.enable', {}, session)
        self._send('Page.enable', {}, session)
        self._ask_documents(session, self.target_of.get(page_session))
        self._enable_holds(session)
        self._for_new_documents(session)
        self._run_listener(session)
        self._check_frames(session)      # a frame of another site that was there before this connection has frames of its own already
        self._send('Runtime.runIfWaitingForDebugger', {}, session)

    def _ask_documents(self, session, page, tries=LISTEN_TRIES):
        """Asks which documents the target of `session` holds, for the account of the links followed (`VisitedLinks.already_holds`, A11-1269). It is asked after `Page.enable`, so every commit from then on is told and none falls
        between the two. An error is asked again as `_run_listener`'s is."""
        def answered(message):
            if answered_without_error(message, tries, lambda left: self._ask_documents(session, page, left), 'the documents of a page or frame could not be asked for, and what is followed from it is not said as visited'):
                self.visited_links.already_holds(page, message['result']['frameTree'])
        self._post('Page.getFrameTree', {}, session, then=answered)

    def _run_listener(self, session, tries=LISTEN_TRIES):
        """Runs LISTENER in the document the target has, and again if that document was replaced under it (A11-807). A page can begin to navigate before the commands sent to hold it have taken effect: the new document is then made
        before `addScriptToEvaluateOnNewDocument` covers it, and the navigation ends this evaluate with an error. Nothing else would listen on that document, and the page would be heard from its frames only. The script runs once in a
        document (`__aeKeys`), so to run it again is no change where it ran."""
        def answered(message):
            if answered_without_error(message, tries, lambda left: self._run_listener(session, left), 'a page or frame could not be listened on, and what it does is not heard'): self._tell_listening(session)
        self._post('Runtime.evaluate', {'expression': self.listener}, session, then=answered)

    def _tell_listening(self, session):
        """The listener is in the document of `session`: told for a page (a frame of another site has no number of its own), where it is asked for."""
        target = self.target_of.get(session) if self.on_listening else None
        if target is not None: self.on_listening(target, self._page_number(self.generation, target))

    def _check_frames(self, session):
        """Asks each frame the page has as its listener goes in. A frame's document that was made before `addScriptToEvaluateOnNewDocument` took effect has no listener, and `_run_listener` runs it in the main document
        alone: 18104's framed video was silent this way (A11-984). One that has loaded by now is told of by no `frameStoppedLoading` either."""
        def answered(message):
            below = list(message.get('result', {}).get('frameTree', {}).get('childFrames', []))
            while below:
                each = below.pop()
                below += each.get('childFrames', [])
                self._check_heard(session, each['frame']['id'])
        self._post('Page.getFrameTree', {}, session, then=answered)

    def _loaded_frame(self, session, frame):
        """A frame inside a target that is listened on (a page, or a frame of another site) has loaded a document. It has no target of its own, so of what is sent to the target only `addScriptToEvaluateOnNewDocument`
        puts LISTENER in it: it is asked whether it can be heard. The target's own frame has `_run_listener`."""
        own = self.frames[session]['id'] if session in self.frames else self.target_of.get(session)
        if own is not None and frame != own: self._check_heard(session, frame)

    def _check_heard(self, session, frame):
        """Asks the frame's document whether it can be heard (`_ask_heard`), unless it is being asked or was given up on: it is said on stderr once."""
        context = self._contexts_of(session).get(frame)
        if context is None or (session, context) in self.checking: return
        self.checking.add((session, context))
        self._ask_heard(session, context, LISTEN_TRIES)

    def _ask_heard(self, session, context, tries):
        """Asks a document whether it can be heard, cures what it says is wrong, and asks again. It can be heard where an answer came through `__ae`: the browser says of the binding call before it answers the
        question. After `tries` cures it is said on stderr. Nothing waits for any of this. A frame or page that has gone, or a document that has been replaced, answers with an error and is let be: the load of the
        document after it is asked in its turn."""
        self.asked += 1
        number = self.asked

        def answered(message):
            heard = number in self.heard_answers
            self.heard_answers.discard(number)
            state = (message.get('result') or {}).get('result', {}).get('value') or 'unlistened'
            if state == 'asked': state = 'unbound'      # the frame made the call, and it did not come here: what it calls is not the browser's binding
            if 'error' in message or heard: return self.checking.discard((session, context))
            if tries == 0 or state == 'mute':      # `mute`: the frame runs no listener, so there is none to cure; what it does is not heard all the same
                return print(f'a page or frame could not be listened on, and what it does is not heard: {state}', file=sys.stderr)
            try: self._cure(session, context, state)
            except (OSError, ConnectionError): return      # the browser has gone
            self._ask_heard(session, context, tries - 1)

        try: self._evaluate_in(session, context, f'window.__aeHear && window.__aeHear({number})', answered)
        except (OSError, ConnectionError): pass

    def _cure(self, session, context, state):
        """Gives a document that is not heard what its `state` says it lacks, and has it listen and tell its state again (LISTENER `__aeCure`)."""
        if state == 'unbound':      # taken away and added again: to add a binding the session already has puts nothing back in a document that has lost it
            self._send('Runtime.removeBinding', {'name': '__ae'}, session); self._send('Runtime.addBinding', {'name': '__ae'}, session)
        if state == 'unlistened': self._evaluate_in(session, context, self.listener)
        self._evaluate_in(session, context, 'window.__aeCure && window.__aeCure()')

    def _evaluate_in(self, session, context, expression, then=None):
        self._post('Runtime.evaluate', {'expression': expression, 'contextId': context, 'returnByValue': True}, session, then=then)

    def _note_focus(self, page_session, frame_session, event):
        """Which frame has the focus, for the page's next tree: the one a `focusin` was told from, until the page tells one of its own elements (the `iframe` element that holds a frame is the frame's, not the page's)."""
        if event.get('e') != 'focusin' or event.get('tag') == 'iframe': return
        if frame_session: self.focus_frame[page_session] = frame_session
        else: self.focus_frame.pop(page_session, None)

    def _read_frame(self, page_session, page_tree, cost):
        """`page_tree`, with the tree of the frame that holds the focus under the frame's element; `page_tree` as it was where no frame has the focus, the frame cannot be read, or the page has no element for it (a frame that
        is not read does not stop the page's tree)."""
        import axtree, page_raw
        holder = self.focus_frame.get(page_session)
        info = self.frames.get(holder)
        if not info: return page_tree
        try:
            raw = page_raw.fetch(lambda commands: self.call_many(commands, holder))
            tree = axtree.Converter().convert(raw)
            owner = self.call_many([('DOM.getFrameOwner', {'frameId': info['id']})], page_session)[0]['backendNodeId']
        except (RuntimeError, TimeoutError, ConnectionError, OSError, ValueError, KeyError, IndexError, TypeError): return page_tree
        spliced = frame_tree.splice(page_tree, tree, owner, info['number'])
        if spliced is None: return page_tree
        if raw.get('unheard'): cost['unheard'] = raw['unheard']
        cost['frameNodes'] = len(tree['nodes'])
        return spliced
