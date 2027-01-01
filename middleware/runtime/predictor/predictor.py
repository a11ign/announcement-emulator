"""Layer 5 of the emulator, on a browser it did not launch (A11-208).

`emu/live.py` drives a Chrome it started and asks it for the tree after each key it sends. A running Playwright test sends its own keys, so this is given the tree after each
change instead (cdp.py reads it through the browser's DevTools port, axtree.py converts it) and works out from two trees in a row what NVDA would have been told:

    a document loaded      NVDA's own treeInterceptor_gainFocus on a fresh buffer: the title, then the line the caret starts on
    the focus moved        NVDA's own event_gainFocus through the browse-mode buffer, as `LiveDoc.gain_focus` does
    something on the focus changed   NVDA's own event_stateChange on the focus and its ancestors, as `LiveDoc.settle` does
    a key was typed        NVDA's own speakTypedCharacters, when focus mode is on (the key comes from the page, through cdp.py)
    an alert appeared      NVDA's own event_alert on the alert's object (`alert_the_new`): Chromium raises the event for an alert that is new to its tree, and not for text put into one it holds
    a live region changed  the rules of nvdaHelper/remote/ia2LiveRegions.cpp, applied to the page's own changes (the script frame_listening.py installs), spoken the way nvdaControllerInternal_reportLiveRegion
                           speaks (speech.speakText). The page reports them, and not the tree, because a test that ends on a change closes the page before the tree can say so

What the test's keys do is not modelled: they reach Chrome over the DevTools protocol and not through NVDA, so this is NVDA's answer to the browser's events, and not NVDA's answer
to the key. What that leaves out is listed in docs/playwright-middleware-spike.md. One key is modelled, since A11-797: a Tab in browse mode, which NVDA moves from its caret and not from the browser's focus
(`tab_from_the_caret`, browseMode.py `_tabOverride`).

Every record it emits is a prediction (ADR 0047): `kind` is `speech`, `observe`, `dialogs`, `sweep`, `sweep-skipped` or `flag`, and none of them is named for an a11ign evidence field.
"""
import collections, gc
import flags
from . import clock
from .trees import sweep_key
from .nvda import boot_nvda
from .snapshots import Snapshots
from .speaking import Speaking
from .alerts import Alerts
from .page_events import PageEvents
from .lost_events import LostEvents
from .focus_moves import FocusMoves
from .answers import Answers
from .tabs import Tabs
from .page_states import PageStates
from .sweeps import Sweeps
from .asked import AskedLists

KEPT_WALKS = 16      # the most sweeps of one open page that a drain leaves known (`Page.swept`): a tab that loads document after document would otherwise keep every one's lists


class Predictor(Snapshots, Speaking, Alerts, PageEvents, LostEvents, FocusMoves, Answers, Tabs, PageStates, Sweeps, AskedLists):
    """The predictor of a run; its methods are its own and those of its parts, each in a file of its own."""
    def __init__(self, emit, sweeps=True, report_focus=False, sweep_with=None, scroll_as_nvda=False):
        """`sweep_with` is a `Sweeper` (sweeper.py), which sweeps in a process of its own; without one a sweep is made here, where nothing else is waiting for Python's lock (replay.py)."""
        nvda = self.nvda = boot_nvda()
        self.boot, self.driver, self.live, self.livepage, self.sweep = nvda.boot, nvda.driver, nvda.live, nvda.livepage, nvda.sweep
        self.arrived = None; self.sweeper = sweep_with; self.sweeping = {}; self.walk_questions = 0; self.calls = {}; self.sweeper_lost = False; self.judged = []; self.gone = set(); self.records_gone = 0      # `judged`: speech an earlier drain derived its flags from (`flags.still_heard`); `gone`: the pages let go since the last drain; `records_gone`: the records earlier drains let go; `sweeping`: the walks that are with the sweeper, by the number each was sent under
        self.emit_record = emit; self.records = []; self.pages = {}; self.doc = None; self.doc_page = None; self.closed = set(); self.sweeps = sweeps; self.events = []; self.moves_heard = collections.deque(maxlen=64); self.modal_reports = {}; self.key_times = {}; self.typed = {}; self.unfound = []      # `typed`: the times of the printable keys the test typed into a field, for each page (`note_typed`); `moves_heard`: the last keys and focus moves, as they arrived (`tabbed_to`); `modal_reports`: by page, its last `ModalReport`; `key_times`: by page (None in a recording of before), when each key was pressed, a modifier alone being none (`dialog_read_from`); `unfound`: focus moves given up on, each with its cause, until they are reported
        self.heard = {}; self.refused_events = set(); self.page_time = None; self.report_focus = report_focus; self.pending_sweeps = []; self.sweep_count = 0; self.skipped_sweeps = 0
        self.release_tab = lambda hold, backend_node_id, followed=None: followed and self.emit(followed)      # lets a held Tab go (cdp.py `decide`), which tells of the move once it is made; a replay holds none, and tells what the run did
        self.scroll_as_nvda = scroll_as_nvda; self.ask_page = lambda page, message, backend_node_id=None: None      # the lists of the live page (asked.py); `ask_page` is cdp.py's, and a replay has no page to tell
        self.tell_at_work = lambda page, word: None      # cdp.py's too
        self.stats = {'askedElsewhere': 0, 'snapshots': 0, 'speechMs': 0.0, 'sweeps': [], 'keys': 0, 'focusEvents': 0, 'unresolvedFocus': 0, 'earlierTreeFocus': 0, 'lostEvents': 0, 'failedSweeps': 0, 'drawnUnread': 0, 'untoldTabs': 0}

    def release_closed(self, waiting):
        """Let go of each closed page that nothing more can be told of: none of its events still waits for a tree (`waiting`), and its last state has been handed to a sweep (`settle_states`)."""
        over = [number for number in self.closed - waiting if not (number in self.pages and self.pages[number].state)]
        for number in over: self.release(number)
        if over: gc.collect()      # NVDA's document objects hold each other in cycles

    def release(self, number):
        """Tell what `finish` would tell of the page, and keep nothing of it. A tree that waits for its sweep is the walk's, and goes with it."""
        page = self.pages.get(number)
        try:
            if page: self.tell_silent_tab(page); self.tell_held_focus(page); self.say_unseen_alerts(page)
            self.report_lost(number)
            if page: self.tell_dialogs(page)
        finally: self.forget_page(number)      # what could not be told is told by the caller's guard, and does not keep the page

    def forget_page(self, number):
        self.pages.pop(number, None)
        if self.doc_page == number: self.doc = None; self.doc_page = None
        self.typed.pop(number, None); self.modal_reports.pop(number, None); self.key_times.pop(number, None)
        self.moves_heard = collections.deque((e for e in self.moves_heard if e.get('page') != number), maxlen=self.moves_heard.maxlen)
        self.closed.discard(number); self.gone.add(number)

    def restart(self):
        """The browser was reached again (it was launched again, as it is when Playwright replaces a worker after a timeout): its numbers for nodes and pages begin again, so what was known
        of the pages is not about the ones that will come. Their states are swept first."""
        try:
            self.events_until(float('inf'), final=True)
            for page in self.pages.values(): self.tell_silent_tab(page); self.tell_held_focus(page); self.say_unseen_alerts(page)
            self.report_lost()
            for page in self.pages.values(): self.end_state(page, 'restart'); self.tell_dialogs(page)
        finally:      # what is known of the old browser's pages is of no use to the new one's, whatever failed above (A11-619); nor are the keys heard from them, under numbers that the new one's pages take (A11-968)
            self.gone.update(self.pages)
            self.pages = {}; self.doc = None; self.doc_page = None; self.closed = set()
            self.key_times = {}

    # ---- the end
    def finish(self):
        """A drain: what waits is told, the sweeps are made and the flags derived. It can be asked again: a record or a flag that was told is not told again. The totals."""
        self.events_until(float('inf'), final=True)
        for page in self.pages.values(): self.tell_silent_tab(page); self.tell_held_focus(page); self.say_unseen_alerts(page)
        self.report_lost()
        for page in self.pages.values(): self.end_state(page, 'finish'); self.tell_dialogs(page, going_on=True)
        for page in self.pages.values():
            if page.asked: self.stop_walk(page.asked, 'the run ended')
        while self.run_sweep() or self.sweeping: self.collect_sweeps(wait=True)      # the flags are derived from a run's records, every sweep's among them
        for f in flags.derive_flags(self.records, self.judged): self.emit(f)
        totals = self.totals()
        self.let_go()
        return totals

    def let_go(self):
        """What a drain has told is not kept for the next one (a long session is drained many times): the records its flags were derived from, and all of a page that has closed."""
        self.release_closed(waiting=set())
        speech = [*self.judged, *(r for r in self.records if r['kind'] == 'speech')]
        self.judged = flags.still_heard([s for s in speech if s['page'] in self.pages])
        self.records_gone += len(self.records); self.records = []
        for number in self.gone - set(self.pages): self.heard.pop(number, None)      # a browser launched again numbers its pages from the start: a number in use is not gone
        self.gone = set()
        for page in self.pages.values(): page.swept = dict(list(page.swept.items())[-KEPT_WALKS:])
        self.stats['sweeps'] = []      # a new list: the totals just taken hold the old one
        del self.driver.SPY.sequences[:]      # every reader of them takes its own start inside one call

    def records_made(self):
        """The records made so far, those a drain has let go too: what the history numbers a record by (history/hooks.py)."""
        return self.records_gone + len(self.records)

    def abandon(self, error):
        """`finish` failed with `error`: every state of a page that is not swept, and every walk that is waiting or is out with the sweeper, is told as `sweep-skipped`, so that a run that failed says which sweeps it did not
        make (A11-611), and counted in `failedSweeps`, as the sweeper's loss counts them (`lose_sweeper`). A run without sweeps has none to tell. What was counted so far is the totals."""
        if not self.sweeps: return self.totals()
        reason = f'the runtime failed before this state was swept: {error}'
        for page in self.pages.values():
            state, page.state = page.state, None
            if state and sweep_key(self.walked_for(page, state['snap'], state['trigger'])) not in page.swept: self.guarded(self.skip_state, page, state, reason)      # a tree that has a walk is told by it
        for walk in [*self.sweeping.values(), *self.pending_sweeps]:
            if walk.found is None and walk.not_made is None: self.stats['failedSweeps'] += 1; self.guarded(self.fail_walk, walk, reason)
        self.sweeping.clear(); self.pending_sweeps.clear()
        return self.totals()

    def guarded(self, tell, *args):
        """One record of an `abandon` that cannot be made does not keep the others from being: said, and gone on from."""
        try: tell(*args)
        except Exception as e: self.emit({'kind': 'error', 't': round(clock.time.time() * 1000), 'where': 'finish', 'message': f'{type(e).__name__}: {e}'})

    def totals(self):
        """What the run counted, as `finish` answers it and as `abandon` does when `finish` failed."""
        return {'snapshots': self.stats['snapshots'], 'speechMs': round(self.stats['speechMs']), 'sweepMs': self.stats['sweeps'], 'keys': self.stats['keys'], 'focusEvents': self.stats['focusEvents'],
                'unresolvedFocus': self.stats['unresolvedFocus'], 'earlierTreeFocus': self.stats['earlierTreeFocus'], 'skippedSweeps': self.skipped_sweeps, 'lostEvents': self.stats['lostEvents'],
                'failedSweeps': self.stats['failedSweeps'], 'drawnUnread': self.stats['drawnUnread'], **({'untoldTabs': self.stats['untoldTabs']} if self.stats['untoldTabs'] else {}), **({'askedElsewhere': self.stats['askedElsewhere']} if self.stats['askedElsewhere'] else {}),      # no key where there is none: a recording of before has the totals without it (test_replay_clock.py)
                'heard': sorted(self.heard.values(), key=lambda h: (h['t'] is None, h['t'] or 0, h['page']))}
