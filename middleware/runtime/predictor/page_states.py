"""The predictor (predictor.py): a page's states: when one begins and ends, and which of its trees is swept."""
import math
from node_facts import RENDERED_WITHOUT_TEXT
from . import clock
from .trees import focus_node, scrolled_to, swept_nodes, sweep_key, listed_signature, read_by, tree_in_force
from .scrolling import with_what_scrolling_shows, with_swapped_buttons, unmet_walking_up, unmet_from_the_top, shown_only_by_a_scroll, shown_after_the_end, redrawn_banner, tree_of_the_redrawn_banner, further_swapped
from .modals import behind_a_modal_dialog, dialog_with_the_focus, dom_nodes_under, focused_dialog_uid, not_the_dialog_s_reading, not_what_nvda_reads, hides_the_page, takes_typing, still_shows, NO_MODAL_REPORT
from .quiet import quiet_of, taken_by_the_scroll, not_yet_back, scrolled_on, left_by_a_scroll
from .keys import KEY_READS, keys_pressed, two_keys_pressed, opened_at_the_focus, move_shown, tree_before_the_key
from .walks import rooted_record
from .page import kept_for_a_key

STATE_QUIET = 1.5      # seconds without a new tree after which the state of a page is taken as complete and swept
BUSY_HOLD = 10      # seconds a tree being read may hold a state open past its quiet (A11-875): a page that keeps a read wanted would otherwise be swept by the drain alone, and get no late sweep
LATE_SWEEPS = 1      # how many times a page whose `load` went quiet is swept again because it changed afterwards (A11-609): a page can change without end, and each sweep costs seconds on a real page
LATE_GROWTH_SWEEPS = 2      # how many more times, after those, it is swept again because it grew: a tree that lists something that no sweep of the load listed (A11-713). A page that is drawn in more than two bursts after its first quiet (walmart.com's assistant button, 4 s after its carousels) was left at the second; a page that only turns over what it shows (a carousel) lists nothing new and is not swept again


class PageStates:
    """A part of `Predictor`: a page's states: when one begins and ends, and which of its trees is swept."""
    # ---- sweeps
    def begin_state(self, page, snap, t, trigger):
        """A new state of the page (a document, a route): the one before it is over, and this one is swept when it is, or when it has been quiet."""
        self.end_state(page, 'route' if trigger == 'route' else 'document')
        page.quiet = page.quiet_at_keyed_tree = None      # a later tree is of this state's page, and not of the load's
        page.state = {'trigger': trigger, 'snap': snap, 't': t, 'seen': self.seen_now(), 'trees': 0, 'fullest': snap, 'last': snap}

    def keep_scrolled_trees(self, page, snap):
        """Keep, of the trees of the page's `load` read scrolled before the test's first key, the one furthest down (`Page.low`) and one of another depth (`Page.passed`) (A11-909). `passed` is the one whose banner is
        swapped furthest from the one the page had at its top (`Page.at_top`, `further_swapped`), where that is further than `low`'s (A11-1023)."""
        state = page.state
        loading = state and state['trigger'] == 'load' and not state.get('acted') and not keys_pressed(self.moves_heard, page.uid, state['t'], snap['t'])
        depth = scrolled_to(snap)
        if not ((loading or page.quiet) and depth > 0) or behind_a_modal_dialog(snap): return
        def further(tree, than): return page.at_top is not None and further_swapped(page.at_top, tree, than)
        if page.low is None or depth >= scrolled_to(page.low):      # of two at one place the later: it has what the page drew on getting there
            if page.low is not None and depth != scrolled_to(page.low) and not (page.passed and further(page.passed, page.low)): page.passed = page.low
            page.low = snap
        elif page.passed is None or (further(snap, page.passed) and further(snap, page.low)): page.passed = snap

    def dialog_read_from(self, page, snap):
        """The uid of the dialog that a `load` is read from in `snap`, else None for the page. It is the one that holds the focus (`dialog_with_the_focus`), but for two:
        one the test's keys may have put the focus in, after NVDA's reads: a key heard on the page before the focus the tree shows (`key_before_the_focus`). A tree's `why` does not tell it: a `keyup` is read where no key was pressed (18515). What was read before the first key stays (`keep_in_state`).
        one that is `aria-modal` over a page the tree still holds, with the focus in a field that takes typing (`takes_typing`). The worker holds its Escape for a dialog that was open when the capture began (`escapeHoldFor`), so NVDA reads that dialog,
        but not with the focus in such a field: there the worker presses Escape, which closes such a notice, and the page is what is read. A dialog once seen to be modal stays so after the page reports it closed, for the trees that still show it.
        NVDA gives a dialog a buffer of its own, modal or not (`ia2Web.findExtraOverlayClasses` gives it `WebDialog`, whose `_get_shouldCreateTreeInterceptor` is true in a page that has one; `ia2Web.py:513-514`, `behaviors.py:1026-1029`, NVDA 2026.3.2)."""
        dialog = dialog_with_the_focus(snap)
        if dialog is None or self.key_before_the_focus(page, snap): return None
        if not behind_a_modal_dialog(snap):
            if self.modal_reports.get(page.uid, NO_MODAL_REPORT).holds_focus: page.modal_dialogs.add(dialog['uid'])
            if dialog['uid'] in page.modal_dialogs and takes_typing(focus_node(snap)): return None
        return dialog['uid']

    def key_heard_before(self, page, t):
        """Whether a key was pressed on the page's document before `t`."""
        return any(pressed < t for pressed in self.keys_of_the_document(page))

    def keys_of_the_document(self, page):
        """When the keys of the page's document were pressed; one of a recording of before, which numbers no page, is of any page."""
        return [pressed for number in (None, page.uid) for pressed in self.key_times.get(number, ()) if page.keys_since <= pressed]

    def focus_moved_during(self, page, snap):
        """The time of the focus move `snap` shows that was made while it was read (`move_shown`), else None. It is kept on the page (`Page.moved_during_read`), as the tree arrives and as a move is heard after it: `moves_heard` holds only the newest moves, and a state may be swept after more of them."""
        moved = move_shown(self.moves_heard, page.uid, snap)
        if moved is not None: page.moved_during_read[snap['t']] = moved
        return page.moved_during_read.get(snap['t'])

    def key_before_the_focus(self, page, snap):
        """Whether a key was pressed before the focus `snap` shows was where it is. A tree is dated by the start of its read, and its focus is of the move made during the read, where one was (A11-1064: a Tab that came as
        a load was read put the focus in a cookie dialog, and the page was swept as that dialog). A key in the move's own millisecond came before it: a Tab's `focusin` has the key's time. A key that only moved the
        focus on within a dialog that had it already did not put it there (`had_the_focus_first`)."""
        moved = self.focus_moved_during(page, snap)
        if moved is None: return self.key_heard_before(page, snap['t'])
        pressed = self.keys_of_the_document(page)
        return any(t <= moved for t in pressed) and not self.had_the_focus_first(page, snap, min(pressed))

    def had_the_focus_first(self, page, snap, first_key):
        """Whether the dialog that holds the focus of `snap` had it before the key at `first_key`: in a tree whose read had ended by then, or by a move into it that was made while `snap` was read."""
        dialog = dialog_with_the_focus(snap)
        if dialog is None: return False
        seen = page.focused_dialogs.get(dialog['uid'])
        if seen is not None and seen < first_key: return True
        inside = dom_nodes_under(snap, dialog)
        return any(e['e'] == 'focusin' and e.get('page') in (None, page.uid) and snap['t'] <= e['t'] < first_key and e.get('backendNodeId') in inside for e in self.moves_heard)

    def walked_for(self, page, snap, trigger):
        """The tree that is walked, and that `Page.swept` knows a sweep by, where `snap` is asked for by `trigger`: a `load` with what the tree read furthest down shows beside it (`with_what_scrolling_shows`), so that
        a state that lists something only once that is added is not one that was swept without it, and with a button the scroll swaps for another as that other one (`with_swapped_buttons`). The tree also names what a walk up (`unmet_walking_up`) and a walk down from the top (`unmet_from_the_top`) do not meet, and carries the banner the scroll redraws (`redrawn_banner`), and says where NVDA's Control+End lands with the page at its top (`shownAfterTheEnd`) and which of its nodes NVDA wrote no text in there (`renderedWithoutTextAtTop`, which a part the scroll adds would unmark). A tree that is a modal dialog alone is read from the dialog, and nothing is added to it."""
        if trigger != 'load' or behind_a_modal_dialog(snap): return snap
        dialog = self.dialog_read_from(page, snap)
        if dialog is not None: return dict(snap, rootedAt=dialog, rooted=rooted_record(snap, dialog, self.keys_of_the_document(page), page.focused_dialogs.get(dialog)))
        if page.at_top is not None and scrolled_to(snap) and ('hiddenLineBreaks' in snap or 'hiddenLineBreaks' in page.at_top):      # NVDA reports a landmark before it scrolls there: what was not rendered is as the tree read at the top has it
            snap = dict(snap, hiddenLineBreaks=page.at_top.get('hiddenLineBreaks', []))
        low = page.low
        if low is None or low['nodes'][0]['uid'] != snap['nodes'][0]['uid'] or scrolled_to(low) <= scrolled_to(snap): return snap
        walked = with_what_scrolling_shows(with_swapped_buttons(snap, low), low, page.passed, page.at_top)
        banner = redrawn_banner(snap, tree_of_the_redrawn_banner(snap, low, page.passed), page.at_top)
        if banner: walked = dict(walked, redrawnBanner=banner)
        drawn_again = page.at_top is not None and snap['t'] > page.scrolled_at
        walking_up = unmet_walking_up(snap, low, page.at_top) if drawn_again else {}
        if walking_up: walked = dict(walked, unmetWalkingUp=walking_up)
        from_the_top = unmet_from_the_top(snap, low, walked)
        if from_the_top: walked = dict(walked, unmetFromTop=from_the_top)
        scroll_only = shown_only_by_a_scroll(snap, low, walked)
        after_the_end = shown_after_the_end(snap, walked, scroll_only)
        if after_the_end: walked = dict(walked, shownAfterTheEnd=after_the_end)
        without_text = [node['uid'] for node in snap['nodes'] if node.get(RENDERED_WITHOUT_TEXT)] if scroll_only else []
        return dict(walked, renderedWithoutTextAtTop=without_text) if without_text else walked

    def opened_by_the_keys(self, page, snap):
        """Whether a tree read for a key shows what the test's own keys opened, and not the page as it loaded: two keys had been pressed when its read began, and it shows something at the focus that the state's last
        tree did not. The first key's own read is still the page as it loaded (A11-740), and so is a page that only draws late, but a slow read after several Tabs shows the menu they walked into (A11-889). A state with no
        tree since its first (the count holds that one) is taken as it comes: that read may be all there is of what it loaded."""
        state = page.state
        return state['trees'] > 1 and two_keys_pressed(self.moves_heard, page.uid, state['t'], snap['t']) and opened_at_the_focus(snap, state['last'])

    def keep_in_state(self, page, snap):
        """A loaded tree of the page's state. The state is swept from the last of them, what a page has loaded by the time the test has moved on, unless that is a page behind a modal dialog and the one it would
        replace is not and the notice opened more than NOTICE_BEFORE_THE_READ_MS after the state began: the page is then still the tree before (A11-606: a notice that opens at the end of the test, as amtrak's and
        nationwide's do, is not what the fleet's NVDA reads). A notice that opens within that time is open when it reads, and replaces the page as any tree does (A11-686). The fullest tree is kept too, for a sweep that finds next to nothing (`retried`)."""
        state = page.state
        state['seen'] = self.seen_now(); state['read_in_flight'] = False; state['trees'] += 1; state['last'] = snap
        if not KEY_READS.isdisjoint(snap.get('why') or ()): state['key_read'] = True
        if len(swept_nodes(snap)) >= len(swept_nodes(state['fullest'])): state['fullest'] = snap
        began = state['t'] if state['trigger'] == 'load' else float('-inf')      # the fleet's clock is of the page's load: a route's notice is held as A11-606 held it
        if state['trigger'] == 'load':
            read_from = self.dialog_read_from(page, state['snap'])
            if read_from is not None and self.key_heard_before(page, snap['t']) and still_shows(snap, read_from): return      # NVDA had its buffer by then: wherever the key took the focus, the load is of that dialog for as long as it is open (A11-1042)
            if not_the_dialog_s_reading(snap, read_from, focused_dialog_uid(state['snap']), began): return
        if hides_the_page(snap, state['snap'], began): return
        taken = taken_by_the_scroll(state['snap'], snap) if state['trigger'] == 'load' else frozenset()
        if taken: state['gone'] = state.get('gone', frozenset()) | taken
        else:
            state['snap'] = snap
            if 'kept' in state: state['kept'] = kept_for_a_key(state['kept'], snap)

    def end_state(self, page, ended_by, key_at=math.inf):
        """The state is over: swept, and the record says what ended it (`document`, `route`, `quiet`, `restart` or `finish`). A `load` that ends quiet, or at a drain, with no key heard on its document is one a later tree may open again
        (`late_tree`, `sweep_at_rest`). One that ends quiet after a key is not: the walk kept the browser busy past the test's first key, and what the page shows by then may be what the test opened (A11-968).
        `key_at` is the time of a key whose arrival ends the state (`settle_before`): that key is not one that was pressed while the state was open."""
        state, page.state = page.state, None
        if not state: return
        late = state.get('late')
        made_before = late and sweep_key(self.walked_for(page, state['snap'], state['trigger'])) in page.swept      # a page that changed and changed back lists what it did, and is not swept again: it keeps its one late sweep
        self.schedule_sweep(page, state['snap'], state['t'], state['trigger'], state, ended_by)
        if late and not made_before: page.late_sweeps += 1
        open_to_later_trees = page.quiet if late else not self.key_heard_before(page, key_at)      # a late state's `quiet` was cleared by any key since it opened
        if state['trigger'] == 'load' and ended_by in ('quiet', 'finish') and self.sweeps and open_to_later_trees and not (late and made_before):
            page.quiet = quiet_of(state, self.dialog_read_from(page, state['snap']), page.quiet if late else None)      # a late sweep is the tree a later one is told apart from; a page the test has begun to act on (`page.quiet` cleared) is not swept again (A11-713)

    def late_tree(self, page, snap):
        """A tree of a page whose `load` went quiet and was swept: the page has changed since (A11-609). What the fleet's NVDA reads is the page some time after it loaded, and a widget that a page draws more than
        STATE_QUIET after its last change (a feedback form, a consent manager's panel, a late hydration) was in no sweep. A tree that lists something else than the swept one does, and is not a modal dialog that hides
        the page (one that opened more than NOTICE_BEFORE_THE_READ_MS after the `load`: within it the notice is the page the fleet reads, and opens the state again as any tree does, A11-686), opens the state again, once (LATE_SWEEPS), and then once more for each tree that lists something no sweep of the load listed, up to LATE_GROWTH_SWEEPS (A11-713): when it goes quiet in its turn, or the page is left, it is swept as the page's `load` again and says it is `late`. The first record has been told by then, and stays."""
        listed = listed_signature(snap)
        if scrolled_on(page.quiet, snap):
            page.quiet = page.quiet._replace(below=page.quiet.below | listed, gone=page.quiet.gone | (page.quiet.listed - listed)); return
        quiet = page.quiet
        if not_yet_back(quiet, snap): return
        found = listed | quiet.below
        if page.late_sweeps >= LATE_SWEEPS + LATE_GROWTH_SWEEPS or (listed == quiet.listed and found <= quiet.ever): return
        if page.late_sweeps >= LATE_SWEEPS and found <= quiet.ever: return      # after the first, only a page that has grown is swept again: one that lists what a sweep of its load has listed has turned over what it shows, or changed back (A11-713)
        if not_what_nvda_reads(snap, quiet): return      # (A11-606, A11-686, A11-935)
        page.state = self.late_state(snap, quiet)

    def late_state(self, snap, quiet):
        """The state of a `load` that is opened again by `snap`, to be swept as `late`."""
        return {'trigger': 'load', 'snap': snap, 't': quiet.t, 'seen': self.seen_now(), 'trees': 1, 'fullest': snap, 'last': snap, 'late': {'quietNodes': quiet.nodes}, 'kept': (snap,)}      # `kept`: the trees it was to be swept from, newest last (`end_before_the_key`)

    def rest_at_the_key(self, page, key):
        """A key of the test's is told: what the page rested on before it is swept (`sweep_at_rest`), and the `load` is not opened again. A tree read after the key can come first (A11-1079): a late state that such a
        tree left open goes back to what it held before the key, and where the tree was the key's own, which ends the rest itself, the `Quiet` it cleared is used once more here."""
        at_keyed_tree, page.quiet_at_keyed_tree = page.quiet_at_keyed_tree, None
        if at_keyed_tree:
            quiet, read_ended = at_keyed_tree
            if key['t'] <= read_ended: page.quiet = quiet      # a key pressed after that read ended is not the one the tree was read for
        if page.quiet and page.state and page.state.get('late'): self.end_before_the_key(page, key['t'])      # with no `quiet`, an earlier key has been here: the late state is from before that one
        before = tree_before_the_key(page, key)
        if before is not None: self.sweep_at_rest(page, before, key['t'])
        page.quiet = None

    def end_before_the_key(self, page, key_at):
        """An open late state whose tree had not been read by the key at `key_at` goes back to the last of its trees that had, and is dropped where it has none. It stays open: `sweep_at_rest` ends it where the tree
        before the key is one it sweeps, and where that is not (a late notice alone), the change the state was opened for is still swept."""
        state = page.state
        if read_by(state['snap'], key_at): return
        before = tree_in_force(state['kept'], key_at)
        if before is None: page.state = None
        else: state['snap'] = state['fullest'] = state['last'] = before

    def sweep_at_rest(self, page, snap, key_at=math.inf):
        """The test's first key has come to a page whose `load` went quiet, and `snap` is the tree before it: what the page rests on, and what NVDA had read by then. It is swept as a late `load` where it lists something
        other than the last sweep did, the late sweeps used up or not (A11-935: a slider that stops on its second slide after a round was reported on its fourth). Once a document: `quiet` is cleared by the key, and a load
        that ends after a key sets none (`end_state`, A11-968). `key_at` is when the key was pressed, where its report is what brought us here."""
        quiet = page.quiet
        if quiet and left_by_a_scroll(quiet, snap): snap = tree_in_force(quiet.rested, key_at)      # the page as it last was at rest where it was swept
        if not quiet or snap is None or listed_signature(snap) == quiet.listed or not_what_nvda_reads(snap, quiet): return      # a late state still open then ends as it would have
        page.state = None      # a late state still open: this tree is what it came to
        self.schedule_sweep(page, snap, quiet.t, 'load', self.late_state(snap, quiet), 'key', at_rest=True)
        page.quiet = quiet._replace(listed=listed_signature(snap))      # what the report's last sweep of the load now lists

    def seen_now(self):
        """When the tree in hand came; the clock's time for one that no one dated."""
        return clock.time.time() if self.arrived is None else self.arrived

    def settle_before(self, page, arrived, read_ms=0, key_at=math.inf):
        """Before a tree or a key of the page that came at `arrived` is handled: the state that had gone quiet before it is over, as it is when nothing waits to be handled (`main.idle`). Quiet is more than STATE_QUIET from
        the last tree's arrival to the start of this one's read; a read that was in flight by then, as this tree's own times or an idle moment (`settle_states`) show, holds the state for BUSY_HOLD at most. A predictor that
        is behind would otherwise find no page quiet, and sweep no load again (A11-959)."""
        if arrived is None or not page.state: return
        hold = BUSY_HOLD if page.state.get('read_in_flight') else min(read_ms / 1000, BUSY_HOLD)
        if arrived - page.state['seen'] - STATE_QUIET > hold: self.end_state(page, 'quiet', key_at)

    def settle_states(self, now, reading=False):
        """Sweep the states whose page has not changed for STATE_QUIET seconds. While the browser is `reading`, a tree may yet show that a page had not stopped: its state is held, for BUSY_HOLD at most (A11-875)."""
        for page in self.pages.values():
            if not page.state: continue
            quiet = now - page.state['seen']
            if quiet > STATE_QUIET + (BUSY_HOLD if reading else 0): self.end_state(page, 'quiet')
            elif reading and quiet > STATE_QUIET: page.state['read_in_flight'] = True
        self.start_walks(now, reading)

    def sweep_dialog(self, page):
        """The first tree at or after the page's report of a dialog that has a dialog in it."""
        if not page.sweep_wanted or page.last is None or page.last['t'] < page.sweep_wanted[1]: return
        if any(n['role'] in ('dialog', 'alertDialog') for n in page.last['nodes']):
            self.schedule_sweep(page, page.last, page.last['t'], page.sweep_wanted[0]); page.sweep_wanted = None
