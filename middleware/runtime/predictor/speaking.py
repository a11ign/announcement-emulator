"""The predictor (predictor.py): making NVDA speak, and recording what it said."""
import contextlib
from . import clock
from .trees import by_uid, focus_node, address_of
from .nvda import phrase, SnapshotSession
from .speech_state import start_from, remembered_now


@contextlib.contextmanager
def going_on_with(page):
    """What NVDA says for `page` in here goes on from what it last said for that page, whatever it said for another, or swept, meanwhile."""
    start_from(page.remembered)
    try: yield
    finally: page.remembered = remembered_now()


class Speaking:
    """A part of `Predictor`: making NVDA speak, and recording what it said."""
    # ---- output
    def emit(self, record):
        self.records.append(record); self.emit_record(record)

    def spoken_since(self, start):
        """The utterances NVDA made since `start`: each speech sequence, its strings joined as Guidepup logs them."""
        return [p for p in (phrase(seq) for seq in self.driver.SPY.sequences[start:]) if p]

    def speak(self, cause, t, page, node, action, report=False, tree_at=None, diagnostics=None, stop_if_silent=False, before_repeat=None):
        """Run `action` (something NVDA does) and record what it said. With `report`, and the runtime started to measure agreement, also what NVDA says when asked to repeat the focus (NVDA+Tab),
        which is the phrase the fleet's focus probe records for a Tab (screenreader-worker `reportFocusedControl`). `tree_at` is the time of the tree it was said from, where that was not the newest of its page.
        `before_repeat` has the document read what NVDA+Tab reads, where that is not what `action` read. `diagnostics` are further fields of the record, which nothing that is said reads. `stop_if_silent`: a move NVDA says nothing on is still a stop of the walk where NVDA+Tab has words for it (`repeatFocus`), and is recorded with none said."""
        if cause == 'focus': page.top_said = None      # NVDA compares what it says next with this stop, not with the top
        start = len(self.driver.SPY.sequences); t0 = clock.time.perf_counter()
        with going_on_with(page):
            action(); self.driver._flush()
            ms = (clock.time.perf_counter() - t0) * 1000; self.stats['speechMs'] += ms
            utterances = self.spoken_since(start)
        repeated = None
        if report and self.report_focus:      # after the block above: it goes on from what the action left
            if before_repeat: before_repeat()
            repeated = self.repeat_focus(page)
        if not utterances and not (stop_if_silent and repeated): return None
        text = utterances[0] if len(utterances) == 1 else ' | '.join(utterances)
        import shapes
        record = {'kind': 'speech', 'cause': cause, 't': t, 'page': page.uid, 'url': page.url, 'text': text, 'utterances': utterances,
                  'shape': list(shapes.shape_of(utterances[0])) if utterances else [], 'node': node, 'ms': round(ms, 1), **({'repeatFocus': repeated, 'repeatFocusShape': list(shapes.shape_of(repeated))} if repeated is not None else {}),
                  **({} if tree_at is None else {'treeAt': tree_at}), **(diagnostics or {})}
        self.emit(record)
        return record

    def repeat_focus(self, page):
        """NVDA+Tab on the focus, as the worker presses it; what it said is not part of the run's speech."""
        start = len(self.driver.SPY.sequences)
        with going_on_with(page):
            self.driver.press(self.doc.b, 'nvda+tab'); self.driver._flush()
        phrases = self.spoken_since(start)
        del self.driver.SPY.sequences[start:]
        return phrases[-1] if phrases else ''

    # ---- documents
    def muted(self, action):
        """Run something NVDA would say and discard what it said: the state of a buffer that is being built again must be what it was, and nobody is to hear it. What is not heard changes nothing NVDA remembers saying."""
        remembered = remembered_now()
        self.unrecorded(action)
        if remembered is not None: start_from(remembered)

    def unrecorded(self, action):
        """Run something NVDA says that no record is to hold. What NVDA remembers of it stays: it did say it."""
        start = len(self.driver.SPY.sequences)
        action(); self.driver._flush()
        del self.driver.SPY.sequences[start:]

    def document_for(self, page, snap, at_root=False):
        """The NVDA document for this page's snapshot: the one in use when it is the same page, else a new one, built without a sound, with the focus where the page last had it
        (the document itself for a page that has just loaded). Where the page's load was told and the focus is on the document, what NVDA has said of the elements round it is heard again, unheard: else the
        first stop after it says what was said at the load. Where Control+Home said the page's top and no stop has been told since (`top_said`), a new document is told that too (`say_the_top_again`)."""
        if self.doc is not None and self.doc_page == page.uid:
            self.read_from(snap)
            return self.doc
        self.doc = self.live.LiveDoc(session=SnapshotSession(snap)); self.doc_page = page.uid
        self.doc.b._initialScrollObj = None
        f = (by_uid(snap).get(page.focus_uid) if page.focus_uid is not None else None) or focus_node(snap)
        if at_root: return self.doc
        if f is not None and f['role'] != 'rootWebArea':
            self.muted(lambda: (self.doc.set_focus(self.doc.obj(f['ix'])), self.doc.b.event_gainFocus(self.doc.obj(f['ix']), lambda: None)))      # focus mode if the focus is in a field, as NVDA decides on the event
        elif page.spoke_load: self.muted(lambda: self.load_speech(self.doc))
        if page.top_said: self.say_the_top_again(page, snap)      # after the focus: it was there before the key
        return self.doc

    def say_the_top_again(self, page, snap):
        """What NVDA's Control+Home said (`Tabs.note_caret_to_top`), said unheard to a document built since; it is left reading `snap`."""
        self.muted(lambda: self.press_control_home(page))
        self.read_from(snap)
        self.doc.refresh()

    def press_control_home(self, page):
        """NVDA's own Control+Home on the document in use, over the tree in force at the key (`page.top_said`), for what it says alone: the caret is put back, as `Tabs.caret_to_top` takes it to the top at the Tab, and a
        focus move in between to the element that has the focus already would not bring it back (A11-1224)."""
        try:
            self.read_from(page.top_said['tree'])
            self.doc.refresh()
            buffer = self.doc.b
            selection, moved_by_focus = buffer.selection, buffer._lastCaretMoveWasFocus
            self.driver.press(buffer, 'control+home')
            buffer.selection = selection
            buffer._lastCaretMoveWasFocus = moved_by_focus
        except Exception as error: self.emit({'kind': 'error', 't': page.top_said['t'], 'where': 'top-said', 'message': f'{type(error).__name__}: {error}'})      # NVDA's own code on a tree it was not made for

    def read_from(self, snap):
        """Have the document in use read this tree of its page."""
        self.doc.s.snap = snap
        self.doc.b._emuUrl = address_of(snap)      # the document's address is the one it has now: a page that changes it without a load (pushState) makes other links "same page" (browseMode.py:2192-2200, gecko_ia2.py:605; Chromium: ax_platform_node_win.cc:8389-8393)

    def node_info(self, node):
        return {'role': node['role'], 'name': None if node.get('unnamedImage') else node.get('name'), 'uid': node['uid']} if node else None      # (flags.py reads a name as the page's)

    def load_speech(self, doc):
        """The document has loaded and has the focus: NVDA's treeInterceptor_gainFocus for the first time (browseMode.py:1639-1700), with the fleet's autoSayAllOnPageLoad off."""
        doc.b._hadFirstGainFocus = False
        doc.b.event_treeInterceptor_gainFocus()

    def speak_live(self, text, politeness):
        import speech
        from speech.priorities import Spri
        speech.speakText(text, priority=Spri.NEXT if politeness == 'assertive' else Spri.NORMAL)      # NVDAHelper/__init__.py:268-300

    def give_the_document_the_focus_unheard(self):
        """NVDA says nothing as the document gets the focus back."""
        self.muted(lambda: (self.doc.refresh(), self.doc.gain_focus()))
