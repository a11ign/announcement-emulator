"""The predictor (predictor.py): the Tab key."""
from .trees import by_uid, focus_node, node_of_element, tree_in_force
from .as_at_focus import with_node_told
from .names import named_while_focused, normal
from .keys import came_after
from .matching import says_the_focus, may_show_the_focus_before, document_the_key_says, of_another_document, past_the_last_stop
from .page import LATE_FOCUS_MS
from .speaking import going_on_with


# what a Tab of the browser's leaves on an element that NVDA's `setFocus()` does not: the text it selects, and a description the page gives it
BROWSERS_TAB_LEAVES = ('textSelStart', 'textSelEnd', 'description', 'descriptionFrom')


class KeyOfTheTest:
    """The gesture handed to an NVDA script for a key the test pressed: the page hears that key as the test sends it, so there is nothing for `send` to do."""
    def send(self): pass


def with_ancestors(snap, node):
    """`node` and every node of `snap` that holds it, the nearest first."""
    parents = {child: n for n in snap['nodes'] for child in n.get('childrenIx', ())}
    while node is not None:
        yield node
        node = parents.get(node['ix'])


def newest_without_the_focus_on(trees, before, backend):
    """The newest tree read before the tree `before` that has the DOM node `backend` without the browser's focus on it, or None."""
    for tree in reversed(trees):
        found = node_of_element(tree, {'backendNodeId': backend}) if tree['t'] < before['t'] else None
        if found is not None and focus_node(tree) is not found: return tree
    return None


def left_as_in(node, earlier):
    """`node` with the fields a Tab of the browser's leaves (`BROWSERS_TAB_LEAVES`) as the tree `earlier` had them, or `node` where `earlier` has not its DOM node."""
    then = node_of_element(earlier, {'backendNodeId': node.get('backendId')})
    if then is None: return node
    return {**{k: v for k, v in node.items() if k not in BROWSERS_TAB_LEAVES}, **{k: then[k] for k in BROWSERS_TAB_LEAVES if k in then}}


def as_nvdas_focus_leaves(trees, snap, node):
    """(the tree and the node that tell the stop NVDA's own Tab made on `node`). `snap` answers, but where the browser's focus is on the element in it (the browser's later Tab arrived before the stop was answered),
    the element and its ancestors have the selection and description (`BROWSERS_TAB_LEAVES`) of the newest earlier tree that has that DOM node without the focus. NVDA's `setFocus()` is Chromium's focus action, which
    restores a field's selection (ax_node_object.cc `OnNativeFocusAction`, `FocusParams(kUserGesture)`, 159.0.8154.6), where a Tab selects its text (html_input_element.cc `UpdateSelectionOnFocus`, `kReset`)
    (A11-1093). The rest is `snap`'s: the page's own focus handlers run for NVDA too. `snap` and `node` where no earlier tree has the element without the focus."""
    earlier = newest_without_the_focus_on(trees, snap, node.get('backendId')) if focus_node(snap) is node else None
    if earlier is None: return snap, node
    holders = list(with_ancestors(snap, node))[1:]
    for holder in holders: snap, _ = with_node_told(snap, holder, left_as_in(holder, earlier))
    return with_node_told(snap, node, left_as_in(node, earlier))


def takes_no_focus(node):
    """Whether NVDA's focus stays where it was as the browser's goes to `node`: an `<area>`. The browser focuses one only where the map's image is shown (it is not reached where the image has `display: none`), and the
    fleet's NVDA+Tab then names the element before, whether the image is named, has no `alt`, `alt=""` or `role="img"` (A11-1007's probe, fleet job fj-20261226T181348Z-152e0a; 18125). Asked of the tag, as the
    buffer's own rule is (`PN.given`): with `alt=""` the tree has no image above the area. NVDA drops the focus of an object that neither has nor is under the state focused (NVDAObjects/IAccessible/__init__.py:874 of release-2026.3.2)."""
    return node is not None and node.get('htmlTag') == 'area'


def seen_as_next(snap, node, wanted, e):
    """The page's reading of the next element the Tab key reaches (the reading's `next`, page_script.py `LISTENER`), taken at the browser's focus move `e`, where it is of `wanted`: the first focusable node of
    `snap` after the browser's `node`, under one of the names the page gave (A11-1030). Else, where the page did read, `unreached`: it found nothing of the node NVDA's Tab focused to be out of reach, and no tree
    can show what the browser would do on a focus it never gave (`off_screen_at_stop`). Where the page read nothing, nothing.

    The page reads the element where no scroll can bring it on screen: it, or the outermost box that scrolls it (A11-1129), stands outside the window."""
    if not e.get('reading'): return {}
    found, unreached = e['reading'].get('next'), {'unreached': True}
    if not found: return unreached
    after = snap['nodes'][next(i for i, n in enumerate(snap['nodes']) if n['uid'] == node['uid']) + 1:]
    reached = next((n for n in after if n.get('state', {}).get('focusable')), None)
    if reached is None or reached['uid'] != wanted['uid'] or normal(wanted.get('name')) not in {normal(name) for name in found['names']}: return unreached
    return {'reading': {**{k: v for k, v in e['reading'].items() if k != 'control'}, 'elements': found['elements'], 'frame': None, 'next': None}}      # that element's boxes, at the same moment


def with_no_focus(snap, uid):
    """`snap` as it is while the browser's focus is on a node NVDA does not take it to: the node `uid`, which kept NVDA's focus, is the tree's focus and does not have the state focused."""
    nodes = [dict(n, state={k: v for k, v in n.get('state', {}).items() if k != 'focused'}) for n in snap['nodes']]
    return dict({k: v for k, v in snap.items() if not k.startswith('_')}, nodes=nodes, focusIx=next(n['ix'] for n in nodes if n['uid'] == uid))


class Tabs:
    """A part of `Predictor`: the Tab key."""
    # ---- a Tab that moves the focus to no new element (A11-909)
    def moved_after_the_tab(self, page, event):
        """A `focusin` answers the pending Tab. One long after the key is another move (a click), and the Tab is told before it."""
        self.arrive_or_tell_the_first_stop(page, event)
        tab = page.silent_tab
        if page.tab_at is not None and event['t'] - page.tab_at > LATE_FOCUS_MS: page.tab_stop = None      # a later move, told or not: no next key speaks of the Tab's stop
        if tab is not None and came_after(event, tab):
            if event['t'] - tab['t'] > LATE_FOCUS_MS: self.tell_silent_tab(page, before=event['t'])
            else: page.silent_tab = None
        page.nvda_focus = None      # the browser's focus moved, and NVDA's goes with it
        if page.caret_top is not None and came_after(event, page.caret_top): page.caret_top = None      # and its caret with its focus

    def arrive_or_tell_the_first_stop(self, page, event):
        """What ends the wait of a stop `tell_silent_tab` holds back (`page.first_stop`): the browser's arrival at that node, by a Tab, is the stop, told as any focus move is, with what only that move shows of the element
        (`off screen`). A move to another element comes after the stop (18654: the dialog takes the focus back)."""
        if page.first_stop is None: return
        backend = page.first_stop['node'].get('backendId')
        tabbed = page.tab_at is not None and 0 <= event['t'] - page.tab_at <= LATE_FOCUS_MS      # a click that comes there is a move of its own
        if tabbed and backend is not None and event.get('backendNodeId') == backend: page.first_stop = None
        else: self.tell_first_stop(page)

    def tell_first_stop(self, page):
        """Tells the stop held back for the browser's arrival, from the tree read after its Tab: no arrival came."""
        held, page.first_stop = page.first_stop, None
        if held is None: return
        self.move_focus(page, held['tree'], held['node'], held['t'], judged_at={'t': held['t']})

    def tree_of_a_silent_tab(self, page, tab, before, key):
        """(the tree that tells the stop of `tab`, or None; whether it is the next key's word, `document_the_key_says`). The tree read for the Tab, but for what a next key (`key`) overrules: one that does not say where
        the focus was before `before` (`says_the_focus`) tells nothing, and one that may be from before the Tab (`may_show_the_focus_before`) stands only where the key does not say the document."""
        tree = tab['tree']
        if key is None: return tree, False
        says = says_the_focus(tree, before)
        if says and not may_show_the_focus_before(tree, tab, page.focus_uid): return tree, False
        document = document_the_key_says(page.trees, tab, key)
        if document is not None: return document, True
        return (tree if says else None), False

    def tell_silent_tab(self, page, before=float('inf'), key=None):
        """The stop of a Tab that no `focusin` answered, once something bounds it at `before`: the next key, a later move, or the end of the walk. The fleet records a stop for each Tab press, so it is told with what
        NVDA+Tab says of what has the focus, and with no utterance. What has the focus is the tree's, read after the Tab and before `before`: the document, or the element that had it. A next key (`key`) that ends the
        wait can overrule that tree (`tree_of_a_silent_tab`). With neither, or another element in
        the tree, nothing is told and it is counted (`untoldTabs`). Where the tree has the document and NVDA's own focus is elsewhere (`take_nvdas_focus`), the stop is NVDA's; else, where the element that had the
        focus is the page's last, a forward Tab's stop is the first one (`past_the_last_stop`), unless a key other than Tab came next. Where a Tab did, that stop waits for its `focusin` (`arrive_or_tell_the_first_stop`)."""
        self.note_tab_that_moved_nothing(page, before)
        self.tell_first_stop(page)      # one still held: the Tab after it brought no `focusin`
        tab, page.silent_tab = page.silent_tab, None
        if tab is None: return
        tree, by_key = self.tree_of_a_silent_tab(page, tab, before, key)
        if tree is not None and page.focus_name is not None: tree = named_while_focused(tree, page.focus_uid, page.focus_name, page.focus_stale_before)      # as `name_the_focus` names the page's trees
        node = focus_node(tree) if tree is not None and (by_key or tree['t'] < before) else None      # the key's word is of before it, also over a tree of its millisecond
        if node is not None and node is tree['nodes'][0]:
            held = self.take_nvdas_focus(page, tree, tab)
            if held is not None and held['uid'] != page.focus_uid:
                page.focus_sampled = 'told'      # a `focusin` that brings the browser's focus here later is this stop, and not a lost one
                return self.move_focus(page, tree, held, tab['t'], judged_at={'t': tab['t']})
            wraps = held is None and not tab['shift'] and (key is None or key.get('key') == 'Tab')      # after any other key the next Tab's arrival is a stop of its own
            first = past_the_last_stop(tree, page.focus_uid) if wraps else None
            if first is not None:
                page.first_stop = {'tree': tree, 'node': first, 't': tab['t']}
                if key is None: self.tell_first_stop(page)      # no Tab's arrival to wait for
                return
            node = held or node
        if node is None or node is not tree['nodes'][0] and node['uid'] != page.focus_uid:
            self.stats['untoldTabs'] += 1
            return
        self.document_for(page, tree)
        if node is tree['nodes'][0]: self.give_the_document_the_focus_unheard()
        self.speak('focus', tab['t'], page, dict(self.node_info(node), inDialog=False), lambda: None, report=True, tree_at=None if tree['t'] == page.last['t'] else tree['t'], stop_if_silent=True)
        self.read_from(page.last)
        if node['uid'] != page.focus_uid: page.focus_uid, page.focus_name = node['uid'], None      # so that the Tab that comes back to the element is a new stop

    def tell_focus_not_taken(self, page, t):
        """The stop of a Tab to an element NVDA's focus does not follow (`takes_no_focus`): NVDA says nothing, and NVDA+Tab says the element that kept NVDA's focus, without `focused`. No stop where no Tab came before the
        move (a click). Where the element that had the focus is in the tree no more, nothing is told and it is counted (`untoldTabs`)."""
        if page.tab_at is None or not 0 <= t - page.tab_at <= LATE_FOCUS_MS: return
        if page.focus_uid not in {n['uid'] for n in page.last['nodes']}:
            self.stats['untoldTabs'] += 1
            return
        kept = with_no_focus(page.last, page.focus_uid)
        if page.focus_name is not None: kept = named_while_focused(kept, page.focus_uid, page.focus_name, page.focus_stale_before)
        self.document_for(page, kept)
        self.muted(lambda: (self.doc.refresh(), self.doc.gain_focus()))      # NVDA's object of the focus is made of the tree it was read from: of this one it has no state focused
        node = focus_node(kept)
        self.speak('focus', t, page, dict(self.node_info(node), inDialog=False), lambda: None, report=True, stop_if_silent=True)
        self.read_from(page.last)

    def note_tab_that_moved_nothing(self, page, before):
        """Notes a Tab NVDA overrode where the browser's own Tab moved no focus (a page that cancels it): no `focusin` answered it by `before`, and the last tree read after it has the focus where it was. NVDA's focus is then
        on its target, and its next Tab is sent to the page (`take_nvdas_focus`). Nothing where no tree was read in between."""
        target = page.tab_target
        tree = next((s for s in reversed(page.trees) if target and target['t'] <= s['t'] < before), None)
        focused = focus_node(tree) if tree is not None else None
        if focused is None: return
        on_document = page.focus_uid in (None, page.root_uid)
        stayed = focused is tree['nodes'][0] if on_document else focused['uid'] == page.focus_uid
        wanted = by_uid(tree).get(target['uid'])
        if not stayed or wanted is None or wanted is focused: return
        self.emit({'kind': 'tab-differs', 't': target['t'], 'page': page.uid, 'url': page.url, 'nvda': self.node_info(wanted), 'browser': None})
        page.tab_target = None
        if on_document: page.nvda_focus = wanted['uid']

    def take_nvdas_focus(self, page, tree, tab):
        """Gives NVDA the focus it took with the Tab `tab`, which no `focusin` answered, and returns the node of `tree` that has it while the browser's is on the document, or None. NVDA does not send on a Tab it overrides (`_tabOverride`, browseMode.py:2121-2170 of
        release-2026.3.2: with a document focused it always does), so a page that cancels Tab never hears it: the target gets the focus all the same, where the test's own key was cancelled (A11-942, 18515: a dialog's overlay
        cancels every key behind it). The next Tab is then pressed with the caret in the focus, is sent to the page, and is cancelled: the same node is the stop again."""
        target = page.tab_target
        if target is not None and target['t'] == tab['t'] and page.focus_uid == page.root_uid: page.nvda_focus, page.tab_target = target['uid'], None
        return by_uid(tree).get(page.nvda_focus)

    # ---- a stop whose focus the page dropped (A11-982)
    def stop_the_page_may_drop(self, page, told, event):
        """What `tell_focus_left` needs of the stop `told`, or None where no next key can change it: a stop no `focusin` told (`event`), one not of the Tab before it, a frame's document, the `body` element
        itself (which a key then names as BODY while it keeps the focus), and any stop outside agreement mode, the only one that has a phrase to change."""
        if not self.report_focus or event is None or event.get('frame') or event.get('tag') == 'body' or page.tab_at is None: return None
        if not 0 <= event['t'] - page.tab_at <= LATE_FOCUS_MS: return None
        return {'t': told['t'], 'doc': event.get('doc')}

    def tell_focus_left(self, page, key):
        """Where the next key after a Tab's stop says the document has the focus, the page took it away again: the fleet's probe presses NVDA+Tab after that and hears the document. What NVDA said as the element took
        the focus stays, and a `focus-left` record says what NVDA+Tab says now, for the report to put in the stop's place (format.ts `describe`)."""
        stop, page.tab_stop = page.tab_stop, None
        if stop is None or of_another_document(key, page.last): return
        tree = document_the_key_says(page.trees, stop, key)
        if tree is None: return
        self.document_for(page, tree)
        self.give_the_document_the_focus_unheard()
        repeated = self.repeat_focus(page)
        self.read_from(page.last)
        page.focus_uid, page.focus_name = tree['nodes'][0]['uid'], None      # so that the Tab that comes back to the element is a new stop
        import shapes
        self.emit({'kind': 'focus-left', 't': key['t'], 'page': page.uid, 'url': page.url, 'stopAt': stop['t'], 'repeatFocus': repeated, 'repeatFocusShape': list(shapes.shape_of(repeated))})

    # ---- Tab from NVDA's caret (A11-797)
    def tab_from_the_caret(self, page, event):
        """NVDA in browse mode does not send Tab on to the browser where its caret is away from the focus: `_tabOverride` (browseMode.py:1844-1893, called by `script_tab` and `script_shiftTab`, 1895-1900) focuses the next (Shift: previous)
        focusable node from the caret itself. Asked here of the buffer, over the tree in force at the key, with the focus request caught and what it says discarded: the node it asks for is what the browser's own focus move for this Tab is
        compared with (`tab_override`). Nothing where NVDA does not override: focus mode (its browse-mode scripts are off), no tree in force, nothing focusable that way, or the caret moved by the focus (browseMode.py:1855).
        After NVDA's Control+Home (`note_caret_to_top`) the caret is at the top whatever has the focus, and the override goes from there."""
        snap = tree_in_force(page.trees, event['t'])
        if snap is None or page.caret_top is None and (page.nvda_focus is not None or page.focus_unknown): return      # `nvda_focus`: the caret is in NVDA's focus, so the key goes on to the page
        asked = []
        try:
            self.document_for(page, snap)
            if self.doc.b.passThrough: return
            if page.caret_top is not None and getattr(self.doc, 'top_said', None) is not page.caret_top:      # another document was built since the key: what NVDA said of the top is said to this one
                self.muted(lambda: self.press_control_home(tree_in_force(page.trees, page.caret_top['t']) or page.last, page.caret_top))
                self.read_from(snap)
            self.doc.refresh()
            if page.caret_top is not None: self.caret_to_top(snap)
            self.doc.world.focus_cb = asked.append
            self.muted(lambda: self.doc.b._tabOverride('previous' if event.get('shift') else 'next'))
        except Exception as error: return self.emit({'kind': 'error', 't': event['t'], 'where': 'tab-override', 'message': f'{type(error).__name__}: {error}'})      # NVDA's own code on a tree it was not made for: the Tab is told as the browser's
        finally: self.read_from(page.last)
        node = snap['_pos'].get(asked[0]) if asked else None
        if node is None: return
        page.tab_target = {'uid': node['uid'], 't': event['t'], 'nth': event.get('nth', 0), 'doc': event.get('doc')}
        page.caret_top = None      # NVDA's caret goes with the focus it takes: the next Tab is not taken from the top again, also where no `focusin` follows (the element had the focus, or the page cancels Tab)
        return node

    # ---- where NVDA's caret is, and the test's focus following NVDA's (A11-1084)
    def note_escape(self, page, event):
        """Escape is NVDA's `script_disablePassThrough` (browseMode.py:771-782, gesture `kb:escape` :900): in a focus mode that the focus turned on it goes back to browse mode and keeps the key; in browse mode, in a focus
        mode turned on by hand, and with the focus on a menu's item, it sends the key on. NVDA's own script decides. Where it sends the key on there is nothing to do: the page hears the test's key itself (A11-1093)."""
        if event.get('key') != 'Escape' or any(event.get(modifier) for modifier in ('ctrl', 'shift', 'alt', 'meta')) or page.last is None: return
        self.document_for(page, page.last)
        in_focus_mode = self.doc.b.passThrough
        self.muted(lambda: self.doc.b.script_disablePassThrough(KeyOfTheTest()))
        if in_focus_mode and not self.doc.b.passThrough: page.left_by_escape = page.focus_uid

    def note_arrival(self, page, node):
        """A focus move to `node`. The browser raises one only where the focus has changed: one to the node whose focus mode `Escape` left, which NVDA still has for its focus, says that the focus left it unheard and has
        come back. NVDA had the document in between, so this is an arrival, and NVDA decides its mode on it (`event_gainFocus`)."""
        left, page.left_by_escape = page.left_by_escape, None
        if left is None or not left == node['uid'] == page.focus_uid: return
        self.document_for(page, page.last)
        self.put_the_focus_on_the_document(page.last)
        self.read_from(page.last)
        page.focus_uid, page.focus_name = page.root_uid, None

    def put_the_focus_on_the_document(self, snap):
        """NVDA's focus on the document of the tree `snap`, unheard; the document in use is left reading that tree without a focus."""
        self.read_from(with_no_focus(snap, snap['nodes'][0]['uid']))
        self.give_the_document_the_focus_unheard()

    def note_caret_to_top(self, page, event):
        """Control+Home in browse mode is NVDA's own key: its caret goes to the top of the document and the focus stays (cursorManager.py:526 `script_topOfDocument`), so the next Tab is taken from there (`_tabOverride`,
        browseMode.py:2132: the caret was not last moved by the focus). NVDA speaks the top line as it goes (`_caretMovementScriptHelper`, cursorManager.py:242), and counts what it says next against the containers of what
        it last spoke in the document (speech/speech.py:1588 and :1636-1645, kept at :1992): the next Tab's stop says none that the top line said. So the script is run here, over the tree in force at the key, and its words
        dropped. What NVDA remembers of them is kept, as it did say them. In focus mode the key is the field's."""
        if not (event.get('ctrl') and event.get('key') == 'Home') or event.get('shift') or event.get('alt') or event.get('meta') or page.last is None: return
        snap = tree_in_force(page.trees, event['t']) or page.last
        self.document_for(page, snap)
        if not self.doc.b.passThrough:
            page.caret_top = event
            start = len(self.driver.SPY.sequences)
            try:
                with going_on_with(page): self.press_control_home(snap, event); self.driver._flush()
            except Exception as error: self.emit({'kind': 'error', 't': event['t'], 'where': 'top-said', 'message': f'{type(error).__name__}: {error}'})      # NVDA's own code on a tree it was not made for
            del self.driver.SPY.sequences[start:]
        self.read_from(page.last)

    def press_control_home(self, snap, key):
        """NVDA's own Control+Home on the document in use, over the tree `snap`, for the `keydown` `key`. The document is marked as having said that key's top line: one built later has not."""
        self.doc.top_said = key
        self.read_from(snap)
        self.doc.refresh()
        self.driver.press(self.doc.b, 'control+home')

    def caret_to_top(self, snap):
        """NVDA's caret at the top, and the document for its focus: the override is asked whether the caret is in the focused node, and from the top it is in none that a page's script or load focused further down."""
        import textInfos
        self.put_the_focus_on_the_document(snap)

        def to_top():
            top = self.doc.b.makeTextInfo(textInfos.POSITION_FIRST)
            top.collapse()
            self.doc.b.selection = top
            self.doc.b._lastCaretMoveWasFocus = False
        self.muted(to_top)

    def follow_nvdas_focus(self, page, event, node):
        """Where the test asked to follow NVDA's focus, the page holds the Tab `event` (LISTENER) until it is told which element NVDA's override goes to, or that there is none. The move is recorded: a reading that
        moved the test's focus says so, once the move is made (cdp.py tells of it)."""
        followed = None
        if node is not None:
            followed = {'kind': 'focus-followed', 't': event['t'], 'page': page.uid, 'url': page.url, 'node': self.node_info(node)}
            if node['uid'] == page.focus_uid: self.move_focus(page, page.last, node, event['t'])      # the browser has it already: no focus move will tell the stop, and NVDA reads it
        self.release_tab(event.get('hold'), None if node is None else node.get('backendId'), followed)

    def time_the_tab_from(self, page, t):
        """A held Tab was let go at `t`: the focus move that answers it comes after that, however long the hold was, and no tree read before it shows where that move went (`note_tab_that_moved_nothing`)."""
        if page.tab_at is not None: page.tab_at = t
        for waiting in (page.tab_target, page.silent_tab):
            if waiting is not None: waiting['t'] = t

    def tab_target_of(self, page, snap, node, e):
        """The node NVDA's override of the Tab that `e` answers focused, in `snap`, where it is another node than the browser's `node`: None where no override is pending, where the move came long after the key (a Tab that moved no focus), or where `snap` has no such node."""
        target = page.tab_target
        if target is None or not came_after(e, target) or e['t'] - target['t'] > LATE_FOCUS_MS or target['uid'] == node['uid']: return None
        return by_uid(snap).get(target['uid'])

    def tab_override(self, page, snap, node, e):
        """(the node whose stop `e`, the browser's focus move for a Tab, is told as, and whether that is already told). A Tab NVDA overrode (`tab_from_the_caret`) puts the focus on its target, wherever the browser's own focus went: on the target itself nothing changes; before the target
        in the tree (the skip link) the target is told in its place, and the browser's later arrival at it is not a second stop (`focus_sampled`); after the target (a focusable paragraph that holds the first link) the target is told first, then the browser's stop.
        What is stepped over is kept for a key the test sends to the browser's focus (`return_to_the_browsers_focus`), and is not `lost`: nothing failed to be told."""
        wanted, page.tab_target = self.tab_target_of(page, snap, node, e), None
        if wanted is None: return node, False
        order = [n['uid'] for n in snap['nodes']]
        before = order.index(node['uid']) < order.index(wanted['uid'])
        # the page moved the focus on as it arrived (`passedOn`, LISTENER): NVDA's `setFocus()` on the element before is passed on the same way, and it says where the focus rests alone (A11-1113, fleet capture of moves-on-focus)
        if not before and e.get('passedOn'): return node, False
        self.emit({'kind': 'tab-differs', 't': e['t'], 'page': page.uid, 'url': page.url, 'nvda': self.node_info(wanted), 'browser': self.node_info(node)})      # in every run: the test's browser is not moved, so a reader is told (A11-1084)
        told_from, told_node = as_nvdas_focus_leaves(page.trees, snap, wanted)
        if self.move_focus(page, told_from, told_node, e['t'], in_dialog=bool(e.get('inDialog')), diagnostics={'tabOverride': {'steppedOver': self.node_info(node)}}, judged_at={'t': e['t'], **seen_as_next(snap, node, wanted, e)}) is None: return node, False
        if takes_no_focus(node): return wanted, True      # NVDA does not take the focus the browser gave: the target is the one stop, and nothing is stepped over
        if not before: return node, False
        page.focus_sampled = 'told'; page.stepped_over = (snap, node, e)
        return wanted, True

    def return_to_the_browsers_focus(self, page):
        """The test acts on the browser's focus (a printable key, Enter or Space) where NVDA's override put its own on a later node: the stop the browser's focus is on is told now, as the focus move it was, and then the key is handled. Else "Tab, then
        type a user name" would lose the field's echo."""
        stepped, page.stepped_over = page.stepped_over, None
        if stepped is None: return
        snap, node, e = stepped
        page.focus_sampled = None
        self.move_focus(page, snap, node, e['t'], in_dialog=bool(e.get('inDialog')), event=e)      # a stop NVDA says nothing on is not lost: the override took the focus from it
