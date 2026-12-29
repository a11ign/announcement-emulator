"""The predictor (predictor.py): making the sweeps and recording what they found."""
from sweeper import sweep_snapshot
import sweeper as sweeper_module
from . import clock
from .trees import sweep_key, tree_digest, content_nodes
from .walks import nearly_empty, about_state, Request, Walk, Retell
from .asked import Asked

PAGE_SWEEP_LIMIT = 6      # the most sweeps of one page's later states (a route, a dialog): each costs seconds on a real page, and a page can change state without end. A `load` is always swept, and is not counted


class Sweeps:
    """A part of `Predictor`: making the sweeps and recording what they found."""
    def schedule_sweep(self, page, snap, t, trigger, state=None, ended_by=None, about=None, fallback=None, at_rest=False):
        """`state` is the state of the page that ended, for a `load` or a route, and `ended_by` what ended it; `about` and `fallback` are given where a request is made again over another tree (`retried`). `at_rest`: the
        sweep is to be the last of the load's in the report (`sweep_at_rest`), so a tree that was walked already is told again."""
        if not self.sweeps: return
        walked = self.walked_for(page, snap, trigger)
        key = sweep_key(walked)
        if about is None: about = about_state(state, snap, ended_by) if state else {}
        request = Request(trigger, t, snap['t'], about)
        if key in page.swept:
            walk = page.swept[key]      # None: the limit refused this tree, which was told then. A load is never refused
            if walk is None:
                if trigger != 'load': return
            elif at_rest:
                if walk.digest == tree_digest(walked):
                    self.pending_sweeps.append(Retell(walk, request)); return
            elif not walk.owes(trigger): return
            elif walk.digest == tree_digest(walked): self.share_walk(walk, request); return
        if trigger != 'load':
            if page.later_sweeps >= PAGE_SWEEP_LIMIT:
                self.refuse_sweep(page, key, snap, request); return
            page.later_sweeps += 1
        fuller = state['fullest'] if state and trigger == 'load' and state['fullest'] is not snap else None
        page.swept[key] = walk = Walk(page, walked, request, key, fuller, fallback)
        self.pending_sweeps.append(walk)

    def refuse_sweep(self, page, key, snap, request):
        """The bound keeps this state of the page from being swept: told now, and not again for the same tree (`schedule_sweep`)."""
        page.swept[key] = None; self.skipped_sweeps += 1
        self.record_not_made(page.uid, snap['url'], request, f"this page already had {PAGE_SWEEP_LIMIT} sweeps of later states (the limit protects the run's time)")

    def share_walk(self, walk, request):
        """Record a walk for one more request."""
        walk.requests.append(request)
        if walk.not_made: self.record_not_made(walk.page_uid, walk.url, request, walk.not_made)
        elif walk.found: self.record_sweep(walk.found, request, ms=0)      # no time was spent on it: the walk was the dialog's

    def run_sweep(self):
        """One pending sweep, over the snapshot it was scheduled with: made here, or sent to the sweeper, which takes one at a time (`on_swept`)."""
        if self.sweeper_lost: self.lose_sweeper()
        if self.sweeping or not self.pending_sweeps: return False
        walk = self.pending_sweeps.pop(0)
        if isinstance(walk, Retell):      # not where that walk found next to nothing and a fuller tree's took its place (`retried`): its record comes later
            if walk.walk.page.swept.get(walk.walk.key) is walk.walk: self.share_walk(walk.walk, walk.requests[0])
            return True
        if isinstance(walk, Asked):
            self.sweep_count += 1
            self.send_walk(walk)
            return True
        snap, walk.snap = walk.snap, None      # the tree is not held for the life of the page
        self.sweep_count += 1
        if self.sweeper:
            self.sweeping[self.sweep_count] = walk
            try: sent = self.sweeper.send(self.sweep_count, snap)
            except Exception as e:      # a walk that was never sent has no result to wait for: it is told, and the caller's guard tells the exception (A11-688)
                del self.sweeping[self.sweep_count]; self.stats['failedSweeps'] += 1
                self.fail_walk(walk, f'the tree could not be sent to the sweeper: {type(e).__name__}: {e}'); raise
            if not sent: self.lose_sweeper()
            return True
        self.doc = None; self.doc_page = None      # the buffer in use is replaced; the next event builds its own
        self.record_walk(walk, sweep_snapshot(snap, self.nvda))
        return True

    def collect_sweeps(self, wait=False):
        """Records what the sweeper has sent back; with `wait`, until no sweep is out."""
        while self.sweeping:
            result = self.sweeper.next_result(wait)
            if result is None:
                if wait: self.sweeps_late()      # a wait that came back with nothing is one that ran out (`Sweeper.next_result`)
                return
            self.on_swept(result)

    def sweeps_late(self):
        """The walks that are out gave no result in SWEEP_WAIT seconds (A11-688): they are told as not made, and `finish` goes on. A sweeper that was sent a sweep and has not answered is stuck in it, and is ended and lost, since
        what is sent after it waits behind it. Walks the sweeper was never sent, which `run_sweep` no longer leaves out, are told alone and the sweeper goes on."""
        if self.sweeper.sent:
            message = f'no sweep result came within {sweeper_module.SWEEP_WAIT} s: the sweeper is ended, and the sweeps that waited for it are not made'
            self.sweeper.close(timeout=0)
            return self.lose_sweeper(f'the sweeper gave no result within {sweeper_module.SWEEP_WAIT} s', message)
        lost = list(self.sweeping.values()); self.sweeping.clear(); self.stats['failedSweeps'] += len(lost)
        self.sweeper_failed(f'{len(lost)} sweeps were out that the sweeper was never sent: they are not made')
        for walk in lost: self.fail_walk(walk, 'the sweep was never sent to the sweeper')

    def on_swept(self, result):
        """One result of the sweeper's: what a walk found, or why it has none; or that the sweeper has gone."""
        if result.get('gone'): return self.lose_sweeper()
        if 'ask' in result:
            self.walk_questions += 1
            walk = self.sweeping.get(result['id'])
            if walk is not None: self.walk_asks(walk, result)
            return
        walk = self.sweeping.pop(result['id'], None)
        if walk is None: return      # the answer to a sweep that was given up on (`sweeps_late`)
        if isinstance(walk, Asked): return self.walked(walk, result)
        if 'found' in result: return self.record_walk(walk, result['found'])
        self.stats['failedSweeps'] += 1
        self.sweeper_failed(f'a sweep failed: {result["error"]}')
        self.fail_walk(walk, f'the sweep failed: {result["error"]}')

    def lose_sweeper(self, reason='the sweeper process ended before this state was swept', said=None):
        """The sweeper takes and gives nothing more: the sweeps that are with it, and those that wait, are not made. Said once, as `said` or as the sweeper's end."""
        lost = [walk for walk in [*self.sweeping.values(), *self.pending_sweeps] if walk.found is None]
        self.stats['failedSweeps'] += len(lost); self.sweeping.clear(); self.pending_sweeps.clear()
        if not self.sweeper_lost: self.sweeper_failed(said or f'the sweeper has ended: {len(lost)} sweeps that waited for it are not made, nor is any after them')
        self.sweeper_lost = True
        for walk in lost: self.fail_walk(walk, reason)

    def sweeper_failed(self, message):
        self.emit({'kind': 'error', 't': round(clock.time.time() * 1000), 'where': 'sweeper', 'message': message})

    def fail_walk(self, walk, reason):
        """A walk that will not be made: each request of it is told so, and so is each that comes to it later (`share_walk`)."""
        if isinstance(walk, Asked): return self.stop_walk(walk, reason)
        walk.not_made = reason; walk.snap = None; walk.fullest = None
        if walk.fallback:      # the sweep of the fuller tree was asked for after one that was made: what that found is told
            found, request = walk.fallback; self.record_sweep(found, request, ms=0); return
        for request in walk.requests: self.record_not_made(walk.page_uid, walk.url, request, reason)

    def record_not_made(self, page_uid, url, request, reason):
        """A state of a page that has no sweep. Its own kind, and not a `sweep` without lists: a reader of the records takes any `sweep` for one that was made (agreement/measure.py)."""
        self.emit({'kind': 'sweep-skipped', 't': request.t, 'treeAt': request.tree_at, 'page': page_uid, 'url': url, 'trigger': request.trigger, 'reason': reason})

    def record_walk(self, walk, found):
        """What a sweep found, recorded for every request of its walk; the time it took is the first one's."""
        found = dict(found); ms = found.pop('ms')
        self.stats['sweeps'].append(ms)
        walk.found = {'page': walk.page_uid, 'url': walk.url, **found, 'tree': walk.tree}
        fullest, walk.fullest = walk.fullest, None      # not held for the life of the page
        if self.retried(walk, fullest): return
        for n, request in enumerate(walk.requests): self.record_sweep(walk.found, request, ms=ms if n == 0 else 0)

    def retried(self, walk, fullest):
        """A `load` that found next to nothing of a page that had a fuller tree (A11-606): that tree is swept in its place, once, and the result is the page's `load`. The first sweep is told by the second's `retried`,
        and is no record of its own. A walk that more than one request waits for (a dialog's, which the load shares) is told as it is, `nearlyEmpty` if it is: the dialog's record is of the tree it asked for."""
        page, request = walk.page, walk.requests[0]
        if fullest is None or len(walk.requests) != 1 or request.trigger != 'load': return False
        if not nearly_empty(walk.found, request.about) or tree_digest(fullest) == walk.digest: return False
        taken = page.swept.get(sweep_key(self.walked_for(page, fullest, 'load')))
        if taken is not None and not taken.owes('load'): return False      # the fuller tree has been swept for a state, and a request of a `load` is not told over it (`schedule_sweep`)
        if page.swept.get(walk.key) is walk: del page.swept[walk.key]      # the tree it was for is no longer swept
        swept = {'sweptNodes': walk.tree['content'], 'treeNodes': content_nodes(fullest)}
        self.schedule_sweep(page, fullest, request.t, 'load', about={**request.about, 'retried': swept}, fallback=(walk.found, request))
        return True

    def record_sweep(self, found, request, ms):
        nearly = nearly_empty(found, request.about) if request.trigger == 'load' else None
        self.emit({'kind': 'sweep', 't': request.t, 'treeAt': request.tree_at, 'trigger': request.trigger, **found, **request.about, **({'nearlyEmpty': nearly} if nearly else {}), 'ms': ms})

    def skip_state(self, page, state, reason):
        """A state of a page that was never scheduled for a sweep, told as one that has none."""
        request = Request(state['trigger'], state['t'], state['snap']['t'], about_state(state, state['snap'], 'finish'))
        self.record_not_made(page.uid, state['snap']['url'], request, reason)
        self.stats['failedSweeps'] += 1
