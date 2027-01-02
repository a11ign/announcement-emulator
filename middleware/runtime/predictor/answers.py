"""The predictor (predictor.py): answering a page's event from a tree."""
from .trees import by_uid, focus_node, node_of_element
from .keys import read_as_it_happened, next_focus_move, focus_has_left
from .off_screen import waits_for_scroll
from .matching import unanswered, match_focus, acts_on_the_focus, of_another_document, held_before, focused_within, grafted_focus
from .page import NEXT_MOVE, SCROLLING
from .focus_moves import PASSED_OVER_IN_BROWSE_MODE
from .tabs import takes_no_focus


DATE_AND_TIME_FIELDS = ('date', 'dateTime', 'inputTime')      # typed into, and Chromium's tree does not call them editable


def is_on_a_field(page):
    """Whether the focus the page was last told to have is on a field that is typed into."""
    node = by_uid(page.last).get(page.focus_uid)
    return bool(node and (node.get('state', {}).get('editable') or node.get('role') in DATE_AND_TIME_FIELDS))


class Answers:
    """A part of `Predictor`: answering a page's event from a tree."""
    def answer(self, page, e, final, may_wait=True):
        """Tell an event of a page. False for a focus move that a later tree may yet have the element of, `SCROLLING` for one that waits for the browser's scroll (unless `may_wait` is off: the page is leaving the address, and no later tree is of it)."""
        if e['e'] in ('focusin', 'keydown') and e.get('doc') is not None: page.heard_doc = e['doc']
        if e['e'] == 'focusin': return self.answer_focus(page, e, final, may_wait)
        if e['e'] == 'live': self.speak('live', e['t'], page, None, lambda: self.speak_live(e['text'], e['politeness']))
        elif e['e'] == 'observe': self.observed(page, e)
        elif e['e'] == 'native-dialog': page.dialogs.native(e['t'], e.get('type'))
        elif e['e'] == 'let-go': self.time_the_tab_from(page, e['t'])
        else: self.on_key(page, e)
        return True

    def answer_focus(self, page, e, final, may_wait=True):
        """The element's own DOM node answers first: in the newest tree, else in an earlier one, at once, for it was there and has gone, and waiting would tell the move after the ones that followed it. Only then
        is the newest tree asked by name (`match_focus`), so that a namesake is not taken for an element that has gone; at the last try by a guess.
        An earlier tree answers only where a tree was in force when the focus moved: else a tree read later would say what the focus moved on, and the move is given up (A11-597's Decisions)."""
        if 'tries' not in e and not e.get('counted'): self.stats['focusEvents'] += 1      # once for each move, however many trees it waits for
        e = focused_within(e)
        self.moved_after_the_tab(page, e)
        if of_another_document(e, page.last): self.record_lost(e, 'replaced'); return True      # held by cdp.py for the browser's answer while a reload replaced its document: no tree of the new one is where it happened
        if unanswered(e, page.last):
            self.lose_unanswered(page, e)
            return True
        if e.get('backendNodeId') is not None: page.reports_focus = True      # the browser has said an element took the focus: the tree's own focus, sampled, is not to speak for it while it waits for its node
        snap = self.tree_that_shows(page, e, may_wait=may_wait and not final)
        if snap is None: return NEXT_MOVE
        node = node_of_element(snap, e)
        if node is None:
            snap, node = held_before(page, e)
            if node is not None and e['t'] < page.first_read_end:      # it was there and has gone, and no tree shows what the focus moved on: not told, and no namesake in its place
                self.give_up(e)
                return True
        if node is None:
            last_try = final or e.get('tries', 0) >= 2
            if last_try: snap, node = grafted_focus(page, e)      # no tree has had the element by the last try (a menu shown only while it has the focus is in none): the browser's part of its tree at the move
        if node is None:
            snap, node = page.last, match_focus(page.last, e, last_resort=last_try)
            if node is None and not last_try: return False
        if node is None:
            self.give_up(e)
            return True
        page.reports_focus = True
        if takes_no_focus(node) and self.tab_target_of(page, snap, node, e) is None:      # NVDA's focus stays where it was: nothing moves, and there is no scroll to wait for
            sampled, page.focus_sampled = page.focus_sampled, None
            if sampled != 'told': self.tell_focus_not_taken(page, e['t'])      # `told`: the tree's own focus made this stop already (`sampled_focus`)
            return True
        if may_wait and not final and (self.awaits_reading(page, e) or 'reading' not in e and waits_for_scroll(page.trees, node, e)): return SCROLLING
        if snap is not page.last: self.stats['earlierTreeFocus'] += 1
        wanted = self.tab_target_of(page, snap, node, e)
        if wanted is not None and may_wait and not final and 'reading' not in e and waits_for_scroll(page.trees, wanted, {'t': e['t'], 'backendNodeId': e.get('backendNodeId')}): return SCROLLING      # NVDA's Tab focused the target, and the browser scrolls to it as it does to any focused element: what it shows of the target is told after it has
        page.stepped_over = None
        page.held = []      # the page's own event answers for the focus the trees held back: those trees may be of a later move than this one, and the page tells each move itself
        node, replaced = self.tab_override(page, snap, node, e)
        if replaced: return True      # the target is told in its place (`tab_override`)
        self.note_arrival(page, node)
        if node['uid'] == page.focus_uid:
            sampled, page.focus_sampled = page.focus_sampled, None
            if sampled == 'told': pass      # the tree's own focus told this element already (`sampled_focus`): the page's report of it is the same stop, not a second
            elif sampled == 'silent' and self.report_focus and node['role'] in PASSED_OVER_IN_BROWSE_MODE:      # the tree's own focus came first and has no `stop_if_silent`, having no event: the event makes the stop (A11-960)
                self.tell_move_or_lose_it(page, snap, node, e)
            else: self.record_lost(e, 'silent' if sampled == 'silent' else 'same-node')      # `silent`: the tree's own focus moved there and NVDA said nothing, so this report is the one stop and it is not told
        else:
            page.focus_sampled = None
            self.tell_move_or_lose_it(page, snap, node, e)
        return True

    def tree_that_shows(self, page, e, may_wait):
        """The tree the focus move `e` is looked for in first: the page's newest, but the one that was being read as the move was made where the tree after that one was read once the page's next move had taken the focus on,
        and so cannot show what this one did (A11-959). None to wait for that next move to be heard: its event follows the browser's answer, and can come after the tree it caused."""
        pair = read_as_it_happened(page.trees, e)
        if pair is None: return page.last
        over, after = pair
        if self.tab_target_of(page, over, node_of_element(over, e), e) is not None: return page.last      # NVDA's own Tab went elsewhere (`tab_override`): what is told is not the element that tree shows the focus on
        next_move = next_focus_move(self.moves_heard, e)
        if next_move is None: return None if may_wait and not e.get('awaited') and focus_has_left(after, e) else page.last
        return over if after['t'] >= next_move['t'] else page.last      # in one millisecond too: the move is what that tree was read for

    def on_key(self, page, event):
        """A trusted keydown, and the page let go where it holds it (`followNvdaFocus`), whatever hearing it raises."""
        try: self.hear_key(page, event)
        finally:
            if event.get('held'): self.release_tab(event.get('hold'), None)      # no change to a Tab that has had its answer (`follow_nvdas_focus`)

    def hear_key(self, page, event):
        """In focus mode on an editable field NVDA echoes a printable key; elsewhere the key is a command, and not modelled."""
        self.stats['keys'] += 1
        self.tell_silent_tab(page, before=event['t'], key=event)
        self.tell_focus_left(page, event)
        page.tab_at = None
        if event.get('key') == 'Tab': page.dialogs.tab(event['t'])      # the walk's step: the worker counts the Tab presses it sent
        page.tab_target = None
        if event.get('key') == 'Tab': page.stepped_over = None
        if event.get('key') == 'Tab' and not (event.get('ctrl') or event.get('alt') or event.get('meta')):
            page.tab_at = event['t']
            node = self.tab_from_the_caret(page, event)
            if event.get('held'): self.follow_nvdas_focus(page, event, node)
            if self.report_focus and not of_another_document(event, page.last): page.silent_tab = {'t': event['t'], 'nth': event.get('nth', 0), 'doc': event.get('doc'), 'shift': bool(event.get('shift')), 'tree': next((s for s in page.trees if s['t'] >= event['t']), None)}
        elif acts_on_the_focus(event): self.return_to_the_browsers_focus(page)
        self.note_escape(page, event)
        self.note_caret_to_top(page, event)
        if event.get('ctrl') or event.get('alt') or event.get('meta') or len(event.get('key') or '') != 1: return
        if page.focus_unknown:
            if (event.get('at') or {}).get('editable'): self.record_lost(event, 'unanswered')      # typed into a field NVDA was never brought to
            return
        self.document_for(page, page.last)      # a sweep may have used the buffer since the last event
        if not (event.get('at') or {}).get('editable'): return      # a command key: NVDA does not echo it either
        if not self.doc.b.passThrough:
            if is_on_a_field(page): self.record_lost(event, 'not-echoed')
            return
        import speech.speech
        self.speak('typed', event['t'], page, self.node_info(focus_node(page.last)), lambda: speech.speech.speakTypedCharacters(event['key']))
