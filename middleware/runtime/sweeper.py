"""The structure sweep of one tree (q3/sweep.py, the leaf sweeps walking as protocol 32's do), and the process of its own that the runtime runs it in (A11-598). A sweep holds Python's lock for seconds, and on a large page for minutes: in the
runtime's own process that is time in which no tree is read, so a page that is closed meanwhile has no prediction.

    python -I sweeper.py
stdin:  {"id": n, "snap": {...}}                       one sweep a line
stdout: {"id": n, "found": {...}} or {"id": n, "error": "..."}

It boots an NVDA of its own, as the runtime does, and ends when its stdin does: after CHILD_END_WAIT seconds, even in the middle of a sweep, so that a runtime that was killed leaves no sweeper behind (`read_input`).
`Sweeper` is the runtime's side of it.
"""
import atexit, json, os, queue, signal, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)      # `python -I sweeper.py` does not have it, and the predictor's modules are imported from it
from predictor.nvda import SweepSession, boot_nvda
from predictor.speech_state import start_from
from predictor.trees import with_parts, without_elements, rendered_without_text
from predictor.walks import OUTSIDE_ROLES
QUIT_WAIT, TERM_WAIT = 1.5, 0.5      # seconds a sweeper is given to end by itself, and then when told to; the middleware kills the runtime 3 s after it says quit (runtime.ts), and must find it gone
SWEEP_GUARD = 900      # seconds one sweep job (the reading, the sweeps and a planned sweep) may take before its clock ends it. A last resort, far above the longest complete sweep found (108 s): what ends a walk is its step limit, or the walk is as long as the machine is fast (A11-816)
SWEEP_WAIT = SWEEP_GUARD + 60      # seconds a sweep that was sent may take to answer before a drain stops waiting for it: its guard, checked only between steps (`sweep_snapshot`), and the first sweep also waits for the sweeper's own NVDA to boot
CHILD_END_WAIT = 1      # seconds a process of the runtime's (a sweeper, a page reader) whose input has ended is given to end by itself
GONE = {'gone': True}      # the last result there is: the process has ended, or says what is no result


PLANS_FILE = 'AE_SWEEP_PLANS'      # a file `{address: {caps, forward[, head, meet, starts]}}` of the fleet's step plan for each page (agreement/sweep_plans.py, A11-805): where it names the page, the page is swept a second time under that plan


def plan_of(url, environ=os.environ):
    """The fleet's step plan `{caps, forward[, head, meet, starts]}` for the page at `url`, from the file AE_SWEEP_PLANS names, or None where there is no file, it does not hold the page, or it cannot be read. The address is looked for as it
    is and then without its fragment. A normal run has no such file and is swept as it always was."""
    path = environ.get(PLANS_FILE)
    if not path or not url: return None
    try:
        with open(path, encoding='utf-8') as f: plans = json.load(f)
    except (OSError, ValueError): return None
    if not isinstance(plans, dict): return None
    plan = plans.get(url) or plans.get(url.partition('#')[0])
    return plan if isinstance(plan, dict) and isinstance(plan.get('caps'), dict) and all(isinstance(plan.get(k, {}), dict) for k in ('forward', 'head', 'meet', 'starts', 'anchors')) else None


def census_of(doc):
    """The counts of the tree a sweep is made from: its headings, links, graphics and landmarks, which are what the fleet's own census is compared with, and its form fields and lists (A11-1236), by which a reading knows that
    an empty list of one of them from a walk that did not finish is not the page's (agreement/own_page.py)."""
    counted = doc.census()
    roles = counted.get('roles', {})
    return {**{k: v for k, v in counted.items() if k != 'roles'}, **{name: sum(roles.get(role, 0) for role in OUTSIDE_ROLES[of]) for name, of in (('formField', 'formFields'), ('list', 'lists'))}}


def sweep_snapshot(snap, modules):
    """What a sweep of one tree finds: the worker's structure sweep over a page whose browser takes no key. `modules` has NVDA's side (`predictor.nvda.boot_nvda`).
    Nothing is delivered to the test's browser; the sweep skips the lazy-content scroll and the activation of `collapsed` controls (docs/playwright-middleware-spike.md).
    A page that the read-through ended at its bottom (`repeatBottom`) and that has a link to its top that the page shows only once it is scrolled (`topLinks`, axtree.py) is read again with that link in the tree:
    on the fleet NVDA's reading scrolled the page to its end, the page showed the link, and it is the last of what the sweeps began from (A11-689).
    Elements that a walk does not meet are not in a list that was walked that way, a walk up meets the banner as a scroll redrew it, and a landmark is said as before the page renders it, with the line breaks of its content (`as_walked`).
    Every walk here ends on its step limit; all of them share one clock limit (`SWEEP_GUARD`), and `readThrough` says how the reading that the sweeps began from ended."""
    started = time.perf_counter()
    deadline = time.time() + SWEEP_GUARD
    session, doc, walker, reading = read_through_of(snap, modules, deadline - time.time())
    shown = snap      # the tree the sweeps are made from
    if reading['stop'] == 'repeatBottom' and snap.get('topLinks'):
        shown = with_top_links_shown(snap)
        session, doc, walker, reading = read_through_of(shown, modules, deadline - time.time())
    structure, marks = modules.sweep.structure_sweep(walker, deadline, leaf_walks=True)
    census = census_of(doc)
    structure, marks, errors = as_walked(shown, modules, deadline, structure, marks, walker.errors)
    counts = {k: len(v) for k, v in structure.items()}
    plan = plan_of(snap.get('url'))
    planned = planned_sweep(shown, modules, deadline, plan) if plan else None      # from a read-through of its own: the whole-page sweep above has moved the caret and used the tree's state
    ms = (time.perf_counter() - started) * 1000
    return {'lists': structure, 'counts': counts, 'census': census, 'keys': walker.actions, 'errors': errors,
            'readThrough': reading, 'stops': {m['type']: [m['prevStop'], m['nextStop']] for m in marks}, 'walks': {m['type']: walk_mark(m) for m in marks}, 'notDelivered': len(session.refused), 'ms': round(ms),
            **({'planned': planned} if planned else {})}


def planned_sweep(snap, modules, deadline, plan):
    """The sweep the fleet's worker made, as its record says: the same tree read through again, and each type swept for the steps the page's step plan gave it (`caps`), going on as the record says after a stop on `budget`
    (`forward`), from the top reading the first element where the record's walk did (`head`). `plan` is what the sweep was made under, and `walks` how each walk ended, so that the measure can tell a walk made under another plan from this one (agreement/measure.py). A sweep that fails does not take the page's
    own with it: it is told as `error`."""
    held = {'caps': dict(plan['caps']), 'forward': dict(plan.get('forward') or {}), **{k: dict(plan[k]) for k in ('head', 'meet') if k in plan}}      # no `head` or `meet` stays no key: the measure compares the two plans for equality
    try:
        _, _, walker, reading = read_through_of(snap, modules, deadline - time.time())
        structure, marks = modules.sweep.structure_sweep(walker, deadline, leaf_walks=True, plan=held)
        structure, marks, errors = as_walked(snap, modules, deadline, structure, marks, walker.errors, held)
    except Exception as e: return {'plan': held, 'error': f'{type(e).__name__}: {e}'}
    return {'plan': held, 'readThrough': reading, 'lists': structure, 'walks': {m['type']: walk_mark(m) for m in marks}, 'errors': errors}


WALK_LISTS = {'heading': 'headings', 'graphic': 'graphics', 'link': 'links', 'formField': 'formFields', 'list': 'lists', 'landmark': 'landmarks'}      # the list each walk makes, for the kinds `as_walked` sweeps again (q3/sweep.py `walk_sweep`)


UNMET_BY = {'tail': 'unmetWalkingUp', 'fromTop': 'unmetFromTop'}      # by a sweep's mark (`forward`), the tree's key of what that walk does not meet

# A link to the top that the page does not draw at all (no `location`, noaa.gov; not epa.gov's, drawn and clear) is there only once the page has drawn it again, which a walk back from the end does not wait for
# (A11-1018, 18157). The walks whose lists show it, by kind and mark (`forward`): the links' walk that goes on from the top never hears it, and the graphics' walk that goes on from the end again (`tail`) hears it there, last.
NOT_DRAWN_BY = {('link', 'fromTop'), ('graphic', 'tail')}


def meets_redrawn_banner(banner, kind, forward):
    """Whether the walk of `kind` that the mark `forward` tells of meets the redrawn `banner`: a walk up from the end (`tail`), and for form fields and lists also `fromHere`, the mark theirs carries (18128, 19065).
    Never `fromTop`: Control+Home has taken the page back to its top."""
    if banner is None or kind not in banner['kinds']: return False
    return forward == 'tail' or (kind in ('formField', 'list') and forward == 'fromHere')


def as_walked(snap, modules, deadline, structure, marks, errors, plan=None):
    """`(structure, marks, errors)` of a sweep of `snap`, with each list whose walk does not meet the page as `snap` has it taken, with its mark, from a sweep of the tree as that walk meets it. Without some
    elements of its kind, by the walk the mark says (`forward`): those of `unmetWalkingUp` for one walk up from the end (`tail`, predictor/scrolling.py `unmet_walking_up`, A11-987: a walk that went on from the top
    meets them, as does one that goes back down) and those of `unmetFromTop` for one that went on down from the top (`fromTop`, A11-1004). And with the banner of `redrawnBanner` in place of its own for a walk that
    meets it (`meets_redrawn_banner`, A11-1010). And without the links of `notDrawnTopLinks` for a walk
    `NOT_DRAWN_BY` names: the links' walk that goes on from the top never meets them, and of the graphics' `tail` walk only the walk back does not, so what the tail alone hears is told after it.
    The graphics' walk back starts from the page as Control+End finds it, whichever walk follows (A11-1265, 18513): without `shownAfterTheEnd`, and with no text written in the nodes of `renderedWithoutTextAtTop`, which
    gives the page the blank last line NVDA's has (rules.md `blank-after-reused`). What the walk that follows alone hears is told after it.
    The other lists stay those of the whole tree. Each kind has a sweep of its own: a heading that is left out takes what it holds with it, and the links' walk may meet a
    link in it."""
    lists, again_marks, errors = dict(structure), {}, list(errors)
    banner = snap.get('redrawnBanner')

    def walk(tree, kind, read=read_through_of):
        """The list and the mark of `kind` from a sweep of `tree`, from a read-through of its own, as `planned_sweep` is."""
        _, _, walker, _ = read(tree, modules, deadline - time.time())
        again, swept = modules.sweep.structure_sweep(walker, deadline, leaf_walks=True, **({'plan': plan} if plan else {}))
        errors.extend([error for error in walker.errors if error not in errors])
        return again[WALK_LISTS[kind]], next(swept_mark for swept_mark in swept if swept_mark['type'] == kind)

    for mark in marks:
        kind, forward = mark['type'], mark.get('forward')
        unmet = set((snap.get(UNMET_BY.get(forward)) or {}).get(kind, ()))
        redrawn = meets_redrawn_banner(banner, kind, forward)
        not_drawn = set(snap.get('notDrawnTopLinks', ())) if (kind, forward) in NOT_DRAWN_BY else set()
        after_the_end = set(snap.get('shownAfterTheEnd', ())) if kind == 'graphic' else set()      # shown once Control+End has scrolled the page (predictor/scrolling.py `shown_after_the_end`)
        without_text = snap.get('renderedWithoutTextAtTop', ()) if kind == 'graphic' else ()
        if not (unmet or redrawn or not_drawn or after_the_end or without_text): continue
        if forward == 'fromTop': unmet |= not_drawn
        met = without_elements(snap, unmet) if unmet else snap
        if redrawn: met = with_banner_redrawn(met, banner)
        not_met_going_back = after_the_end | (not_drawn if forward == 'tail' else set())
        from_the_end = without_elements(met, not_met_going_back) if not_met_going_back else met
        if without_text: from_the_end = rendered_without_text(from_the_end, without_text)
        found, again_marks[kind] = walk(met if not_met_going_back else from_the_end, kind)
        if not_met_going_back:
            back, _ = walk(from_the_end, kind)
            found = back + without_the_heard(found, back)      # what the walk back did not hear, the walk that follows hears
        lists[WALK_LISTS[kind]] = found
    if snap.get('hiddenLineBreaks'):
        unrendered, _ = walk(with_hidden_line_breaks(snap), 'landmark', read=at_the_end_of)
        lists['landmarks'] = as_first_reported(lists.get('landmarks', []), unrendered)
    return lists, [again_marks.get(mark['type'], mark) for mark in marks], errors


def without_the_heard(said, heard):
    """The phrases of `said` that are none of `heard`, each of which takes one of them. A phrase with the words of the containers it is entered from said before it is the same one: a walk of a tree without an element
    may say them on the element's neighbour (A11-1018). Every phrase that is the same word for word is taken first."""
    rest, unmatched = list(said), []
    for phrase in heard:
        if phrase in rest: rest.remove(phrase)
        else: unmatched.append(phrase)
    for phrase in unmatched:
        at = next((i for i, other in enumerate(rest) if other.endswith(f', {phrase}') or phrase.endswith(f', {other}')), None)
        if at is not None: del rest[at]
    return rest


def with_banner_redrawn(snap, banner):
    """`snap` with what `banner` (predictor/scrolling.py `redrawn_banner`) holds in place of what the same banner of `snap` does; `snap` is not changed."""
    held = next(node for node in snap['nodes'] if node['uid'] == banner['uid'])
    emptied = without_elements(snap, {snap['nodes'][k]['uid'] for k in held.get('childrenIx', [])})
    under = next(node['ix'] for node in emptied['nodes'] if node['uid'] == banner['uid'])
    source = {node['ix']: node for node in banner['nodes']}
    return with_parts(emptied, {under: [(None, source, k) for k in banner['nodes'][0].get('childrenIx', [])]})


def walk_mark(mark):
    """What the capture's own sweep mark says of a walk (`forward`, `head`, `anchored`, `prevStop`, `nextStop` and the phrases they ended on), so that a pass compares Foresay's walk with the fleet's page by page."""
    return {k: mark.get(k) for k in ('forward', 'head', 'anchored', 'prevStop', 'nextStop', 'prevStopPhrase', 'nextStopPhrase', 'silentRecovery') if mark.get(k) is not None}


def read_through_of(snap, modules, time_for_the_reading, session=None, before_line=None):
    """A page read from the top to where the worker's reading ends: the session of the tree, its document, the walker with the caret where the reading ended, and how it ended (`go_where_the_read_through_ends`).
    `session` is that of a walk whose scrolls reach the page (lists_as_scrolled.py), from the first key of the reading on. `before_line(doc, step)` is called ahead of each line's key."""
    start_from()      # NVDA's own, whichever tree was read before
    is_live = session is not None
    session = session or SweepSession(snap)
    doc = modules.livepage.LivePage(session=session); doc.b._initialScrollObj = None
    doc.scroll_browser = is_live
    walker = modules.sweep.Walker(doc, modules.driver)
    before = (lambda step: before_line(doc, step)) if before_line else None
    return session, doc, walker, go_where_the_read_through_ends(walker, modules.sweep, time.time() + time_for_the_reading, before)


def with_top_links_shown(snap):
    """The tree with the links to the top of the page that the page shows once it is scrolled (`topLinks` of axtree.py `Converter.top_links`) in it, each under the node it was made for and before the sibling it goes before
    (predictor/trees.py `with_parts`); the tree it is made from is not changed. `notDrawnTopLinks` has the uids of those the page does not draw (`NOT_DRAWN_BY`)."""
    parts = {}
    for found in snap['topLinks']:
        nodes = {node['ix']: node for node in found['nodes']}
        parts.setdefault(found['parentIx'], []).append((found['before'], nodes, found['nodes'][0]['ix']))
    shown = {k: v for k, v in with_parts(snap, parts).items() if k != 'topLinks'}
    # Control+Home takes the page back to its top, where it hides the link again, undrawn or clear: the graphics' walk that goes on from there (`fromTop`, A11-819) does not meet it (A11-1101, fleet job fj-20261229T031216Z-2705d5, both kinds)
    unmet = shown.get('unmetFromTop') or {}
    shown['unmetFromTop'] = {**unmet, 'graphic': [*unmet.get('graphic', ()), *(found['nodes'][0]['uid'] for found in snap['topLinks'])]}
    not_drawn = [found['nodes'][0]['uid'] for found in snap['topLinks'] if not any('location' in node for node in found['nodes'])]
    return dict(shown, notDrawnTopLinks=not_drawn) if not_drawn else shown


def as_first_reported(walked, unrendered):
    """The landmarks `walked`, each in the words of the walk of the tree with its line breaks (`unrendered`) where those are the beginning of its own. NVDA says a landmark before it moves there and the page renders it,
    and looks for the next in the rendered buffer: the words are of the one tree, and which landmarks the walk stops at are of the other, where one that begins with the one that holds it is no stop of its own (19071)."""
    said, at = [], 0
    for phrase in walked:
        found = next((k for k in range(at, len(unrendered)) if phrase == unrendered[k] or phrase.startswith(f'{unrendered[k]}, ')), None)
        if found is not None: phrase, at = unrendered[found], found + 1
        said.append(phrase)
    return said


def at_the_end_of(snap, modules, time_for_the_reading):
    """What `read_through_of` answers, with the caret put at the end of the page and nothing read. For the walk of the landmarks over a tree with its `hiddenLineBreaks`: on the fleet the read-through has had the page rendered
    by the time it gets to them, so it meets no blank line there, and one stops Foresay's (18602). The walk before the landmarks' own, of the headings, goes from the end of the page whatever was read."""
    session = SweepSession(snap)
    start_from()
    doc = modules.livepage.LivePage(session=session); doc.b._initialScrollObj = None
    walker = modules.sweep.Walker(doc, modules.driver)
    walker.perform('control+end')
    return session, doc, walker, {'stop': None, 'steps': 0}


def with_hidden_line_breaks(snap):
    """The tree with the line breaks of content not rendered yet (`hiddenLineBreaks` of axtree.py `Converter.hidden_line_breaks`) in it, each under its node and before the sibling it goes before (predictor/trees.py
    `with_parts`); the tree it is made from is not changed. They may be those of another tree of the document, read at its top: one whose place this tree does not have, or whose text it holds, is left out."""
    at = {node['uid']: node for node in snap['nodes']}
    parts = {}
    for found in snap['hiddenLineBreaks']:
        under, before, node = at.get(found['parent']), at.get(found['before']), found['node']
        if under is None or node['uid'] in at: continue
        if found['before'] is not None and (before is None or before['ix'] not in under.get('childrenIx', ())): continue
        parts.setdefault(under['ix'], []).append((before and before['ix'], {node['ix']: node}, node['ix']))
    return with_parts(snap, parts)


def go_where_the_read_through_ends(walker, sweep, deadline, before=None):
    """The worker reads the page from the top, a line at a time, and its sweeps begin where that reading ended: a sweep goes back from there first and then on, so the order of its list follows from the
    place. That is the bottom of most pages and not of one whose lines NVDA hears again, part of the way down (`wrap`). A reading not over by `deadline` is given up for the bottom. It answers `{stop, steps}`: why the
    reading ended (q3/sweep.py `read_through`) and the keys it pressed."""
    sweep.anchor_to_top(walker)
    anchored = walker.actions
    _, reason = sweep.read_through(walker, deadline=deadline, **({'before': before} if before else {}))      # a walk of one tree has nothing to wait for
    reading = {'stop': reason, 'steps': walker.actions - anchored}
    if reason in ('deadline', 'stepError'): walker.perform('control+end')
    return reading


class Sweeper:
    """The sweeper process, started at once, so that its NVDA boots beside the runtime's. A result is put in `results` and then given to `deliver`, from a thread that reads the process."""
    def __init__(self, deliver=lambda result: None, command=None):
        self.deliver = deliver; self.results = queue.Queue(); self.sent = {}      # `sent`: when (`time.monotonic()`) each sweep that has no result yet was written to the process, by its number
        self.child = subprocess.Popen(command or [sys.executable, '-I', os.path.join(HERE, 'sweeper.py')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf-8')
        threading.Thread(target=self._read, daemon=True, name='sweeper').start()

    def _read(self):
        try:
            for line in self.child.stdout: self._give(json.loads(line))
        finally: self._give(GONE)      # also for a line that is no result: nothing that waits is left to wait for ever

    def _give(self, result):
        self.results.put(result)      # before `sent` is told of it: a wait that finds no sweep out then finds the result queued (`next_result`)
        if result.get('gone'): self.sent.clear()
        elif 'ask' not in result: self.sent.pop(result.get('id'), None)      # a walk that asks is still out
        self.deliver(result)

    def answer(self, ident, reply):
        """What the runtime says to a walk that asked (`serve`). A walk that is gone hears nothing."""
        if ident not in self.sent: return
        self.sent[ident] = time.monotonic()      # it is heard from: its guard is from here
        try: self.child.stdin.write(json.dumps(reply, separators=(',', ':')) + '\n'); self.child.stdin.flush()
        except OSError: pass      # the process has ended: its end is told by the thread that reads it

    def send(self, ident, snap, asked=False):
        """Asks for a sweep of a tree; False when the process takes no more. `asked`: the walk is of the live page (lists_as_scrolled.py)."""
        tree = {k: v for k, v in snap.items() if not k.startswith('_')}      # `_pos` and the like are index_children's (predictor/trees.py), made from the nodes, and many times their size
        line = json.dumps({'id': ident, 'snap': tree, **({'asked': True} if asked else {})}, separators=(',', ':')) + '\n'
        self.sent[ident] = time.monotonic()
        try: self.child.stdin.write(line); self.child.stdin.flush()
        except OSError: self.sent.pop(ident, None); return False
        except BaseException: self.sent.pop(ident, None); raise      # what was not written is not waited for
        return True

    def next_result(self, wait):
        """The next result that has not been taken; None where there is none and it is not to be waited for, or, with `wait`, where the oldest sweep sent has had SWEEP_WAIT seconds and gave none (`late`)."""
        try: return self.results.get(timeout=self.wait_left()) if wait else self.results.get_nowait()
        except queue.Empty: return None

    def wait_left(self):
        """Seconds until the oldest sweep sent without a result is late; none is waited for where none is out."""
        try: return max(0, min(tuple(self.sent.values())) + SWEEP_WAIT - time.monotonic())
        except ValueError: return 0

    def late(self):
        """Whether a sweep was sent that has had no result in SWEEP_WAIT seconds."""
        return bool(self.sent) and self.wait_left() == 0

    def close(self, timeout=QUIT_WAIT): end_children([self.child], timeout)


def end_children(children, timeout=QUIT_WAIT):
    """Ends processes of the runtime's that end when their input does: all are given the same `timeout` seconds, one still at work then is told to end (`leave`), and killed if it does not."""
    for child in children:
        try: child.stdin.close()
        except OSError: pass
    for child in _still_running(children, timeout): child.terminate()
    for child in _still_running(children, TERM_WAIT): child.kill(); child.wait()


def _still_running(children, wait):
    """The processes that have not ended `wait` seconds from now."""
    deadline = time.time() + wait; out = []
    for child in children:
        try: child.wait(max(0, deadline - time.time()))
        except subprocess.TimeoutExpired: out.append(child)
    return out


def serve(lines, answer, sweep, scrolled=None):
    """A result for each sweep asked for in `lines`, in order. One that raises is told so, and the next is made. A sweep that is `asked` to walk the live page is made by `scrolled(snap, ask)`: `ask` puts a question for
    the runtime between the results and gives the next line of `lines`, which is its answer."""
    lines = iter(lines)
    for line in lines:
        asked = json.loads(line)
        def ask(question, ident=asked['id']):
            answer(json.dumps({'id': ident, **question}, separators=(',', ':')) + '\n')
            return json.loads(next(lines, '{"stop":"the runtime has gone"}'))
        try: result = {'id': asked['id'], 'found': scrolled(asked['snap'], ask) if asked.get('asked') else sweep(asked['snap'])}
        except Exception as e:
            import traceback; traceback.print_exc()
            result = {'id': asked['id'], 'error': f'{type(e).__name__}: {e}'}
        answer(json.dumps(result, separators=(',', ':')) + '\n')


def leave(*_):
    """Ends the process from wherever it is, with what was registered for its end done: NVDA's configuration directory is removed (A11-279). Not by an exception, which in the middle of a sweep is
    taken for a key press that failed (q3/sweep.py `Walker.perform`)."""
    atexit._run_exitfuncs()
    os._exit(0)


def read_input(take, ended, wait):
    """Gives `take` each line of stdin from a thread of its own, so that the end of the input is heard whatever the process is doing. Then `ended` is called, and `wait` seconds later the process is ended (`leave`)
    if it has not ended by itself: the end of the input is all that a process hears of a parent that was killed. A line that cannot be taken, such as one that the kill cut short, ends the reading the same way."""
    def read():
        try:
            for line in sys.stdin: take(line)
        finally:
            timer = threading.Timer(wait, leave); timer.daemon = True; timer.start()      # a daemon: a process that ends by itself does not wait for it
            ended()
    threading.Thread(target=read, daemon=True, name='stdin').start()


def main():
    signal.signal(signal.SIGTERM, leave)
    import import_trace; import_trace.install()      # first, as main.py does: what this process reads from the bundle is traced too
    protocol = os.fdopen(os.dup(1), 'w', buffering=1, encoding='utf-8'); os.dup2(2, 1); sys.stdout = sys.stderr      # nothing NVDA prints may be taken for a result
    inbox = queue.Queue(); read_input(inbox.put, lambda: inbox.put(None), CHILD_END_WAIT)      # before the boot: a runtime that is killed meanwhile is heard
    modules = boot_nvda()
    def answer(line): protocol.write(line); protocol.flush()
    def scrolled(snap, ask):
        from lists_as_scrolled import walk_as_scrolled      # it takes from this module, which is `__main__` here; loaded for the first walk of a live page, which most runs never make
        return walk_as_scrolled(snap, modules, ask)
    try: serve(iter(inbox.get, None), answer, lambda snap: sweep_snapshot(snap, modules), scrolled)
    except BrokenPipeError: leave()      # the runtime has gone: there is no one to tell


if __name__ == '__main__': main()
