"""Where the history hooks in (A11-1137): a few methods wrapped from outside, NVDA's notices of speech and of its cancel, and `sys.monitoring` (makers.py).

Nothing of the history may change what is said: each thing it does for a method is done under `guard`, which says an exception once and goes on."""
import functools, sys, traceback
from .output import HistoryError
from .makers import Monitor
from .recorder import Recorder

_told = set()


def guard(function, *args):
    try: return function(*args)
    except Exception as e:
        key = (getattr(function, '__name__', ''), type(e))
        if key not in _told:
            _told.add(key)
            print(f'history: {key[0]} failed: {type(e).__name__}: {e}', file=sys.stderr, flush=True)
            traceback.print_exc(limit=-3)


def wrap(holder, name, around):
    """`holder.name` called through `around(original, *args, **kwargs)`. A name that is no longer there stops the install, so that a rename cannot silently empty the history."""
    original = getattr(holder, name, None)
    if original is None: raise HistoryError(f'{getattr(holder, "__name__", holder)}.{name} is not there, so the history cannot be kept')
    @functools.wraps(original)
    def wrapped(*args, **kwargs): return around(original, *args, **kwargs)
    setattr(holder, name, wrapped)


def install(modules, output):
    from .. import speaking, snapshots, page_events, lost_events, nvda
    import speech, speech.extensions
    recorder = Recorder(output, lambda: getattr(modules.boot.LOCALLIB, 'world', None))
    monitor = Monitor(recorder.makers, recorder.values, lambda: recorder.tree.get('page'), output.end)
    if monitor.tool is None: raise HistoryError('no tool of sys.monitoring is free')

    def speak(original, predictor, cause, t, page, node, *args, **kwargs):
        guard(recorder.begin, cause, t, page.uid, predictor.records_made(), (node or {}).get('uid'), page.last)
        try: return original(predictor, cause, t, page, node, *args, **kwargs)
        finally: guard(recorder.end)

    def muted(original, predictor, action):
        recorder.muted += 1
        try: return original(predictor, action)
        finally:
            guard(recorder.finish_pending)
            recorder.muted -= 1

    def repeat_focus(original, predictor, page, *args, **kwargs):
        """NVDA+Tab: what it says is not part of the run's speech, and answers `repeatFocus` in the history."""
        before = recorder.context
        guard(recorder.begin, 'repeatFocus', before and before['answers']['t'], page.uid, predictor.records_made(), before and before['uid'])
        try: return original(predictor, page, *args, **kwargs)
        finally:
            guard(recorder.finish_pending)
            recorder.context = before

    def on_snapshot(original, predictor, snap, *args, **kwargs):
        guard(recorder.values.arrived, snap)
        return original(predictor, snap, *args, **kwargs)

    def on_page_event(original, predictor, event, *args, **kwargs):
        if event.get('e') == 'keydown': guard(recorder.pressed, event.get('page'), event.get('t'), event.get('key'))
        return original(predictor, event, *args, **kwargs)

    def record_lost(original, predictor, event, cause):
        guard(recorder.lost, event.get('page'), event.get('t'), event.get('e'), cause)
        return original(predictor, event, cause)

    def dump(original, session):
        recorder.tree = {'page': session.snap.get('page'), 't': session.snap.get('t')}
        return original(session)

    def perform(original, walker, key):
        """A key of a sweep: NVDA's answer to it, of the walk that pressed it."""
        frame, walk = sys._getframe(1), None
        while frame is not None and walk is None:
            walk = frame.f_locals.get('label')
            frame = frame.f_back
        guard(recorder.begin, f'sweep:{walk or "read"}', recorder.tree.get('t'), recorder.tree.get('page'), {'walk': walk, 'action': walker.actions + 1})
        if recorder.context: recorder.context['answers']['key'] = {'key': key, 't': None}
        try: return original(walker, key)
        finally: guard(recorder.end)

    def synthesizer(original, sequence, *args, **kwargs):
        original(sequence, *args, **kwargs)
        guard(recorder.spoke, sequence)

    def on_speech(speechSequence=None, **_): guard(recorder.made, speechSequence)
    def on_cancel():
        if not recorder.muted: guard(recorder.cancelled)      # a buffer built again unheard is Foresay's doing: NVDA cancels nothing

    wrap(speaking.Speaking, 'speak', speak)
    wrap(speaking.Speaking, 'muted', muted)
    wrap(speaking.Speaking, 'repeat_focus', repeat_focus)
    wrap(snapshots.Snapshots, 'on_snapshot', on_snapshot)
    wrap(page_events.PageEvents, 'on_page_event', on_page_event)
    wrap(lost_events.LostEvents, 'record_lost', record_lost)
    wrap(nvda.SnapshotSession, 'dump', dump)
    wrap(modules.sweep.Walker, 'perform', perform)
    wrap(modules.driver.SPY, 'speak', synthesizer)
    speech.pre_speech.register(on_speech)
    speech.extensions.pre_speechCanceled.register(on_cancel)
    install.kept = (recorder, on_speech, on_cancel)      # NVDA's notices hold their handlers weakly
    monitor.arm()
