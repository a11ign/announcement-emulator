"""The predictor (predictor.py): the alerts of a page."""
import frame_tree
from .trees import with_ancestors, alerts_of, frames_of
from .matching import of_another_document
from flags import words


def shows(snap, node, text):
    """Whether the words of `text` are all in `node` of `snap` or in what it holds."""
    inside = with_descendants(snap['nodes'], node['ix'])
    return set(words(text)) <= {w for ix in inside for w in words(snap['nodes'][ix].get('name') or '')}


def with_descendants(nodes, ix):
    return [ix, *(found for child in nodes[ix].get('childrenIx', ()) for found in with_descendants(nodes, child))]


class Alerts:
    """A part of `Predictor`: the alerts of a page."""
    def alert_the_new(self, page, snap, t):
        """NVDA's own `event_alert` for each alert that is new to this tree of the page: one added, one shown, or a node that has become one, which is when Chromium raises EVENT_SYSTEM_ALERT
        (`AXEventGenerator`: `OnAtomicUpdateFinished`, `OnIgnoredChanged`, `OnRoleChanged`), and not when text is put into an alert the tree held. An alert of a frame the last tree did not hold is not new
        to the frame's own tree (a frame is read while it has the focus)."""
        found = alerts_of(snap)
        new = [node for key, node in found.items() if key not in page.alerts and node['uid'] // frame_tree.FRAME_BASE in page.frames]
        page.alerts = set(found); page.frames = frames_of(snap)
        said = page.said_alerts      # said from their words by a drain that no tree of theirs had come to: the tree that shows one does not say it again
        new = [node for node in new if not any(shows(snap, node, e['text']) for e in said)]
        page.said_alerts = [e for e in said if e['t'] > snap['t'] + snap.get('ms', 0)]
        page.alerts_read_to = max(page.alerts_read_to, snap['t'] + (snap.get('ms', 0) if new else 0))      # a tree answers for what appeared before its read began, and one that shows a new alert for what appeared while it was read
        page.unseen_alerts = [e for e in page.unseen_alerts if e['t'] > page.alerts_read_to]
        for node in new:
            self.speak('alert', t, page, self.node_info(node), lambda: self.raise_alert_event(page, snap, node))

    def raise_alert_event(self, page, snap, node):
        """The alert event on `node`, with the focus where this tree has it: NVDA answers a focus event that waits before this one, and says nothing of an alert that holds the focus."""
        self.document_for(page, snap)
        self.doc.refresh_in_place()
        import globalVars, winUser
        ancestors = with_ancestors(snap['nodes'], snap['focusIx']) - {snap['focusIx']}
        held = globalVars.focusAncestors
        globalVars.focusAncestors = [self.doc.obj(ix) for ix in sorted(ancestors)]
        try:
            with winUser.with_children(): self.doc.obj(node['ix']).event_alert()
        finally: globalVars.focusAncestors = held

    def say_unseen_alerts(self, page, unless_of=None):
        """The words of each alert that appeared on the page and that no tree was read to show (a test that ends on the change closes the page first), spoken as live-region text is; with `unless_of`, a tree
        of another document, not those that are of that document."""
        waiting, page.unseen_alerts = page.unseen_alerts, []
        for e in waiting:
            if unless_of is not None and not of_another_document(e, unless_of): page.unseen_alerts.append(e)      # its own tree answers for it
            else:
                page.said_alerts.append(e)
                self.speak('alert', e['t'], page, None, lambda: self.speak_live(e['text'], 'assertive'))

    def note_alert(self, event):
        """An alert the page script saw appear: kept until a tree shows it (`alert_the_new`), and said from these words where none does (`say_unseen_alerts`)."""
        page = self.pages.get(event.get('page'))
        if page and event['t'] > page.alerts_read_to: page.unseen_alerts.append(event)
