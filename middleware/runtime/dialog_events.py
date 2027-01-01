"""The `DialogEvent` of a page dialog that opens or closes during a walk, in the shape the fleet's capture records (A11-743, A11-742).

The shape is `@a11ign/screenreader-worker/capture-events`' and is defined there, once: the constants and the schema below are a copy of it, and `src/dialog-event-shape.test.ts` runs `--schema` and compares the output with
the published package's `DIALOG_EVENT_SCHEMA`, so that a change on either side fails CI. Nothing is added to the object: what Foresay knows besides (the page's time origin, a dialog inside a frame, a native box) goes beside it in the record.

`DialogLog` is one page's assembler. cdp.py's page listener reports the dialogs of the top document that the fleet's watch would find (`[role=dialog]`, `[role=alertdialog]`, `[aria-modal=true]`, an open `<dialog>`; visible, not under
`aria-hidden`), each with an id, its role, name and modal flag, whether the focus has been inside it, and the trigger's guess. The log turns those reports into events, once the page is done with: `focusMovedIn` is the value a dialog ended
with, and `step` is the number of trusted Tab keydowns the page had heard by then (the worker's count: `3` is after the third Tab and before the fourth), `None` before the first.

A prediction never fills an evidence field (ADR 0021, ADR 0047): these are facts of the page's DOM, not speech, and the record that holds them is `dialogs`.
"""
import json, sys

DIALOG_EVENT_NAMES = ('dialogOpened', 'dialogClosed')
DIALOG_ROLES = ('dialog', 'alertdialog')
DIALOG_TRIGGERS = ('load', 'timer', 'scroll', 'focus', 'key', 'unknown')
DIALOG_EVENT_FIELDS = ('event', 'step', 'atMs', 'role', 'name', 'modal', 'focusMovedIn', 'trigger')
DIALOG_EVENT_LIMIT = 50      # the worker's own limit (dialog-watch.ts `DIALOG_EVENT_LIMIT`): a page that opens and closes a dialog in a loop must not fill the record

DIALOG_EVENT_SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'title': 'DialogEvent',
    'type': 'object',
    'additionalProperties': False,
    'required': list(DIALOG_EVENT_FIELDS),
    'properties': {
        'event': {'enum': list(DIALOG_EVENT_NAMES)},
        'step': {'type': ['integer', 'null'], 'minimum': 0},
        'atMs': {'type': 'number', 'minimum': 0},
        'role': {'enum': list(DIALOG_ROLES)},
        'name': {'type': ['string', 'null']},
        'modal': {'type': 'boolean'},
        'focusMovedIn': {'type': ['boolean', 'null']},
        'trigger': {'enum': list(DIALOG_TRIGGERS)},
    },
}


def _is_number(value): return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float('inf')


def is_dialog_event(value):
    """Whether `value` is a `DialogEvent`: exactly its fields, each of its type (the worker's `isDialogEvent`)."""
    if not isinstance(value, dict) or set(value) != set(DIALOG_EVENT_FIELDS): return False
    step = value['step']
    if not (step is None or (isinstance(step, int) and not isinstance(step, bool) and step >= 0)): return False
    if not (_is_number(value['atMs']) and value['atMs'] >= 0): return False
    return (value['event'] in DIALOG_EVENT_NAMES and value['role'] in DIALOG_ROLES and value['trigger'] in DIALOG_TRIGGERS
            and (value['name'] is None or isinstance(value['name'], str)) and isinstance(value['modal'], bool)
            and (value['focusMovedIn'] is None or isinstance(value['focusMovedIn'], bool)))


class DialogLog:
    """What one page's dialogs did, from its listener's reports (`report`), its Tab keys (`tab`), the frames' dialogs (`frame`) and the browser's native boxes (`native`). `flush` gives the events and forgets the dialogs, and keeps
    the Tab count and the page's time origin: a walk goes on across the page's documents. With `going_on` (a drain, after which the document is still there) what was given is forgotten, and which dialogs are open is not."""

    def __init__(self):
        self.origin = None      # the time of the first thing the page told, which is the nearest this has to the worker's capture start
        self.tabs = []      # the time of each trusted Tab keydown
        self.entries = []      # {kind: 'opened' | 'closed', t, id, role, name, modal, trigger}
        self.present = {}      # id -> the entry that opened it
        self.entered = {}      # id -> whether the focus was ever inside it
        self.frames = []      # {t, role, name, modal}: a dialog inside a frame, which is not a `DialogEvent` (the worker's watch does not see into frames)
        self.framed = set()
        self.natives = []      # {t, type}

    def touch(self, t):
        if self.origin is None: self.origin = t

    def tab(self, t):
        self.touch(t); self.tabs.append(t)

    def report(self, t, shared):
        """The dialogs the top document had at `t` (`shared`: `open`, each `{id, role, name, modal, focusInside, trigger}`, and `closed`, each `{id, trigger}` for one that went since the last report)."""
        self.touch(t)
        if not shared: return
        closed = {c['id']: c.get('trigger', 'unknown') for c in shared.get('closed') or []}
        opens = [d for d in shared.get('open') or [] if d.get('modal')]      # a dialog that is not modal does not hold Tab, and is no event (the ticket's decision of 2026-12-20)
        now = {d['id'] for d in opens}
        for d in opens:
            self.entered[d['id']] = self.entered.get(d['id'], False) or bool(d.get('focusInside'))
            if d['id'] in self.present: continue
            entry = {'kind': 'opened', 't': t, 'id': d['id'], 'role': d['role'], 'name': d.get('name'), 'modal': bool(d['modal']), 'trigger': d['trigger'] if d.get('trigger') in DIALOG_TRIGGERS else 'unknown'}
            self.present[d['id']] = entry; self.entries.append(entry)
        for id_ in [i for i in self.present if i not in now]:      # gone: said by the page, else seen to be absent
            opened = self.present.pop(id_)
            trigger = closed.get(id_, 'unknown')
            self.entries.append({**opened, 'kind': 'closed', 't': t, 'trigger': trigger if trigger in DIALOG_TRIGGERS else 'unknown'})

    def frame(self, t, dialogs):
        """Dialogs a frame of the page holds, once each."""
        self.touch(t)
        for d in [d for d in dialogs or [] if d.get('modal')]:
            key = (d.get('role'), d.get('name'), bool(d.get('modal')))
            if key in self.framed: continue
            self.framed.add(key); self.frames.append({'t': t, 'role': d.get('role') if d.get('role') in DIALOG_ROLES else 'dialog', 'name': d.get('name'), 'modal': bool(d.get('modal'))})

    def native(self, t, type_):
        self.touch(t); self.natives.append({'t': t, 'type': type_})

    def step_at(self, t):
        count = sum(1 for tab in self.tabs if tab <= t)
        return count or None

    def empty(self): return not (self.entries or self.frames or self.natives)

    def events(self):
        """`(events, dropped)`: the `DialogEvent`s, at most DIALOG_EVENT_LIMIT, and the count left out."""
        kept = self.entries[:DIALOG_EVENT_LIMIT]
        events = [{'event': 'dialogOpened' if e['kind'] == 'opened' else 'dialogClosed', 'step': self.step_at(e['t']), 'atMs': max(0, round(e['t'] - (self.origin or e['t']))),
                   'role': e['role'], 'name': e['name'], 'modal': e['modal'], 'focusMovedIn': self.entered.get(e['id'], False), 'trigger': e['trigger']} for e in kept]
        return events, max(0, len(self.entries) - DIALOG_EVENT_LIMIT)

    def flush(self, page, url, going_on=False):
        """The records of what the page's dialogs did: a `dialogs` record with the events, and an `observe` record for each dialog in a frame and each native box (each with its step). Forgets them."""
        if self.empty(): return []
        events, dropped = self.events()
        records = []
        if events or dropped: records.append({'kind': 'dialogs', 't': self.entries[0]['t'], 'page': page, 'url': url, 'originT': self.origin, 'events': events, **({'dropped': dropped} if dropped else {})})
        for f in self.frames: records.append({'kind': 'observe', 'what': 'frame-dialog', 't': f['t'], 'page': page, 'url': url, 'step': self.step_at(f['t']), 'role': f['role'], 'name': f['name'], 'modal': f['modal'], 'node': None, 'text': f['name'] or ''})
        for n in self.natives: records.append({'kind': 'observe', 'what': 'native-dialog', 't': n['t'], 'page': page, 'url': url, 'type': n['type'], 'step': self.step_at(n['t']), 'node': None, 'text': n['type']})
        self.entries = []; self.frames = []; self.natives = []
        if not going_on: self.present = {}; self.entered = {}; self.framed = set()
        return records


if __name__ == '__main__':
    if sys.argv[1:] == ['--schema']: print(json.dumps(DIALOG_EVENT_SCHEMA))
    else: sys.exit('usage: dialog_events.py --schema')
