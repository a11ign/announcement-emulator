"""The rows of the history (A11-1137): one for each speech sequence, what it answers, and what became of it. No row holds a clock's time: every time here is one the browser gave, so that a replay writes what the run wrote."""
import re, sys
from ..nvda import phrase, as_logged
from .makers import Makers, asker
from .nodes import Values, element_of

FOCUS_EXPIRY = {'file': 'eventHandler.py', 'function': 'FocusLossCancellableSpeechCommand._checkIfValid', 'line': 186}      # NVDA's rule; `eventHandler` is a stub here, so it is worked out and not heard


def region_that_says(snap, said):
    """The smallest live region of a tree that holds `said` as whole words, or None, also where two that hold one another not are as small: which of them changed is not known. NVDA is given a live region's change
    as words alone, so its element is found by them."""
    import standin
    waiting, found = [standin.build_platform_tree(snap['nodes'])], []
    while waiting:
        pn = waiting.pop(); waiting.extend(pn.kids)
        if pn.raw.get('liveStatus') in ('polite', 'assertive') or pn.role in ('alert', 'status', 'log'):
            words = as_logged(pn.text_content())
            if said and re.search(rf'(?<!\w){re.escape(said)}(?!\w)', words): found.append((len(words), pn.ix, pn))
    smallest = [pn for length, _, pn in found if length == min(found)[0]]
    innermost = [pn for pn in smallest if not any(pn.uid in above(other) for other in smallest)]
    return innermost[0] if len(innermost) == 1 else None


def expires(sequence):
    """Whether NVDA gave the sequence its command that cancels it once the focus has moved on (speech.py `getObjectPropertiesSpeech`). `eventHandler` is a stub here, so the command is the stub's answer."""
    return any(type(item).__name__.endswith('_getFocusLossCancellableSpeechCommand') for item in sequence)


def above(pn):
    """The uids of a node's ancestors."""
    found = []
    while pn is not None and pn.parent is not None:
        pn = pn.parent; found.append(pn.uid)
    return tuple(found)


def is_time(t): return isinstance(t, (int, float))      # a page's clock can say anything (predictor/clock.py)


def plain(value):
    """A value of NVDA's as JSON holds it."""
    if isinstance(value, (set, frozenset)): return sorted(str(plain(each)) for each in value)
    if isinstance(value, (list, tuple)): return [plain(each) for each in value]
    if hasattr(value, 'name') and hasattr(value, 'value'): return value.name      # an enum of NVDA's
    return value if value is None or isinstance(value, (bool, int, float, str)) else type(value).__name__


class Recorder:
    def __init__(self, output, world):
        self.output = output
        self.values = Values()
        self.makers = Makers(world, self.given)
        self.context = None      # what is being said now: a predictor's `speak`, or a sweep's key
        self.tree = {}      # the tree the document last read: {'page', 't'}
        self.keys = {}      # by page, the keys the test pressed: (t, key)
        self.muted = 0
        self.pending = None      # the row of a sequence that NVDA has not yet given the synthesizer
        self.nvda_given = []      # (node, values) of each `getPropertiesSpeech` of this action
        self.uncancelled = {}      # by number, the t of each row that may still be spoken
        self.focus_rows = {}      # by number, (uid, t) of each focus phrase that can still expire

    # ---- what is being answered
    def begin(self, event, t, page, record, uid=None, snap=None):
        """`snap` is the page's newest tree, where an event of no element (a live region's change) has its region looked for."""
        self.forget()
        self.answer(event, t, page, record, uid, snap)

    def forget(self):
        self.makers.clear(); self.nvda_given = []

    def answer(self, event, t, page, record, uid=None, snap=None):
        key = max((k for k in self.keys.get(page, ()) if is_time(t) and k[0] <= t), default=None, key=lambda k: k[0])
        self.context = {'record': record, 'sequence': 0, 'page': page, 'uid': uid, 'snap': snap, 'answers': {'event': event, 't': t, 'key': None if key is None else {'key': key[1], 't': key[0]}}}

    def end(self):
        self.finish_pending()
        self.context = None
        self.forget()

    def pressed(self, page, t, key):
        if is_time(t): self.keys[page] = [*self.keys.get(page, ())[-49:], (t, key)]

    def given(self, values, node):
        if node is not None: self.nvda_given.append((node, {name: plain(value) for name, value in values.items()}))

    # ---- a sequence
    def made(self, sequence):
        """NVDA's `speak` has a sequence: a row is begun, with the words as NVDA made them."""
        self.finish_pending()
        outside = self.context is None
        if outside: self.answer('other', None, self.tree.get('page'), None)      # its strings are built already: nothing is forgotten yet
        frame = sys._getframe(1)
        while frame.f_back is not None and not (frame.f_code.co_name == 'speak' and '/source/' in frame.f_code.co_filename): frame = frame.f_back      # NVDA's own `speak`, past what told of this
        parts = self.makers.parts(sequence, frame)
        asked = asker(frame)
        context = self.context
        own = self.node_of(context['uid']) or next((record['node'] for record in parts if record['node'] is not None), None)
        reported = None
        if own is None: own, reported = self.live_region(parts)
        read = self.read_of([record['node'] for record in parts] + [own])
        if reported: next(e for e in read if e['element']['uid'] == own.uid)['values'].append(reported)
        context['sequence'] += 1
        self.pending = {'record': context['record'], 'sequence': context['sequence'], 'page': context['page'], 'answers': context['answers'], 'tree': self.tree.get('t'),
                        'element': element_of(own),
                        'parts': [{'made': as_logged(r['string']), 'spoken': None, 'element': element_of(r['node']), 'file': r['file'], 'function': r['function'], 'line': r['line'], 'askedBy': asked} for r in parts],
                        'read': read}
        self.expiry = expires(sequence), above(own)
        if outside: self.context = None; self.forget()

    def live_region(self, parts):
        """(the region, its words as the page reported them) of a live region's change or an alert, whose parts NVDA makes of no element and which are given it here; else (None, None)."""
        context = self.context
        if context['answers']['event'] not in ('live', 'alert') or not context['snap']: return None, None
        words = [as_logged(r['string']) for r in parts]
        region = region_that_says(context['snap'], ' '.join(words))
        if region is None: return None, None
        for record in parts: record['node'] = region
        return region, {'property': 'text', 'value': words, 'from': 'report', 'readAt': context['answers']['t'], 'age': 0}

    def read_of(self, found):
        """What was read of each element of a phrase, once for each."""
        nodes = {}
        for node in found:
            if node is not None: nodes.setdefault(node.uid, node)
        page, read_at, event_at = self.context['page'], self.tree.get('t'), self.context['answers']['t']
        return [{'element': element_of(node), 'values': self.values.read(node, page, read_at, event_at), 'nvda': [v for n, v in self.nvda_given if n.uid == node.uid]} for node in nodes.values()]

    def node_of(self, uid):
        world = self.makers.world()
        return None if uid is None or world is None else next((pn for pn in world.by_ix.values() if pn.uid == uid), None)

    def spoke(self, sequence):
        """The synthesizer's stand-in has the sequence: the words as spoken."""
        if self.pending is None: return
        spoken = [as_logged(s) for s in sequence if isinstance(s, str) and s]      # those `makers.py` `parts` made a part of
        for part, words in zip(self.pending['parts'], spoken): part['spoken'] = words
        self.finish_pending(phrase(sequence))

    def finish_pending(self, said=None):
        row, self.pending = self.pending, None
        if row is None: return
        if self.muted: row['outcome'] = {'outcome': 'dropped', 'by': 'said unheard, to restore what a buffer had said (predictor/speaking.py muted)'}
        elif not said: row['outcome'] = {'outcome': 'dropped', 'by': 'an empty phrase'}
        else: row['outcome'] = {'outcome': 'spoken'}
        number = self.output.row(row)
        if row['outcome']['outcome'] != 'spoken': return
        t = row['answers']['t']
        self.uncancelled[number] = t
        if row['answers']['event'] == 'focus': self.expire(number, row['element'], t, *self.expiry)

    def expire(self, number, element, t, expires, above):
        """A focus phrase has been spoken, of an element under `above`. An earlier one that NVDA gave its command (`expires`) is cancelled if it is still waiting, unless its element is this one or holds it."""
        uid = element and element['uid']
        for earlier, (was, at) in list(self.focus_rows.items()):
            if was == uid or was in above: continue
            del self.focus_rows[earlier]
            if self.uncancelled.pop(earlier, None) is None: continue      # NVDA's own cancel came first
            self.output.update(earlier, {'outcome': 'cancelled', 'derived': True, 'by': {**FOCUS_EXPIRY, 'move': {'from': was, 'to': uid}}, 'msAfter': None if t is None or at is None else t - at})
        if expires: self.focus_rows[number] = (uid, t)

    def cancelled(self):
        """NVDA's code called `cancelSpeech`: whatever had not been cancelled is, if it was still being spoken."""
        frame = sys._getframe(1)
        while frame is not None and ('/source/' not in frame.f_code.co_filename or frame.f_code.co_name in ('cancelSpeech', 'notify', 'callWithSupportedKwargs')):
            frame = frame.f_back
        by = {'file': None, 'function': None, 'line': None} if frame is None else {'file': frame.f_code.co_filename.rsplit('/source/', 1)[1], 'function': frame.f_code.co_qualname, 'line': frame.f_lineno}
        now = self.context and self.context['answers']['t']
        for number, t in self.uncancelled.items():
            self.output.update(number, {'outcome': 'cancelled', 'by': by, 'msAfter': None if now is None or t is None else now - t})
        self.uncancelled = {}

    def lost(self, page, t, event, cause):
        """An event that was given up on: a row with no phrase."""
        self.output.row({'record': None, 'sequence': 0, 'page': page, 'answers': {'event': event, 't': t, 'key': None}, 'tree': None, 'element': None, 'parts': [], 'read': [],
                         'outcome': {'outcome': 'dropped', 'by': f'the event was lost: {cause}'}})
