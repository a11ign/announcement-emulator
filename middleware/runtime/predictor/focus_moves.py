"""The predictor (predictor.py): telling a focus move."""
from .trees import focus_node, node_of
from .keys import tabbed_to, turn_ended, typed_after
from .names import normal, redrawn, drawn_on_focus, named_on_focus, named_when_overridden, described_on_focus
from .as_at_focus import focused_on, with_number_selected, with_tab_selected, shown_on_focus, not_yet_shut, set_as_at_focus, set_grown_by_the_question, with_node_told, as_first_still
from .off_screen import off_screen_at_stop, focus_geometry, window_read
from .control_note import as_noted
from .tabs import takes_no_focus
from .page import SETTLE_MS

PASSED_OVER_IN_BROWSE_MODE = ('article', 'document')      # NVDA takes both for a DOCUMENT and says nothing of the focus of one that is not editable, in browse mode (`virtualBuffers/gecko_ia2.py` `_shouldIgnoreFocus`); an authored `role="article"` is an `article` here too, and is spoken (A11-960)


class FocusMoves:
    """A part of `Predictor`: telling a focus move."""
    def sampled_focus(self, page, snap, t, final=False):
        f = focus_node(snap)
        if page.nvda_focus is not None:
            if f is snap['nodes'][0]: return      # the browser's focus is still on the document: NVDA's stays where its Tab put it
            page.nvda_focus = None
        if takes_no_focus(f):      # NVDA's focus stays where it was, which may be a focus still held back. A Tab no `focusin` told is told here, once: later trees show the focus there still
            self.tell_in_turn(page, page.held)
            tab, page.silent_tab, page.held = page.silent_tab, None, []
            if tab is not None:
                self.tell_focus_not_taken(page, tab['t'])
                page.focus_sampled = 'told'      # a `focusin` that comes for it later is this stop
            return
        if f is not None and f['uid'] != page.focus_uid:
            page.silent_tab = None      # the tree's own focus moved: the move answers for the Tab
            if not final and self.hold_first_focus(page, snap, t): return
            held, page.held = page.held, []
            told = self.tell_in_turn(page, [*held, (snap, t)])
            page.focus_sampled = 'told' if told else 'silent'
        else:
            page.held = []      # the focus is back where it was: what was held is not the focus any more
            self.speak('state', t, page, self.node_info(f), lambda: self.doc.settle(acted=True, stayed=True))

    def tell_in_turn(self, page, foci):
        """Each focus the trees showed while it was held, in order, as it would have been told one by one. `foci`: (tree, time) pairs. Returns what the last move told."""
        told = None
        for snap, t in foci:
            node = focus_node(snap)
            if node is not None and node['uid'] != page.focus_uid: told = self.move_focus(page, snap, node, t)
        return told

    def hold_first_focus(self, page, snap, t):
        """Whether the tree's focus is the document's first, and is held back for the page's own `focusin`: a tree read for a mutation can come before the page's `focusin` and its Tab, and telling the skip link at once leaves
        NVDA's override (`tab_from_the_caret`) nothing to act on (A11-797). Where no event comes it is told, with the foci of the trees after it, at the first tree SETTLE_MS after the first that held it, or at the end."""
        if page.focus_uid != page.root_uid: return False
        if not page.held or focus_node(page.held[-1][0])['uid'] != focus_node(snap)['uid']: page.held.append((snap, t))
        return t - page.held[0][1] < SETTLE_MS

    def tell_held_focus(self, page, now_ms=None):
        """The focus that was held back for an event that did not come (`hold_first_focus`), told with the newest tree: at the end of a run, or once SETTLE_MS have passed with the page quiet."""
        if not page.held or page.last is None or page.reports_focus: return
        if now_ms is None or now_ms - page.held[0][1] >= SETTLE_MS: self.sampled_focus(page, page.last, page.held[-1][1], final=True)

    def move_focus(self, page, snap, node, t, in_dialog=False, event=None, diagnostics=None, judged_at=None):
        """NVDA's own event_gainFocus for `node`, as the focus of `snap`: the newest tree of the page, or an earlier one that still has the element. `event` is the page's `focusin` that told of the move, where it did:
        what it says of the element once it had the focus (its name, and whether the browser could scroll it to) is what a tree read before the move does not."""
        self.document_for(page, page.last)      # a sweep may have used the buffer: the one made anew is of the page as it is now
        typed_at = None if event is None else typed_after(self.typed, event)
        typed = typed_at is not None
        name = named_on_focus(snap, node, event, typed=typed) if event is not None or judged_at is None else named_when_overridden(snap, node)
        stale_before = event['t'] if name is not None and normal(node.get('name')) else None      # which of the later trees take `name` (`named_while_focused`)
        if event is not None and event.get('drawn', '') is None: self.stats['drawnUnread'] += 1      # the listener could not look: the move is told over the tree as it was read
        judged = event or judged_at      # `judged_at`: the time of the browser's own focus move, for a node NVDA's Tab focused that the browser's focus never reached: it has no `focusin` of its own, and the trees around that time say whether the browser could have scrolled to it
        offscreen = judged is not None and off_screen_at_stop(page.trees, node, judged, page.window)
        geometry = {'diagnostics': {'focusGeometry': focus_geometry(page.trees, node, event, offscreen)}} if self.report_focus and event is not None else {}
        if event is not None and 'atFocus' in event: diagnostics = {**(diagnostics or {}), 'atFocus': event['atFocus'].get('ended')}      # what ended the wait for the note of the focus
        if diagnostics and self.report_focus: geometry = {'diagnostics': {**geometry.get('diagnostics', {}), **diagnostics}}
        tree_at = None if snap is page.last else snap['t']
        if judged is not None: snap, node = not_yet_shut(page.trees, snap, node, judged)
        asked_live = None      # (the tree, the node) NVDA+Tab is told from, where that is not what the focus announcement is
        if event is not None:
            still = as_first_still(page.trees, snap, node, event)
            if set_grown_by_the_question(page.trees, node, event) or still[0] is not snap: asked_live = snap, node
            if still[0] is not snap: tree_at = still[0]['t']
            snap, node = set_as_at_focus(page.trees, *still, event)
        snap, node, before_repeat = self.read_the_focus(snap, node, event, typed_at, name=name, offscreen=offscreen, asked_live=asked_live)
        silent_is_a_stop = event is not None and (bool(event.get('frame')) or node['role'] in PASSED_OVER_IN_BROWSE_MODE)      # a frame's document (A11-627) or a focused article (A11-960): a stop NVDA says nothing on
        told = self.speak('focus', t, page, dict(self.node_info(node), inDialog=in_dialog), lambda: (self.doc.refresh(), self.doc.gain_focus()), report=True, tree_at=tree_at, **({'before_repeat': before_repeat} if before_repeat else {}), **({'stop_if_silent': True} if silent_is_a_stop else {}), **geometry)
        self.read_from(page.last)
        page.window = window_read(event) or page.window
        page.focus_uid, page.focus_name, page.focus_stale_before, page.focus_unknown = node['uid'], name, stale_before, False
        if told is not None: page.tab_stop = self.stop_the_page_may_drop(page, told, event)
        return told

    def read_the_focus(self, snap, node, event, typed_at, name, offscreen, asked_live=None):
        """Have the document read `snap` with the focus on `node`, as NVDA reads it for the focus announcement: (the tree, the node, and what has the document read NVDA+Tab's moment instead, or None where that is
        the same). A control has what the page noted at each moment (control_note.py `as_noted`): at NVDA's moment for the focus (`atFocus`, else the `focusin`'s own), and with the reading. `asked_live` is the (tree, node) NVDA+Tab's moment is made from, where it is not `snap` and `node`. The node returned has the name `name`, where one is given, unless the note has another."""
        def renamed(read, told_node): return (read, told_node) if name is None else with_node_told(read, told_node, dict(told_node, name=name))
        snap, node = renamed(snap, node)
        asked_of = (snap, node) if asked_live is None else renamed(*asked_live)
        def focused_in(read, told_node):
            focused = focused_on(read, told_node, offscreen=offscreen, described=described_on_focus(told_node, event), shown=shown_on_focus(event))
            if event is not None and tabbed_to([h for h in self.moves_heard if h.get('page') == event.get('page')], event): focused = with_number_selected(focused, told_node['uid'])
            focused = with_tab_selected(focused, told_node['uid'])
            return redrawn(focused, node_of(focused, told_node['uid']), drawn_on_focus(read, told_node, event))
        asked = None
        if event is not None:
            backend = event.get('backendNodeId')
            reading, noted = event.get('reading'), event.get('atFocus') or event
            turn_end = turn_ended(self.moves_heard, event)
            if self.report_focus: asked = as_noted(*asked_of, reading or noted, backend, typed_at, other=noted, turn_end=turn_end, earlier=event)
            snap, node = as_noted(snap, node, noted, backend, typed_at, other=reading, turn_end=turn_end, earlier=event)
        self.read_from(focused_in(snap, node))
        if asked is None or asked[1] == node: return snap, node, None
        again = focused_in(*asked)

        def before_repeat():
            self.read_from(again)
            self.muted(self.doc.refresh_in_place)
        return snap, node, before_repeat

    def tell_move_or_lose_it(self, page, snap, node, e):
        """The focus move the page's `focusin` `e` told of, to `node`; one that makes no stop is lost as `silent`."""
        if self.move_focus(page, snap, node, e['t'], in_dialog=bool(e.get('inDialog')), event=e) is None: self.record_lost(e, 'silent')
