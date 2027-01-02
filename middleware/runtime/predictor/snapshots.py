"""The predictor (predictor.py): a tree that was read."""
from .trees import scrolled_to, focus_node, index_children, without_fragment, address_of
from .read_again import share_nodes, keep_read_actions, keep_read_words, keep_rendered_alone, with_expansion_as_before, no_key_read_yet
from .quiet import scrolled_on, left_by_a_scroll
from .keys import read_for_a_key
from .names import named_while_focused
from .modals import dialog_with_the_focus
from .page import Page, kept_for_a_key

PAGE_LOAD_EVENTS = frozenset(('load', 'pageshow'))      # why a tree was read (page_script.py `ticks`): the page's handlers of these have begun


def came_with_the_load(snap):
    """Whether `snap` is a loaded document's tree that came with the note of its load. One of a loading document did not: the note was a frame's."""
    return bool(snap['nodes'][0].get('docLoaded', True)) and not PAGE_LOAD_EVENTS.isdisjoint(snap.get('why') or ())


def before_the_load_handlers(page, snap):
    """`page.last` as `keep_read_actions` is to take it. NVDA builds its buffer after the page's `load` and `pageshow` handlers have run, and what they start (18104: a widget that `load` draws, which adds its listener a few
    tasks later), seconds after the load (rules.md `clickable`). So a tree read before the first one that came with the load is of a loading page, whatever it says of itself. Only the first counts: a frame that loads later
    sends the same note (A11-1283)."""
    last = page.last
    if page.load_told or not came_with_the_load(snap): return last
    root = {**last['nodes'][0], 'docLoaded': False}
    return {**last, 'nodes': [root, *last['nodes'][1:]]}


class Snapshots:
    """A part of `Predictor`: a tree that was read."""
    def on_snapshot(self, snap, arrived=None):
        """`arrived` is when the runtime got the tree (seconds, the clock `settle_states` is given): what the page's quiet is judged by, however long after that the tree is handled (A11-959)."""
        self.arrived = arrived
        self.stats['snapshots'] += 1
        self.hear(snap.get('page'), snap.get('t'), snap.get('url'))
        known = self.pages.get(snap['page'])
        if known is not None and self.take_walk_tree(known, snap): return
        if known is not None: self.settle_before(known, arrived, snap.get('ms', 0))
        last = known.last if known is not None else None
        if last is not None and known.root_uid == snap['nodes'][0]['uid']:      # another document is another buffer. Both before `index_children`, whose lookups are of the node objects
            keep_read_actions(before_the_load_handlers(known, snap), snap)
            keep_read_words(last, snap)
        else: keep_rendered_alone(None, snap)
        if last is not None: share_nodes(last, snap)
        index_children(snap)
        t = snap['t']
        self.note_page_time(t)
        page = self.pages.setdefault(snap['page'], Page(snap['page']))
        if page.spoke_load and without_fragment(address_of(snap)) != without_fragment(page.url): self.answer_before_leaving(page, snap)
        root = snap['nodes'][0]
        new_document = page.last is None or page.root_uid != root['uid']
        route_change = not new_document and address_of(snap) != page.url      # a new address in the same document, a fragment too: a single-page app's route
        if new_document:
            if page.last is not None and page.spoke_load: self.answer_before_replacing(page, snap)
            self.tell_silent_tab(page)      # its tree is of the document that is going
            self.say_unseen_alerts(page, unless_of=snap)
            replaced = page.last if page.spoke_load else None      # not the blank page a tab opens with: a key pressed there, or before the first tree, is this document's
            if replaced: self.forget_modal(page.uid, replaced['t'])
            page.alerts = set(); page.frames = {0}; page.alerts_read_to = 0; page.said_alerts = []
            self.end_state(page, 'document')
            self.tell_dialogs(page)
            if self.doc_page == page.uid: self.doc = None; self.doc_page = None
            page.root_uid = root['uid']; page.spoke_load = False; page.focus_uid = None; page.focus_name = None; page.focus_sampled = None; page.observed = set(); page.last = None; page.trees = []; page.first_read_end = None; page.held = []; page.tab_target = None; page.stepped_over = None; page.nvda_focus = page.caret_top = page.top_said = None; page.tab_at = page.tab_stop = None; page.reports_focus = False; page.heard_doc = None; page.focus_unknown = False; page.sweep_wanted = None; page.quiet = page.quiet_at_keyed_tree = None; page.late_sweeps = 0; page.low = None; page.passed = None; page.at_top = None; page.scrolled_at = None; page.load_told = False
            page.keys_since = t if replaced else 0; page.modal_dialogs = set(); page.moved_during_read = {}; page.focused_dialogs = {}
            if len(snap['nodes']) > 1: self.emit({'kind': 'observe', 'what': 'navigation', 't': t, 'page': page.uid, 'url': snap['url'], 'node': None, 'text': snap['url']})
        page.load_told = page.load_told or came_with_the_load(snap)
        dialog = dialog_with_the_focus(snap)
        if dialog is not None: page.focused_dialogs.setdefault(dialog['uid'], t + snap.get('ms', 0))
        if scrolled_to(snap): page.scrolled_at = page.scrolled_at or t
        elif page.scrolled_at is None: page.at_top = snap
        before = page.last      # the tree in force before this one
        page.url = address_of(snap)
        loaded = root.get('docLoaded', True)
        if loaded and not page.spoke_load and len(snap['nodes']) <= 1:      # the blank page a browser opens a tab with: nothing is there to hear
            page.last = snap; return
        if loaded and not page.spoke_load:
            page.spoke_load = True
            doc = self.document_for(page, snap, at_root=True)
            earliest = min([t] + [e['t'] for e in self.events if e.get('page') in (None, page.uid) and without_fragment(e.get('pageUrl') or e.get('url')) == without_fragment(page.url)])      # the document loaded before anything the page did in it
            self.speak('load', earliest - 1, page, self.node_info(root), lambda: self.load_speech(doc))
            page.focus_uid = root['uid']      # a document has the focus when it has loaded; if the test's first key was faster than the tree's first read, the focus is already on a control, and that is a move
            self.begin_state(page, snap, t, 'load')
        elif loaded:
            self.document_for(page, snap)
            if route_change: self.begin_state(page, snap, t, 'route')
        page.last = snap
        if not loaded: self.release_held_tabs(snap)
        self.focus_moved_during(page, snap)
        if loaded:
            page.trees.append(snap)
            if page.silent_tab and page.silent_tab['tree'] is None and snap['t'] >= page.silent_tab['t']: page.silent_tab['tree'] = snap
            if page.first_read_end is None: page.first_read_end = snap['t'] + snap.get('ms', 0)
        keyed = loaded and read_for_a_key(snap)      # the test pressed a key
        if keyed:
            self.sweep_at_rest(page, before)
            if page.quiet: page.quiet_at_keyed_tree = (page.quiet, t + snap.get('ms', 0))
            page.quiet = None      # a page that went quiet is not opened again by what the test does to it
        if loaded and not keyed: self.keep_scrolled_trees(page, snap)
        if loaded and not keyed and page.quiet and not left_by_a_scroll(page.quiet, snap): page.quiet = page.quiet._replace(rested=kept_for_a_key(page.quiet.rested, snap))
        if page.state and keyed and page.state['trigger'] == 'load' and self.opened_by_the_keys(page, snap): page.state['acted'] = True
        if page.state and loaded and not page.state.get('acted') and not (page.state.get('late') and scrolled_on(page.quiet, snap)):
            if keyed and page.state['trigger'] == 'load' and page.state['trees'] and len(snap['nodes']) < len(page.state['last']['nodes']): page.state['acted'] = True      # nor is the load's tree a page after a key that took things away (the fields the test's own focus hides, A11-740): the page it is of is what it had loaded before
            else:
                load_key_read = keyed and page.state['trigger'] == 'load'
                self.keep_in_state(page, with_expansion_as_before(page.state['last'], snap) if load_key_read and no_key_read_yet(page.state) else snap)
                if load_key_read: page.state['acted'] = True      # the first key's own read, where it took nothing away, is the last tree of the load, whether or not the focus had moved in it: a page that draws late (18173: 20 nodes 1.5 s after the load) is in it or not by the page's timing, and a read that came with the key and one that came before it are alike (A11-740)
        elif page.quiet and loaded: self.late_tree(page, snap)
        self.sweep_dialog(page)
        if loaded:
            self.events_until(t)
            self.name_the_focus(page)
            if not page.reports_focus: self.sampled_focus(page, snap, t)      # no page script is telling of the focus: the tree's focus, as of this snapshot
            elif (focus_node(snap) or {}).get('uid') == page.focus_uid: self.speak('state', t, page, self.node_info(focus_node(snap)), lambda: self.doc.settle(acted=True, stayed=True))
            self.alert_the_new(page, page.last, t)      # `page.last`: the tree as it names the focus (`name_the_focus`)
        self.drop_trees(page, t)

    def release_held_tabs(self, snap):
        """A page that is still loading answers no key yet, and a held one stops its loading: the browser's own Tab goes on (tab_hold.py)."""
        for e in self.events:
            if e.get('held') and e.get('page') == snap.get('page'): self.release_tab(e.get('hold'), None)

    def name_the_focus(self, page):
        """The page's newest tree as it names the node that has the focus (`named_while_focused`): the one the document is read from, and the one a later move is answered from."""
        named = None if page.focus_name is None else named_while_focused(page.last, page.focus_uid, page.focus_name, page.focus_stale_before)
        if named is None or named is page.last: return
        page.trees = [named if snap is page.last else snap for snap in page.trees]
        page.last = named
        self.read_from(named)
