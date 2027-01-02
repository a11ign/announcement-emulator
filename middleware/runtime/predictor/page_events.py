"""The predictor (predictor.py): a page's events, from their arrival until trees answer them."""
import itertools
from . import clock
from .clock import is_time
from .trees import without_fragment, trees_since
from .modals import ModalReport, NO_MODAL_REPORT
from .keys import MODIFIER_KEYS, tree_has_come, note_typed, is_typing, passed_focus_moves
from .matching import held_before
from .lost_events import lost_key
from .page import SETTLE_MS, LATE_FOCUS_MS, KEPT_TREES, TREES_OF_A_FOCUS, NEXT_MOVE, SCROLLING


class PageEvents:
    """A part of `Predictor`: a page's events, from their arrival until trees answer them."""
    arrivals = itertools.count()      # numbers the events in the order they are heard (`nth`), by which two of one millisecond are ordered (`came_after`)

    def hear(self, page, t, url, event=None):
        """What each page has given the predictor, counted as it arrives and kept outside `self.pages` (`restart` drops those): the `keydown` and `focusin` events of a page, with the time of the first event or tree it gave (A11-807).
        A page whose script is deaf gives trees and no events, which no count of what was told can show, since nothing was told: the middleware sets these against the keys the test pressed (`silence.ts`), in all and by each
        key's name (`byKey`, the names of `lost_key`), which shows one press of many that never came (A11-1162)."""
        if not isinstance(page, int) or isinstance(page, bool): return      # a recording of before names no page
        entry = self.heard.setdefault(page, {'page': page, 't': None, 'url': None, 'keys': 0, 'focusMoves': 0, 'byKey': {}})
        if is_time(t) and (entry['t'] is None or t < entry['t']): entry['t'] = t
        if url and (entry['url'] is None or entry['t'] == t): entry['url'] = url      # the address of the earliest time, and never an empty one over a good one
        kind = (event or {}).get('e')
        if kind == 'focusin': entry['focusMoves'] += 1
        elif kind == 'keydown':
            entry['keys'] += 1
            name = lost_key(event)
            entry['byKey'][name] = entry['byKey'].get(name, 0) + 1

    def drop_trees(self, page, now_ms):
        """Keep of the page's trees those a focus move may still be answered from: one that waits, or one that has not been told yet."""
        waiting = [e['t'] for e in self.events if e['e'] == 'focusin' and self.page_of(e) is page]      # one of an address the page has left has had its answer from these trees
        kept = trees_since(page.trees, min([now_ms - LATE_FOCUS_MS, *waiting]))
        # A move held for a reading that is due later is told from the trees of its focus, however many the page has had read since (A11-1234).
        held = [s for e in self.events if 'readingDue' in e and self.page_of(e) is page for s in trees_since(kept, e['t'])[:TREES_OF_A_FOCUS]]
        of_focus = {id(s) for s in held}
        page.trees = [s for s in kept[:-KEPT_TREES] if id(s) in of_focus] + kept[-KEPT_TREES:]

    # ---- what the page itself reports: the focus and the keys (cdp.py)
    def on_page_event(self, event, arrived=None):
        """A trusted `focusin` or `keydown` from a page. It waits for the first tree at or after its time: the tree is what NVDA's answer is made from.
        `closed` is the runtime's own (cdp.py): the page is gone, and is let go at an idle moment (`release_closed`)."""
        if event.get('e') == 'closed':
            page = self.pages.get(event.get('page'))
            if page and page.asked: self.stop_walk(page.asked, 'the page was closed')
            if event.get('page') in self.calls: self.drop_call(event.get('page'), 'the page was closed')
            return self.closed.add(event.get('page'))
        if event.get('e') in ('asked-lists', 'asked-scrolled', 'asked-left'): return self.on_asked(event, arrived)
        if event.get('e') == 'reading': return self.note_reading(event)
        if event.get('e') == 'at-focus': return self.note_at_focus(event)      # never one of `self.events`: an event of an unknown kind there is answered as a key
        if event.get('e') == 'reading-due': return self.note_reading_due(event)
        if event.get('frame') and not self.report_focus: return      # the document of a frame that took the focus itself (cdp.py): NVDA says nothing as it gets there, and only the agreement measure's NVDA+Tab has words for it
        self.hear(event.get('page'), event.get('t'), event.get('pageUrl') or event.get('url'), event)
        if not is_time(event.get('t')): return self.refuse_event(event)      # one event of a time that cannot be ordered would break every sort of `self.events` after it (A11-619): it never enters the list
        self.note_page_time(event['t'])
        if event.get('e') == 'alert': return self.note_alert(event)
        if event.get('e') == 'observe': self.note_modal(event)
        event['nth'] = next(self.arrivals)
        self.events.append(event); self.events.sort(key=lambda e: e['t'])
        note_typed(self.typed, event)
        if event['e'] in ('focusin', 'keydown'): self.hear_move(event)
        if event.get('readAtMove'): self.answer_from_the_trees_in(event)
        if event['e'] == 'keydown' and event.get('key') not in MODIFIER_KEYS: self.key_times.setdefault(event.get('page'), []).append(event['t'])
        if event['e'] == 'keydown':      # the test has begun to act on the page: what it draws from here may be of the test's own making, and is not the page as it loaded (A11-609)
            page = self.page_of(event)
            if page:      # told before the key's own tree is read
                self.settle_before(page, arrived, key_at=event['t'])
                self.rest_at_the_key(page, event)

    def answer_from_the_trees_in(self, event):
        """A move whose tree was asked for at the move (resolution.py `read_at_the_move`) may be told after that tree has come, and no other tree need follow: it is answered now if its page's newest is of its time."""
        page = self.page_of(event)
        if page is not None and page.last is not None and page.last['t'] >= event['t']: self.events_until(page.last['t'], early=True)

    def note_reading(self, event):
        """The page's reading for a stop (page_script.py `LISTENER`), put on the `focusin` it is of where that still waits, which is then told where its tree is in. One that has been answered already is left as it was. In
        agreement mode alone: a user's run tells a move as it did, whatever the page reads (`awaits_reading`)."""
        if not self.report_focus: return
        note_typed(self.typed, event)      # before the stop is told below (`typedNext`)
        waiting = self.waiting_focus(event)
        if waiting is None: return
        waiting['reading'] = event
        self.events_until(waiting['t'], early=True)

    def note_reading_due(self, event):
        """When the reading of a stop is to come, where NVDA+Tab was asked of it later than its page was still (page_script.py `__aeAskReading`, A11-1234): the move is held for it until then, and LATE_FOCUS_MS more."""
        waiting = self.waiting_focus(event)
        if waiting is not None: waiting['readingDue'] = event['t'] + event['ms']

    def note_at_focus(self, event):
        """The control's note at NVDA's moment for the focus announcement (page_script.py `LISTENER`), put on the `focusin` it is of where that still waits. A move already told was told from the `focusin`'s own note; no move
        waits for this one."""
        waiting = self.waiting_focus(event)
        if waiting is not None: waiting['atFocus'] = event

    def waiting_focus(self, event):
        """The `focusin` still to be answered that `event` is of, by its page and stop, or None."""
        return next((w for w in self.events if w['e'] == 'focusin' and w.get('page') == event.get('page') and w.get('stop') == event.get('stop')), None)

    def awaits_reading(self, page, event):
        """Whether the focus move `event` waits for its reading: in agreement mode alone, as NVDA says `off screen` for NVDA+Tab and no other question. The wait ends at the reading, at a later key or focus move of
        the page's (the page sends the reading ahead of the key that ends it) and at the page's closing."""
        if not self.report_focus or not event.get('stop') or 'reading' in event or page.uid in self.closed: return False
        heard = [e for e in self.events if e['e'] in ('focusin', 'keydown') and e.get('page') == event.get('page')]
        at = next((i for i, e in enumerate(heard) if e.get('stop') == event['stop']), None)
        return at is not None and at == len(heard) - 1

    def hear_move(self, event):
        """Keep a key or focus move in `moves_heard`, and in agreement mode say which told focus was no stop (`passed_focus_moves`): the record names it by its number (`nth`, which its speech record has too) and by its time, and `sameMs` says the move the focus went on to has that time too."""
        self.moves_heard.append(event)
        page = self.pages.get(event.get('page'))
        if page is not None and page.last is not None: self.focus_moved_during(page, page.last)      # a move told after its tree (A11-1064)
        if not self.report_focus or event['e'] != 'focusin': return
        heard = [e for e in self.moves_heard if e.get('page') == event.get('page')]
        for passed, rest in passed_focus_moves(heard, event):
            same_ms = {'sameMs': True} if rest['t'] == passed['t'] else {}
            self.emit({'kind': 'focus-passed', 't': event['t'], 'page': event.get('page'), 'url': passed.get('pageUrl') or passed.get('url'), 'stopAt': passed['t'], 'nth': passed.get('nth'), **same_ms})

    def note_modal(self, event):
        """Noted as the report arrives, and not as it is answered: a tree read after it must already be judged by it. A frame's report has no `shared`."""
        shared = event.get('shared')
        if shared: self.modal_reports[event.get('page')] = ModalReport(any(d.get('modal') and d.get('focusInside') for d in shared.get('open') or ()), event.get('t'))

    def forget_modal(self, number, t):
        """Drops a report of a document that is replaced, one dated by its last tree's time `t`: the new document's own can come ahead of its first tree."""
        told = self.modal_reports.get(number, NO_MODAL_REPORT).t
        if told is not None and told <= t: del self.modal_reports[number]

    def note_page_time(self, t):
        """The latest time the pages have given the predictor (a tree's, or an accepted event's), as the recording or the runtime dated it: what `refuse_event` dates its record by."""
        if is_time(t) and (self.page_time is None or t > self.page_time): self.page_time = t

    def refuse_event(self, event):
        """An event whose time is no number (cdp.py gives one a number before it comes here, so this is for a recording, or any other way in): not kept, and told once for each kind of event and address.
        The record is dated by the latest time the pages have given (`page_time`: a time the run was given, and never the replay's wall clock), so that a replay of the same recording tells the same time (A11-625); the wall clock only when nothing has been given yet."""
        key = (event.get('e'), event.get('pageUrl') or event.get('url'))
        if key in self.refused_events: return
        self.refused_events.add(key)
        t = self.page_time if self.page_time is not None else round(clock.time.time() * 1000)
        self.emit({'kind': 'error', 't': t, 'where': 'page-event', 'message': f'a {key[0]} event of {key[1]} was dropped: its time is {type(event.get("t")).__name__} {event.get("t")!r}, and not a number'})

    def page_at(self, url, uid=None):
        pages = [p for p in self.pages.values() if p.spoke_load and p.last is not None and uid in (None, p.uid) and without_fragment(p.url) == without_fragment(url)]
        return max(pages, key=lambda p: p.last['t']) if pages else None

    def page_of(self, event):
        """The page an event happened on. cdp.py numbers it (`page`), so that the events of a page that was never read are not told to the next one at the same address, which is another test's; a recording of before says only the address."""
        return self.page_at(event.get('pageUrl'), event.get('page')) or self.page_at(event.get('url'), event.get('page'))

    def page_typed_on(self, event):
        """The page of a character typed at an address no tree of it was read at (a search box that writes each key into the address, and a test that ends before the next tree): the event's own page, where its document
        is the one that page's last key or focus move came from. Another document is another page, and an event that does not say its document is not guessed at. Asked only when the event is to wait no longer
        (`events_until`, `final`): until then a tree at the new address may still come, and what happened there is told against it."""
        page = self.pages.get(event.get('page'))
        if not page or not page.spoke_load or page.last is None or not is_typing(event) or event.get('doc') is None: return None
        return page if event['doc'] == page.heard_doc else None

    def page_left(self, event):
        """The page of a focus move that is told after the page has gone to another address (cdp.py held it while the tree there was read), where a tree the page keeps has the element's own node."""
        page = self.pages.get(event.get('page'))
        return page if page and event['e'] == 'focusin' and held_before(page, event)[1] is not None else None

    def events_until(self, t, final=False, early=False):
        """Answer the page's events that happened by `t` (all of them at the end), each against the newest tree of its page. A focus the tree does not have yet is tried again with the next tree.
        `early`: asked as a reading came and not a tree, so a focus the tree does not have has had no new try."""
        waiting, stopped, behind = [], set(), set()      # `behind`: the pages with an event still waiting: a move is not told before what happened ahead of it
        for e in self.events:
            page = self.page_of(e) or self.page_left(e) or (self.page_typed_on(e) if final else None)
            needs_tree = e['e'] in ('focusin', 'keydown')
            unread = page is not None and needs_tree and not final and not tree_has_come(page, e, t, page.uid in behind)
            if page is None or unread or page.uid in stopped:
                if page is not None: behind.add(page.uid)
                waiting.append(e); continue      # what happens after a focus move that waits for the browser's scroll waits too: NVDA is told a page's events in the order they happened (a key typed after the Tab is typed into the field the Tab came to)
            told = self.answer(page, e, final)
            if told is SCROLLING or told is NEXT_MOVE: waiting.append(dict(e, counted=True, **({'awaited': True} if told is NEXT_MOVE else {}))); stopped.add(page.uid)
            elif not told: waiting.append(dict(e, tries=e.get('tries', 0) + (0 if early else 1)))
        self.events = waiting

    def unread_since(self, now):
        """A page -> the time of its focus move whose reading may still come: that move is not answered without it, nor is what happened after it. Not of a move older than LATE_FOCUS_MS."""
        since = {}
        for e in self.events:
            page = self.page_of(e) if e['e'] == 'focusin' and e.get('readingDue', e['t']) >= now * 1000 - LATE_FOCUS_MS else None
            if page is not None and self.awaits_reading(page, e): since[e.get('page')] = e['t']
        return since

    def settle_events(self, now):
        """Answer the events that have waited SETTLE_MS for a tree, with the newest one of their page."""
        cutoff, unread = now * 1000 - SETTLE_MS, self.unread_since(now)
        kept = lambda e: e['t'] >= min(cutoff, unread.get(e.get('page'), cutoff))
        keep, self.events = [e for e in self.events if kept(e)], [e for e in self.events if not kept(e)]
        self.events_until(float('inf'), final=True)
        self.events += keep; self.events.sort(key=lambda e: e['t'])
        for page in self.pages.values(): self.tell_held_focus(page, now * 1000)
        for page in self.pages.values(): self.drop_trees(page, now * 1000)      # a page that has stopped changing holds on to none for ever
        self.release_closed(waiting={e.get('page') for e in keep})

    def tell_dialogs(self, page, going_on=False):
        """The dialogs the page opened and closed since its document began, or since the last drain, as the `dialogs` record and the marks of what the fleet's watch cannot see (dialog_events.py). Told as the document ends or at a drain
        (`going_on`: the document stays), as the last `focusMovedIn` is only known then."""
        for record in page.dialogs.flush(page.uid, page.url, going_on): self.emit(record)

    def observed(self, page, e):
        """Dialogs that are open and error messages that are showing, as the page reports them when they change: the ones not reported before are new."""
        page.dialogs.report(e['t'], e.get('shared')); page.dialogs.frame(e['t'], e.get('frameDialogs'))
        for kind, items in (('dialog', e['dialogs']), ('error', e['errors'])):
            for item in items:
                key = (kind, item['tag'], item['id'], tuple(item['names']), item.get('text'))
                if key in page.observed: continue
                page.observed.add(key)
                if kind == 'dialog': page.sweep_wanted = ('dialog', e['t']); self.sweep_dialog(page)      # a dialog is a state of the page: swept when a tree shows it
                self.emit({'kind': 'observe', 'what': kind, 't': e['t'], 'page': page.uid, 'node': {'role': item['tag'], 'name': (item['names'] or [None])[0], 'uid': None}, 'text': item.get('text') or (item['names'] or [''])[0]})
