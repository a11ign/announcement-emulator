"""The structure sweep of a live page, scrolled as NVDA's quick-navigation jumps scroll it (A11-1127, rules.md `sweep-scroll`): the option `scrollAsNvda`, made in the sweeper's process (sweeper.py `serve`).

NVDA says a target from the buffer as it stands, then scrolls it into view (browseMode.py `_quickNavScript`: `item.report()`, `item.moveTo()`, whose `_set_selection` calls `obj.scrollIntoView()`), and looks for
the next in what the page has become. So NVDA's own walk (q3/sweep.py) goes over a session whose `scroll` asks the runtime to have the page scrolled, and the tree it goes on over is the one read after that.
The walk asks `{ask: 'scroll', uids, fresh}`, the page being scrolled to the node, and is answered: `{tree: <what changed> | null}` or `{stop: why}`. `fresh`: the page is put back where it
stood before it is scrolled, and the whole tree is told. Each question is of one node, and is asked at the caret move
that scrolls: a jump's, and each of the read-through's, which goes on over the page as its own scrolls left it (A11-1267).
Where the page's plan has `starts` (the page's age at which the box began each kind, agreement/sweep_plans.py; A11-1230), the walk also asks `{ask: 'wait', kind, atAge, uid}` before each kind, and is answered when the
page has that age, with the tree as it then is; for a kind whose age has passed, at once, and with none. `uid` is the node last scrolled to, which is in view: nothing is scrolled to. Only the walk under the plan waits.
Lists and frames begin with Escape and Control+Home, which scroll the page, and the box pressed those earlier: where the plan has their ages (`anchors`, A11-1252), such a kind is waited for twice, ahead of its anchor keys
and again ahead of its first quick-navigation key, so that what a page takes away a while after a scroll to its top is gone by the walk as it was on the box.
Where the plan has `reads`, the read-through asks the same ahead of each line, with the `kind` `line` (A11-1267). Its answer holds a tree only where the page has changed since the walk last heard of it.

None of the rules that guess what a scroll changed is applied (predictor/scrolling.py): the page says what it changed.
"""
import time

from predictor.nvda import SweepSession
from sweeper import SWEEP_GUARD, WALK_LISTS, as_walked, census_of, plan_of, read_through_of, walk_mark

SAID_BY_NO_KEY = ('location', 'unclippedLocation', 'clippedBy', 'clippedShut', 'offscreen')      # what a scroll moves and no quick-navigation key says: a box, what cuts it off (read for a focus move alone) and whether it is in the window (rules.md `sweep-scroll`)
WAIT_ALLOWED = 4      # seconds of the computer's clock that one second waited for on the page's is allowed: a held clock moves in drawn steps (moments.ts `ALLOWED_PER_PAGE_MS`)
LINE = 'line'      # the `kind` of a wait ahead of a line of the read-through (A11-1267), which reads the page only where it has changed (predictor/asked.py)
CUT_SHORT = ('budget', 'cap')      # a direction of a planned walk that ended on its steps: its list is not the whole of the kind
UNFINISHED = (*CUT_SHORT, 'deadline', 'error', 'focusModeStuck', 'channelReset')      # and one that the clock or a failure ended: none of these lists stands for the page's
LIST_OF = {**WALK_LISTS, 'frame': 'frames'}      # the list each walk makes; `as_walked` never sweeps the frames again, so `WALK_LISTS` does not name them


def what_a_list_says(node):
    """`node` without what `SAID_BY_NO_KEY` names."""
    said = {key: value for key, value in node.items() if key not in SAID_BY_NO_KEY}
    if 'state' in said: said['state'] = {key: value for key, value in said['state'].items() if key not in SAID_BY_NO_KEY}
    return said


def changes(before, after):
    """What of the tree `after` differs from `before`, for the walk to take up (`applied`), or None where nothing a list can say has changed: `{count, nodes: [[place, node]], tree}`.
    `before` is the tree the walk holds: a node that moved while nothing was sent has its old box there, so it is sent with the next change."""
    old, new = before['nodes'], after['nodes']
    if len(old) == len(new) and before.get('focusIx') == after.get('focusIx') and all(what_a_list_says(a) == what_a_list_says(b) for a, b in zip(old, new)): return None
    return {'count': len(new), 'nodes': [[place, node] for place, node in enumerate(new) if place >= len(old) or old[place] != node], 'tree': {key: value for key, value in after.items() if key != 'nodes' and not key.startswith('_')}}


def applied(snap, changed):
    """The tree `changes` was made from, from `snap` and what it gave."""
    nodes = snap['nodes'][:changed['count']] + [None] * (changed['count'] - len(snap['nodes']))
    for place, node in changed['nodes']: nodes[place] = node
    return {**changed['tree'], 'nodes': nodes}


class LiveSession(SweepSession):
    """A sweep's session whose scrolls reach the page. A node has one number through the whole walk: the walk names the nodes it scrolls to by that number, and each read of a tree numbers its
    nodes afresh. A node keeps the number it had first, and a new one takes a new number."""
    def __init__(self, snap, ask):
        super().__init__(snap)
        self.ask = ask; self.numbers = {}; self.uids = {}; self.live = False; self.stopped = None; self.fresh = False; self.asked = 0; self.last_uid = None

    def dump(self):
        nodes, focus_ix = super().dump()
        number = {}
        for node in nodes:
            uid = node['uid']
            if uid not in self.numbers:
                first = node['ix'] if node['ix'] not in self.uids else max(self.uids) + 1
                self.numbers[uid] = first; self.uids[first] = uid
            number[node['ix']] = self.numbers[uid]
        def renumbered(node):
            out = {**node, 'ix': number[node['ix']]}
            for key in ('childrenIx', 'labelledByIx', 'detailsIx', 'labelForIx'):
                if key in node: out[key] = [number.get(i, -1) for i in node[key]]
            return out
        return [renumbered(node) for node in nodes], number.get(focus_ix, -1)

    def scroll(self, ix):
        """Whether the page, scrolled to the node `ix`, gave a tree to go on over."""
        if not self.live: return self._refuse('scroll')
        if self.stopped: return False
        self.asked += 1
        self.last_uid = self.uids[ix]
        answer = self.ask({'ask': 'scroll', 'uids': [self.last_uid], 'fresh': self.fresh})
        self.fresh = False
        return self._take(answer)

    def wait_until(self, kind, age):
        """Whether waiting, ahead of the walk of `kind`, until the page has the age `age` in ms gave a tree to go on over."""
        if self.stopped: return False
        return self._take(self.ask({'ask': 'wait', 'kind': kind, 'atAge': age, 'uid': self.last_uid}))

    def _take(self, answer):
        """Whether the runtime's `answer` holds a tree to go on over, which is then the session's."""
        if answer.get('stop'): self.stopped = answer['stop']; return False
        if not answer.get('tree'): return False
        self.snap = applied(self.snap, answer['tree'])
        return True


def walk_as_scrolled(snap, modules, ask):
    """What the walk of the live page finds, `snap` being the tree in force: the keys of a sweep's record (sweeper.py `sweep_snapshot`), or `{stopped: why}`.
    Under a step plan the plan's walk is made first, and is the only one where none of its directions ended on its steps; else a second walk is made from the same start."""
    started = time.perf_counter()
    plan = plan_of(snap.get('url'))
    held = {'caps': dict(plan['caps']), 'forward': dict(plan.get('forward') or {}), **{k: dict(plan[k]) for k in ('head', 'meet') if k in plan}} if plan else None
    planned = None
    if held:
        planned = one_walk(snap, modules, ask, held, fresh=False, starts=plan.get('starts'), reads=plan.get('reads'), anchors=plan.get('anchors'))
        if 'stopped' in planned: return planned
    if planned and not any(stop in CUT_SHORT for stops in planned['stops'].values() for stop in stops): whole = planned
    else:
        whole = one_walk(snap, modules, ask, None, fresh=bool(held))
        if 'stopped' in whole: return whole
        if planned and plan.get('starts'): whole = with_finished_kinds(whole, planned)
    again = {'listedAgain': True} if plan and plan.get('starts') and whole is not planned else {}      # the lists outside `planned` are then of a walk that waited for none of the starts
    told = {'planned': {'plan': held, **{key: planned[key] for key in ('readThrough', 'lists', 'walks', 'errors')}, **again}} if planned else {}
    return {**whole, **told, 'ms': round((time.perf_counter() - started) * 1000)}


def with_finished_kinds(whole, planned):
    """`whole`, the second walk, with the list of each kind that `planned` walked to its end: that walk alone was made at the box's ages, and the second is there for the kinds it cut short (A11-1252)."""
    finished = [kind for kind, stops in planned['stops'].items() if not any(stop in UNFINISHED for stop in stops)]
    def taken(key, names): return {**whole[key], **{name: planned[key][name] for name in names}}
    lists = [LIST_OF[kind] for kind in finished]
    return {**whole, 'lists': taken('lists', lists), 'counts': taken('counts', lists), 'stops': taken('stops', finished), 'walks': taken('walks', finished)}


def one_walk(snap, modules, ask, plan, fresh, starts=None, reads=None, anchors=None):
    """The read-through over `snap` and then the sweeps, both over the page as they scroll it. A tree read `fresh` is one the page was put back for, which the first scroll of the read-through asks.
    `starts` are the page's ages at which the kinds begin, `anchors` those at which the anchor keys of a kind that has them are pressed, and `reads` those at which the read-through comes to each line (`wait_until`)."""
    latest = max([*(starts or {}).values(), *(reads or ())], default=0)      # the last age that is waited for
    deadline = time.time() + SWEEP_GUARD + WAIT_ALLOWED * latest / 1000
    session = LiveSession(snap, ask)
    session.live, session.fresh = True, fresh
    def wait_for_line(doc, step):
        if step < len(reads) and session.wait_until(LINE, reads[step]): doc.refresh_in_place()
    _, doc, walker, reading = read_through_of(snap, modules, deadline - time.time(), session=session, **({'before_line': wait_for_line} if reads else {}))
    if session.stopped: return {'stopped': session.stopped}
    anchors = anchors or {}
    def wait_for(kind, ages):
        if kind in ages and session.wait_until(kind, ages[kind]): doc.refresh_in_place()
    def ahead_of_kind(kind): wait_for(kind, {**starts, **anchors})
    def after_anchor(kind):
        if kind in anchors: wait_for(kind, starts)
    waits = {'before': ahead_of_kind, 'after_anchor': after_anchor} if starts else {}
    structure, marks = modules.sweep.structure_sweep(walker, deadline, leaf_walks=True, **({'plan': plan} if plan else {}), **waits)
    census = census_of(doc)
    if session.stopped: return {'stopped': session.stopped}
    kept = {key: value for key, value in snap.items() if key == 'nodes' or key in ('focusIx', 'url', 'title', 'viewport', 'sel', 'rootedAt', 'hiddenLineBreaks')}
    structure, marks, errors = as_walked(kept, modules, deadline, structure, marks, walker.errors, plan)      # the landmarks' words are of the tree with its line breaks (A11-1101), which no scroll is part of
    return {'lists': structure, 'counts': {k: len(v) for k, v in structure.items()}, 'census': census, 'keys': walker.actions, 'errors': errors, 'readThrough': reading,
            'stops': {m['type']: [m['prevStop'], m['nextStop']] for m in marks}, 'walks': {m['type']: walk_mark(m) for m in marks}, 'notDelivered': len(session.refused), 'scrolls': session.asked}
