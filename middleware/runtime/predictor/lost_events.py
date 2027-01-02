"""The predictor (predictor.py): the events that no tree answers."""
import re

from .trees import without_fragment, moved_to, address_of, node_of_element
from .matching import tells_something, match_focus, of_another_document, held_before, focus_facts

NAMED_KEY = re.compile(r'[A-Z][A-Za-z0-9]+')      # `Tab`, `Escape`, `F5`: the DOM's names of keys that type nothing
MODIFIERS = (('ctrl', 'Control'), ('alt', 'Alt'), ('meta', 'Meta'), ('shift', 'Shift'))
AWAIT_TREE_MS = 6000      # how long after an event its page's first tree is still expected (what `Cdp.wait_for_first_reads` gives a read): a page closed before it was read gets none, and sweeps do not wait for it for ever


def lost_key(e):
    """The name a `lost` record gives a key press (A11-1153): the key's own, with its modifiers (`Tab`, `Shift+Tab`), and only `character` for one that types, so that no report holds what a test typed."""
    key = e.get('key') or ''
    if not NAMED_KEY.fullmatch(key): return 'character'
    return '+'.join([name for field, name in MODIFIERS if e.get(field) and name != key] + [key])


class LostEvents:
    """A part of `Predictor`: the events that no tree answers."""
    def answer_before_leaving(self, page, snap):
        """`snap` puts the page at another address, where what happened before is not looked for. What can be told against the last tree is told now (the Enter that follows a link, typically). A focus move that
        tree does not hold is never guessed at there: in the same document it goes with the page if `snap` holds its element (a router that focuses the view, then says where it is), is told now if an earlier tree has
        that element's own node (a menu that closed as its item moved the page), and else it waits."""
        same_document = snap['nodes'][0]['uid'] == page.root_uid
        waiting = []
        for e in self.events:
            if not self.left_behind(page, e, snap, same_document): waiting.append(e)
            elif e['e'] != 'focusin' or match_focus(page.last, e, last_resort=False): self.answer(page, e, final=False, may_wait=False)
            elif same_document and match_focus(snap, e, last_resort=False): waiting.append(moved_to(e, address_of(snap)))
            elif held_before(page, e)[1] is not None: self.answer(page, e, final=False, may_wait=False)
            else: waiting.append(e)
        self.events = waiting

    def answer_before_replacing(self, page, snap):
        """`snap` is a document that replaces the page's (a reload, at the same address). A focus move of the replaced document that still waits is told now against its trees, which the page still holds, when they hold its
        element, as `answer_before_leaving` does; else it is lost as `replaced`, and never guessed at in the new document. A move that does not know its document, or a tree that does not, is left as it is."""
        waiting = []
        for e in self.events:
            if e['e'] != 'focusin' or self.page_of(e) is not page or not of_another_document(e, snap): waiting.append(e); continue
            if node_of_element(page.last, e) is not None or match_focus(page.last, e, last_resort=False) or held_before(page, e)[1] is not None: self.answer(page, e, final=False, may_wait=False)
            else: self.lose_replaced(e)
        self.events = waiting

    def lose_replaced(self, e):
        """A focus move of a document that a reload replaced, and that is not told on the new one."""
        if 'tries' not in e and not e.get('counted'): self.stats['focusEvents'] += 1
        self.record_lost(e, 'replaced')

    def left_behind(self, page, event, snap, same_document):
        """Whether `event` happened on `page` before it came to the address of `snap`. In one document, that is also what happened at an address no tree was read at (a search box that writes each key into it)."""
        if without_fragment(event.get('url')) == without_fragment(address_of(snap)): return False      # its own address: `pageUrl` may still name the one before
        if self.page_of(event) is page: return True
        read_by = snap['t'] + snap.get('ms', 0)      # the tree is dated when its read began, and its address is the one the page had when it ended
        return same_document and event.get('page') == page.uid and page.last['t'] <= event['t'] <= read_by

    def awaiting_tree(self, now):
        """Whether a page may still be about to get the tree that an event of it waits for."""
        return any(abs(now * 1000 - e['t']) < AWAIT_TREE_MS and tells_something(e) and not self.page_of(e) for e in self.events)      # `abs`: a test may set the page's clock ahead (`page.clock`)

    def report_lost(self, number=None):
        """What was given up on, and what still waits and so can no longer be told (no loaded tree of its page at its address was spoken). A `lost` record for each event says what went and when, so that the test
        it happened in says so (format.ts). They are not added up here: one page can see several tests. With `number`, of that page alone."""
        of = lambda e: number is None or e.get('page') == number
        for e in [e for e in self.events if of(e) and 'tries' in e]: self.give_up(e)      # looked for in a tree of its page, which then went to another address
        waited = [(e, 'undelivered' if e.get('undelivered') else 'no-tree') for e in self.events if of(e) and 'tries' not in e]
        given_up = [lost for lost in self.unfound if of(lost[0])]
        self.events = [e for e in self.events if not of(e)]
        self.unfound = [lost for lost in self.unfound if not of(lost[0])]
        for e, cause in sorted(given_up + waited, key=lambda lost: lost[0]['t']):
            if tells_something(e): self.record_lost(e, cause)

    def record_lost(self, e, cause):
        """One `lost` record for an event that was not told, and what took it: the causes are `no-tree`, `undelivered`, `no-node`, `ignored` (`report_lost`), `replaced` (a reload took the move's document), `unanswered` (the browser never said which element took the focus), `not-echoed` (a key typed into the field that has the focus while its document is in browse mode, `hear_key`) and, for a focus move that was answered and then not told as a stop, `silent` and `same-node` (`answer_focus`)."""
        self.stats['lostEvents'] += 1
        self.emit({'kind': 'lost', 't': e['t'], 'url': e.get('pageUrl') or e.get('url'), 'event': e['e'], 'cause': cause, **({'key': lost_key(e)} if e['e'] == 'keydown' else {}), **({'reasons': e['axIgnored']} if cause == 'ignored' else {}), **(focus_facts(e) if e['e'] == 'focusin' else {})})

    def give_up(self, e, cause=None):
        """A focus move that cannot be told, for want of its element in a tree of its page unless `cause` says otherwise: counted, and reported with the rest of what was lost."""
        self.stats['unresolvedFocus'] += 1; self.unfound.append((e, cause or ('ignored' if 'axIgnored' in e else 'no-node')))

    def lose_unanswered(self, page, e):
        """A focus move the browser never explained. The focus has left the element it was on for one that is not known: what comes next is a new stop, the same element again too, and a Tab's own target is no longer waited for."""
        self.give_up(e, 'unanswered')
        page.reports_focus = True      # the page tells its focus moves: the tree's own focus, sampled, is not to speak for them
        page.focus_uid = page.focus_name = page.focus_sampled = page.tab_target = page.stepped_over = None
        page.focus_unknown = True      # NVDA is still where it was: no Tab is taken from its caret, and a key typed into a field has no echo (`on_key`)
        page.held = []
