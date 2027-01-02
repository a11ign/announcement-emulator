"""The predictor (predictor.py): the lists a test asked to have read from the live page (`readListsAsNvda`, the option `scrollAsNvda`; A11-1127). The walk is the sweeper's (lists_as_scrolled.py); this is between it and the page.

A call waits for the load to go quiet, as the load sweep does, and goes before the sweeps that wait. The walk's trees are its own: they open no state, keep no scrolled tree and speak nothing.
"""
from lists_as_scrolled import LINE, changes
from sweeper import SWEEP_GUARD, plan_of
from . import clock
from .clock import is_time
from .trees import index_children, address_of, without_fragment
from .read_again import keep_read_actions, keep_read_words
from .walks import Request

WALK_LIMIT = SWEEP_GUARD      # seconds one walk of the live page may take, the last guard: reaching it is recorded. A walk scrolls and reads for each of its moves, so a long page takes minutes (A11-1127)
QUIET_LIMIT = 10      # seconds a call waits at most for the load to go quiet, or for the page's first tree
READ_LIMIT = 30      # seconds a walk waits for the tree after a scroll: a read that failed leaves none, and the walk goes on over the tree in hand
AT_WORK_EVERY = 10      # seconds between the words that the runtime is at a call that has no question out (A11-1155): the helper gives up where it hears none (lists-as-nvda.ts `ANSWER_MS`)


class Asked:
    """One call of `readListsAsNvda`, and the walk it becomes. `found`, `not_made`, `fallback` and `snap` are what `Sweeps` reads of a walk (walks.py `Walk`)."""
    found = not_made = fallback = fullest = None

    def __init__(self, page, ident, t, since, age=None):
        self.page, self.page_uid, self.url, self.ident, self.t, self.since = page, page.uid, page.url, ident, t, since
        self.root = page.root_uid      # the document the call was made in
        self.requests = []; self.snap = self.tree = self.held = self.start = None      # `tree` is the last one read for the walk, `held` the last the sweeper was sent, `start` the one it began from
        self.number = None      # the number the sweeper was sent it under
        self.question = None      # the scroll the page has been asked for and not answered
        self.ahead, self.moved = [], False      # the nodes of the walk's question still to be scrolled to, and whether a scroll of it has moved the page or put it back
        self.after = None      # a tree read from this time on answers the question
        self.waiting = None      # when the wait for that tree began (`READ_LIMIT`)
        self.began = None      # when the walk, or the second of two, began (`WALK_LIMIT`)
        self.scrolls = self.reads = 0; self.stopped = None
        self.words_said, self.last_word = 0, since      # how often the helper has been told the runtime is at work, and when it last heard anything
        self.never_still = 0      # scrolls after which the page had not stopped at the helper's limit
        self.loaded_at = t - age if is_time(age) else None      # when the page had loaded, on its own clock in ms, by the age the call told (A11-1230)
        self.due = None      # when the wait the walk is in ends
        self.waiting_for = None      # the question of that wait
        self.kind_ages = {}      # {kind: [the box's age, the page's own]} in ms, at which each kind began
        self.unasked = None      # the last tree read since the walk's question was answered, which no question waits for


def box_age_passed(walk, now):
    """Whether the page has the age at which the box began its read-through or, with no ages for that, its first kind of list: the walk then waits no longer for the load to go quiet, which a page that never rests does not (18170; A11-1230)."""
    if walk.loaded_at is None: return False
    plan = plan_of(walk.page.url) or {}
    starts = [*(plan.get('starts') or {}).values(), *(plan.get('reads') or ())[:1]]      # the read-through's first line is before the first kind
    return bool(starts) and now * 1000 >= walk.loaded_at + min(starts)


class AskedLists:
    """A part of `Predictor`."""
    def on_asked(self, event, arrived=None):
        """`asked-lists`: a test calls. `asked-scrolled`: the helper has scrolled, or found nothing to scroll. `asked-left`: the helper waits no more."""
        if event.get('undelivered'): return
        page = self.pages.get(event.get('page'))
        if event['e'] == 'asked-scrolled': return self.walk_scrolled(page, event, arrived)
        if event['e'] == 'asked-left': return self.walk_left(page, event)
        if page is not None and page.asked or event.get('page') in self.calls or not (self.scroll_as_nvda and self.sweeps and self.sweeper):
            return self.ask_page(event.get('page'), {'id': event.get('id'), 'done': True})
        since = clock.time.time() if arrived is None else arrived
        if page is None: self.calls[event.get('page')] = (event.get('id'), event['t'], since, event.get('url'), event.get('age'))      # a call made before the page's first tree was here
        else: page.asked = Asked(page, event.get('id'), event['t'], since, event.get('age'))

    def start_walks(self, now, reading):
        """At an idle moment: a call whose page is quiet becomes a walk, and a walk that has gone on too long ends."""
        self.take_up_calls(now)
        for page in self.pages.values():
            walk = page.asked
            if walk is None: continue
            if walk.began is not None:
                if now - walk.began > WALK_LIMIT: self.stop_walk(walk, f'the walk reached its limit of {WALK_LIMIT} s')
                elif walk.due is not None and now >= walk.due: self.end_wait(walk)
                elif walk.after is not None and now - walk.waiting > READ_LIMIT: self.answer_walk(walk, None)
            elif not walk.requests and page.last is not None and (not (page.state or reading) or now - walk.since > QUIET_LIMIT or box_age_passed(walk, now)): self.queue_walk(walk)
            self.say_at_work(walk, now)

    def walk_is_at_work(self):
        """Whether a walk of a live page has the runtime's next word to wait for, and nothing of the page: no question is out, no tree is on its way, and it waits for no time of the page's. A test that holds the page's clock waits for it (page_clock.py)."""
        now = clock.time.time()
        return any(page.asked and page.asked.requests and page.asked.question is None and page.asked.after is None and not page.asked.stopped and not (page.asked.due or 0) > now for page in self.pages.values())

    def say_at_work(self, walk, now):
        """A call that waits, behind other sweeps or for the walk's next question, is told so: the helper cannot tell that from a runtime that has died. Not while a question is out, which the helper is at."""
        if walk.stopped or walk.question is not None or now - walk.last_word < AT_WORK_EVERY: return
        walk.words_said += 1; walk.last_word = now
        self.tell_at_work(walk.page_uid, {'id': walk.ident, 'atWork': walk.words_said})

    def take_up_calls(self, now):
        """A call made before its page had a tree is the page's once it has one, and is told as not made where none comes."""
        for number, (ident, t, since, _, age) in list(self.calls.items()):
            page = self.pages.get(number)
            if page is not None: page.asked = Asked(page, ident, t, since, age)
            elif now - since > QUIET_LIMIT: self.drop_call(number, 'the page was not read')
            else: continue
            self.calls.pop(number, None)

    def drop_call(self, number, reason):
        ident, t, _, url, _ = self.calls.pop(number)
        self.record_not_made(number, url, Request('asked', t, t), reason)
        self.ask_page(number, {'id': ident, 'done': True})

    def queue_walk(self, walk):
        page = walk.page
        self.sweep_at_rest(page, page.last)      # the load as it rests before the walk scrolls it: the walk's end keeps the first key from making this sweep, which the lists without the option hold (A11-935)
        walk.root = page.root_uid
        dialog = self.dialog_read_from(page, page.last)
        walk.snap = walk.tree = walk.held = walk.start = dict(page.last, **({'rootedAt': dialog} if dialog is not None else {}))
        walk.url = page.url
        walk.requests = [Request('asked', walk.t, page.last['t'])]
        self.pending_sweeps.insert(0, walk)

    def send_walk(self, walk):
        """`run_sweep`, for a walk of the live page."""
        snap, walk.snap = walk.snap, None
        walk.number = self.sweep_count; self.sweeping[walk.number] = walk; walk.began = clock.time.time()
        if not self.sweeper.send(walk.number, snap, asked=True): self.lose_sweeper()

    def walk_asks(self, walk, question):
        """The walk asks for the page to be scrolled to a node of its tree, or for a wait."""
        if walk.stopped: return self.sweeper.answer(walk.number, {'stop': walk.stopped})
        if question['ask'] == 'wait': return self.begin_wait(walk, question)
        if question['fresh']: walk.began, walk.tree, walk.held, walk.unasked = clock.time.time(), walk.start, walk.start, None      # the second walk holds the tree the first began from, and what changed is told against it
        walk.ahead, walk.moved = list(question['uids']), False
        self.scroll_next(walk, fresh=bool(question['fresh']))

    def begin_wait(self, walk, question):
        """The walk waits until the page has the age `atAge`, the box's at this kind (A11-1230) or line (A11-1267). One whose age has passed is begun at once, and so is every one of a call that told no age: a kind over
        the tree in hand, a line over the page as it was last read."""
        walk.waiting_for = question
        if walk.loaded_at is None: return self.end_line_wait(walk) if question['kind'] == LINE else self.sweeper.answer(walk.number, {'tree': None})
        due = (walk.loaded_at + question['atAge']) / 1000
        if clock.time.time() < due:
            walk.due = due
            return
        if question['kind'] == LINE: return self.end_line_wait(walk)
        self.note_kind_begun(walk)
        self.sweeper.answer(walk.number, {'tree': None})

    def note_kind_begun(self, walk):
        walk.kind_ages[walk.waiting_for['kind']] = [walk.waiting_for['atAge'], round(clock.time.time() * 1000 - walk.loaded_at)]

    def end_line_wait(self, walk):
        """A line scrolls nothing. What the page has changed by itself since its last read is read for this line, or taken up where it has been read (A11-1267). A read for each of the read-through's lines would take
        most of a walk."""
        walk.due = None
        if walk.unasked is None and self.ask_page(walk.page_uid, {'id': walk.ident, 'readChanges': True}): return self.await_tree(walk, int(clock.time.time() * 1000))
        snap, walk.unasked = walk.unasked, None
        self.answer_walk(walk, None if snap is None else taken(walk, snap))

    def end_wait(self, walk):
        """The page is read again: a question that says something moved, about a node that is in view, so that no element is handed over and nothing is scrolled to."""
        if walk.waiting_for['kind'] == LINE: return self.end_line_wait(walk)
        walk.due = None
        self.note_kind_begun(walk)
        walk.scrolls += 1; walk.question = {'n': walk.scrolls, 'uid': walk.waiting_for['uid'], 'fresh': False, 'movedBefore': True}; walk.after = None
        walk.ahead, walk.moved = [], True
        self.ask_page(walk.page_uid, {'id': walk.ident, **walk.question})

    def scroll_next(self, walk, fresh=False):
        """Asks the page for the next scroll of the walk's question. The helper is told whether more follow, after which no tree is read (cdp.py), and at the last whether an earlier one moved."""
        uid = walk.ahead.pop(0)
        walk.scrolls += 1; walk.question = {'n': walk.scrolls, 'uid': uid, 'fresh': fresh}; walk.after = None
        if walk.ahead: walk.question['more'] = True
        elif walk.moved: walk.question['movedBefore'] = True
        self.ask_page(walk.page_uid, {'id': walk.ident, **walk.question}, dom_node_of(walk.tree, uid))

    def walk_scrolled(self, page, event, arrived=None):
        walk = page.asked if page else None
        if walk is None or walk.question is None or event.get('id') != walk.ident or event.get('n') != walk.question['n']: return
        walk.last_word = clock.time.time()      # the question it answers was the last word
        if event.get('still') is False: walk.never_still += 1
        if event.get('url') and without_fragment(event['url']) != without_fragment(walk.url): return self.stop_walk(walk, 'the page navigated')      # no tree of another address is read while the walk holds the page
        if event.get('uid') != walk.question['uid']:      # a replay of a recording whose walk asked for another node (replay.py)
            self.stats['askedElsewhere'] += 1
            return self.answer_walk(walk, None)
        walk.moved = walk.moved or bool(event.get('moved') or walk.question['fresh'])
        if walk.ahead: return self.scroll_next(walk)
        if not walk.moved: return self.answer_walk(walk, None)
        # no later than the runtime heard of it: a page whose clock is a little ahead (`stamp_time`) would date the scroll after the one read it asks for
        self.await_tree(walk, event['t'] if arrived is None else min(event['t'], int(arrived * 1000)))

    def await_tree(self, walk, after):
        """The walk waits for a tree read from the time `after` on."""
        walk.after = after; walk.waiting = clock.time.time(); walk.reads += 1

    def walk_left(self, page, event):
        """The helper has left without `done`: the walk, or the call that has none yet, ends for that reason."""
        reason, number, ident = 'the test stopped waiting for the runtime', event.get('page'), event.get('id')
        call = self.calls.get(number)
        if call is not None and call[0] == ident: return self.drop_call(number, reason)
        walk = page.asked if page else None
        if walk is not None and walk.ident == ident: self.stop_walk(walk, reason)

    def answer_walk(self, walk, changed):
        walk.question = None; walk.after = None
        self.sweeper.answer(walk.number, {'tree': changed})

    def take_walk_tree(self, page, snap):
        """Whether `snap` is the walk's alone. Another document ends the call, as another address ends a walk that has begun, and the tree is the page's as any is."""
        walk = page.asked
        if walk is None: return False
        if walk.began is None: self.start_overdue(walk)
        self.say_at_work(walk, self.seen_now())      # a page that never rests has no idle moment to be told at
        if not walk.requests: return False      # a call that waits for quiet holds no tree yet
        if snap['nodes'][0]['uid'] != walk.root or walk.began is not None and without_fragment(address_of(snap)) != without_fragment(walk.url):
            self.stop_walk(walk, 'the page navigated')
            return False
        if walk.began is None: return False
        if walk.after is None:
            if walk.question is None: walk.unasked = snap      # read for a change of the page's own, which the walk takes up at its next line
            return True
        if snap['t'] < walk.after: return True
        walk.unasked = None
        self.answer_walk(walk, taken(walk, snap))
        return True

    def start_overdue(self, walk):
        """A page that goes on changing leaves the runtime no idle moment, at which calls are otherwise taken up and walks sent: one that has waited `QUIET_LIMIT` is, as a tree of its page comes."""
        now = clock.time.time()
        if now - walk.since <= QUIET_LIMIT and not box_age_passed(walk, now): return
        self.start_walks(now, reading=True)
        self.run_sweep()

    def stop_walk(self, walk, reason):
        """The walk will not be made: told as `sweep-skipped`, and the page's call is answered."""
        if walk.stopped: return
        walk.stopped = reason
        if walk.question is not None or walk.due is not None or walk.after is not None: walk.question = walk.due = walk.after = None; self.sweeper.answer(walk.number, {'stop': reason})
        if walk in self.pending_sweeps: self.pending_sweeps.remove(walk)
        self.record_not_made(walk.page_uid, walk.url, walk.requests[0] if walk.requests else Request('asked', walk.t, walk.t), reason)
        self.end_call(walk)

    def walked(self, walk, result):
        """What the walk found, or why it has none."""
        if walk.stopped: return      # told when it was stopped
        found = result.get('found')
        if found is None:
            self.stats['failedSweeps'] += 1
            self.sweeper_failed(f'a sweep failed: {result["error"]}')
            return self.stop_walk(walk, f'the sweep failed: {result["error"]}')
        if 'stopped' in found: return self.stop_walk(walk, found['stopped'])
        found = dict(found); ms = found.pop('ms')
        self.stats['sweeps'].append(ms)
        never_still = {'neverStill': walk.never_still} if walk.never_still else {}
        if walk.kind_ages and 'planned' in found: found['planned'] = {**found['planned'], 'kindAges': walk.kind_ages}
        self.record_sweep({'page': walk.page_uid, 'url': walk.url, **found, 'treeReads': walk.reads, **never_still}, walk.requests[0], ms)
        self.end_call(walk)

    def end_call(self, walk):
        if walk.page.asked is not walk: return
        walk.page.asked = None
        walk.page.quiet = walk.page.quiet_at_keyed_tree = None      # what the walk changed is not the load's to sweep again
        self.ask_page(walk.page_uid, {'id': walk.ident, 'done': True})


def dom_node_of(tree, uid):
    """The DOM node of the node `uid` of `tree`, or of the nearest node above that has one, or None."""
    nodes = tree['nodes']
    above = {child: node for node in nodes for child in node.get('childrenIx', ())}
    node = next((node for node in nodes if node['uid'] == uid), None)
    while node is not None and node.get('backendId') is None: node = above.get(node['ix'])
    return None if node is None else node['backendId']


def taken(walk, snap):
    """`snap` is the walk's tree from here on: what of it the walk is to take up (`changes`), or None."""
    index_children(walk.tree)
    keep_read_actions(walk.tree, snap); keep_read_words(walk.tree, snap)      # the walk's tree is NVDA's buffer
    if 'rootedAt' in walk.tree: snap = dict(snap, rootedAt=walk.tree['rootedAt'])
    changed = changes(walk.held, snap)
    walk.tree = snap      # what the next read is compared with, and where its scroll is asked for, sent or not
    if changed: walk.held = snap
    return changed
