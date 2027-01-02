"""Layer 0 + 5 for focus-driven keys: a live Chrome session whose Tab (and later other keys) is real, whose tree is re-read after each key,
and whose focus change is delivered to NVDA's own browse-mode event_gainFocus. The buffer is REBUILT from each new tree (NVDA updates
incrementally from events); the caret is carried over as storage.cpp does when it replaces a subtree: to the deepest field it was in that the new buffer still has (Buffer.correct_selection)."""
import time, hashlib, ctypes, weakref, boot
import driver, objlayer, standin, capture, textInfos, controlTypes, globalVars
import session as launcher      # not `session`: LiveDoc takes an argument of that name (a browser it did not launch)
import NVDAObjects.IAccessible as NI
import treeInterceptorHandler
from objlayer import HWND

L = driver.L
ARROWS = {'upArrow': ('ArrowUp', 0), 'downArrow': ('ArrowDown', 0), 'leftArrow': ('ArrowLeft', 0), 'rightArrow': ('ArrowRight', 0),
          'control+leftArrow': ('ArrowLeft', 2), 'control+rightArrow': ('ArrowRight', 2), 'home': ('Home', 0), 'end': ('End', 0), 'control+home': ('Home', 2), 'control+end': ('End', 2)}

# The state bits no state change is raised for: the focus has its own event, and what is on the screen is worked out when it is asked for
UNRAISED_STATES = standin.CONST['STATE_SYSTEM_FOCUSED'] | standin.CONST['STATE_SYSTEM_FOCUSABLE'] | standin.CONST['STATE_SYSTEM_OFFSCREEN']

# The states a buffer holds as one attribute and builds nothing else from (`PN.msaa_state`): what a Tab changes, the focus and what is off the screen as the page scrolls to it
PATCHED_STATES = {'focused': standin.CONST['STATE_SYSTEM_FOCUSED'], 'offscreen': standin.CONST['STATE_SYSTEM_OFFSCREEN']}

def _unpatched(node):
    return {**node, 'state': {name: value for name, value in node.get('state', {}).items() if name not in PATCHED_STATES}}

def _only_patched(built, nodes):
    """The nodes of `nodes` that differ from those a buffer was built from (`built`) in `PATCHED_STATES` and in nothing else, or None where anything else differs, and the buffer is to be built anew.
    A tree whose nodes carry no id is built anew too: a buffer of it finds none of the caret's fields again (`Builder.add_control`)."""
    if built is None or len(built) != len(nodes) or nodes[0].get('uid') is None: return None
    changed = []
    for was, node in zip(built, nodes):
        if was == node: continue
        if _unpatched(was) != _unpatched(node): return None
        changed.append(node)
    return changed

def _identity(pn):
    """What a node is known by in the tree read before and the one read now: the page's id for it, or its index in a tree that has none (`_same_node`)."""
    return pn.uid if pn.uid is not None else pn.ix

def _states(pn):
    """What NVDA's states of a node are made from, less the bits no state change is raised for: the MSAA and IA2 bits, and the two attributes it makes states of."""
    return (pn.msaa_state() & ~UNRAISED_STATES, pn.ia2_state(), pn.raw.get('hasPopup'), pn.raw.get('sortDirection'))

def _states_changed(was, pn):
    """Whether `pn` was in the tree before (`was`, its nodes by `_identity`) with other states. A node new to the tree has not changed a state."""
    before = was.get(_identity(pn))
    return before is not None and _states(before) != _states(pn)

class LiveDoc:
    def __init__(self, case_html=None, url=None, port=8765, history=None, session=None):
        """A system test's page (`case_html`, wrapped as ChromeLib._writeTestFile wraps it), or a live address (`url`), or a browser this did not launch: `session`
        answers what `launcher.Session` (emu/session.py) answers (dump, key, focus, action, scroll, click, eval, close), and nothing is launched or navigated (the middleware, A11-208)."""
        if session is not None:
            self.s = session; self.navigated = {}
        elif url is None:
            key = hashlib.sha1(case_html.encode()).hexdigest()[:12]
            page = capture.CACHE / f'live-{key}.html'
            page.write_text(capture.WRAP.format(title='NVDA Browser Test Case', case=case_html))
            self.s = launcher.Session(page, port=port); time.sleep(1.5)
        else:
            self.s = launcher.Session(url=url, port=port); self.navigated = self.s.navigate(url)
            if history:      # addresses the browser has visited before: a link to one is announced `visited`. The page is loaded again so that its links are styled by them.
                self.s.add_history(history); self.s.reload()
        self.b = None; self._built = None; self.world = None; self.focus_ix = None; self._scrolled = False
        boot.click_hook = self._click_cb
        self.refresh()
        self._raised_from = self.world      # the tree whose state changes the focus chain was last offered: a read that raises none (a scroll, NVDA+Tab) leaves it
        self.b._hadFirstGainFocus = True
        globalVars.focusObject = self.root_obj; globalVars.focusAncestors = []; globalVars.focusDifferenceLevel = 0   # focus starts on the document
        import api; api.setNavigatorObject(self.root_obj, isFocus=True)      # NVDA starts with the navigator object on the focus

    def refresh(self):
        nodes, focus_ix = self.s.dump()
        root = standin.build_platform_tree(nodes)
        replaced = [b._h for b in treeInterceptorHandler.runningTable]      # this document's last buffer, or that of the document before it; read before `self.b._h` names the new one
        self.world = objlayer.World(root); self.world.focus_cb = self._focus_cb; self.world.action_cb = self._action_cb; self.world.scroll_cb = self._scroll_cb; self.world.sel = self.s.sel; self.focus_ix = focus_ix; L.world = self.world; self._uids = None      # `_uids`: the nodes of this read by their id, made when `_same_node` first asks
        def _fcd(binding, hwnd, uid, what, idRef, offRef, _w=self.world):
            r = objlayer.find_content_descendant(_w, _w.facade(_w.by_id[uid]), what)
            if r is None: return 0
            standin._set(idRef, r[0]); standin._set(offRef, r[1]); return 0
        L.nvdaInProcUtils_IA2Text_findContentDescendant = _fcd
        import IAccessibleHandler
        # AccessibleObjectFromEvent(window, OBJID_CLIENT, uniqueID) -> (IAccessible, childID): Chromium resolves a unique ID as childID
        def _aofe(window, objectID, childID, _w=self.world):
            pn = _w.by_id.get(childID)
            return (_w.facade(pn), 0) if pn is not None else None
        IAccessibleHandler.accessibleObjectFromEvent = _aofe
        L.register_tree((HWND, root.unique_id), nodes)
        changed = None if self.b is None else _only_patched(self._built, nodes)
        if changed is None: h = L.VBuf_createBuffer(None, HWND, root.unique_id, 'gecko_ia2')
        else: h = self.b._h; self._patch(changed)
        self._built = nodes
        vh = L.VBufRemote_bufferHandle_t(); vh.value = h
        first = self.b is None
        carried = [] if first else L.buffers[self.b._h].selection_identifiers()      # the fields the caret is in, to find again in the new buffer
        if first:
            self.b = driver.EmuBuffer.__new__(driver.EmuBuffer)
            self.b.__init__(vh, root.raw.get('url'), root.raw.get('name'))
        sel = (0, 0) if first else L.buffers[self.b._h].sel
        self.b.VBufHandle = vh; self.b._h = h; L.buffers[h].sel = sel
        L.buffers[h].correct_selection(carried)      # storage.cpp:742-760: the caret goes to the deepest field it was in that is still there, not to the number it had
        self.root_obj = self.obj(root.ix)
        self.b.rootNVDAObject = self.root_obj; self.b.rootDocHandle = HWND; self.b.rootID = root.unique_id
        # This buffer alone is in the table. An object finds its tree interceptor there (by window and unique id, which every document here shares), and one of an earlier document answers with that document's
        # address: NVDA+Tab then said "same page" of a link by the page read before this one (A11-607). NVDA on Windows drops the interceptor of a document that has gone (treeInterceptorHandler.cleanup).
        treeInterceptorHandler.runningTable.clear(); treeInterceptorHandler.runningTable.add(self.b)
        self.b._emuLive = self
        for old in replaced:
            if old != h: L.VBuf_destroyBuffer(old)      # each holds a node for every node of the page: kept, they grew the reader by about 235 MB a page (A11-812)
        return nodes

    def _patch(self, changed):
        """Have the buffer in use hold the `PATCHED_STATES` of the tree just read: of all that a buffer holds, the one thing that differs (`_only_patched`). Building it again from every node at each Tab took about
        70 ms on a page of 1,500 nodes, and 500 Tabs 40 ms apart fell minutes behind (A11-1233)."""
        buffer = L.buffers[self.b._h]
        for node in changed:
            field = buffer.by_id.get((HWND, self.world.by_ix[node['ix']].unique_id))
            if field is None: continue      # a node the buffer has no field for: one below a leaf
            for name, bit in PATCHED_STATES.items():
                attribute = f'IAccessible::state_{bit}'      # as `Builder.fill` names a state
                if node.get('state', {}).get(name): field.attrs[attribute] = '1'
                else: field.attrs.pop(attribute, None)

    def obj(self, ix):
        pn = self.world.by_ix[ix]
        o = NI.IAccessible(windowHandle=HWND, IAccessibleObject=self.world.facade(pn), IAccessibleChildID=0, event_windowHandle=HWND, event_objectID=-4, event_childID=pn.unique_id)
        return o      # its tree interceptor is found the way NVDA finds it: ChromeVBuf.__contains__ (an object inside role=application is NOT in the buffer)

    def set_focus(self, obj):
        """api.setFocusObject (api.py), reduced to the part that decides the ancestors NVDA will report: the focus line is the new object's
        container chain, joined to the old line where they meet, and focusDifferenceLevel is the index at which the new part starts."""
        old = list(globalVars.focusAncestors) + ([globalVars.focusObject] if globalVars.focusObject else [])
        ancestors, tmp, level = [], obj, 0
        while tmp:
            hit = next((i for i in range(len(old) - 1, -1, -1) if tmp == old[i]), None)
            if hit is not None:
                orig = old[:hit + 1]
                if ancestors and orig: ancestors[0].container = orig[-1]
                ancestors = orig + ancestors; level = hit + 1
                break
            ancestors.insert(0, tmp)
            c = tmp.container; tmp.container = c; tmp = c
        del ancestors[-1]
        globalVars.focusAncestors = ancestors; globalVars.focusDifferenceLevel = level; globalVars.focusObject = obj
        import api, config      # eventHandler.doPreGainFocus: the navigator object follows the focus when the review cursor is set to
        if config.conf['reviewCursor']['followFocus']: api.setNavigatorObject(obj, isFocus=True)

    def gain_focus(self):
        if self.focus_ix not in self.world.by_ix: return      # the focus is nowhere (-1), or on a node cut from this tree: Chromium has no node to raise the event on (A11-841)
        obj = self.obj(self.focus_ix)
        self.set_focus(obj)
        self.b.event_gainFocus(obj, lambda: obj.event_gainFocus())

    def place_caret(self, text_marker):
        for s, e, t in driver.lines(self.b):
            if text_marker in t: driver.set_caret(self.b, s); return
        raise RuntimeError('marker not found')

    def press(self, key):
        i = len(driver.SPY.sequences)
        browser_keys = {'tab': ('Tab', 0), 'shift+tab': ('Tab', 8), 'enter': ('Enter', 0), 'space': ('Space', 0)}
        if key in ('tab', 'shift+tab', 'enter', 'space') and not self.b.passThrough: self.browse_mode_script_key(key)
        elif key in browser_keys and not self.b.passThrough or key in ('tab', 'shift+tab'):
            name, mods = browser_keys[key]; self.s.key(name, mods); self.settle(moves_focus=True)
        elif key in browser_keys:        # focus mode: the key goes to the page
            name, mods = browser_keys[key]; self.s.key(name, mods); self.settle()
        elif key in ARROWS and self.b.passThrough: self.focus_mode_arrow(key)
        else:
            r = driver.press(self.b, key)
            if self._scrolled: self._scrolled = False; self.refresh_in_place()      # the browser scrolled for NVDA (IA2 scrollTo): the offscreen states and the actions that depend on them change
            return r
        driver._flush(); return driver.SPY.text_since(i)

    def _focus_sig(self):
        """What identifies the focused node across two reads of the tree (node indexes are renumbered at every read, and the API exposes no
        node id): role, name, tag."""
        n = self.world.by_ix.get(self.focus_ix)
        return (n.role, n.raw.get('name'), n.raw.get('htmlTag')) if n is not None else None

    def settle(self, moves_focus=False, acted=False, stayed=False):
        """Read the tree after an input and deliver what Chromium would have raised, in its order: a focus event if the focus moved (it did when
        the tree has a focus node, and the input was a focus request or the focused node is no longer the same one), then, if the input performed an action, a
        state-change event on each node that may have changed, which NVDAObject.event_stateChange speaks for the focus and its ancestors
        as the difference from what was last spoken. `stayed`: the caller knows by the element itself that the focus is where it was announced. The tree read before may be older than that focus, so that it cannot tell."""
        old = globalVars.focusObject; before = self._focus_sig()
        self.refresh()
        after = self._focus_sig()      # None with no focus node: the focus chain is then treated as for a focus that stayed
        moved = after is not None and not stayed and (moves_focus or after != before)
        if moved: self.gain_focus()
        if acted or not moved:
            was = {_identity(n): n for n in self._raised_from.by_ix.values()}; self._raised_from = self.world
            for o in [globalVars.focusObject] + list(globalVars.focusAncestors):
                try: ix = o.IAccessibleObject.pn.ix
                except AttributeError: continue
                node = self._same_node(o.IAccessibleObject.pn)      # a move keeps the objects of the ancestors it shares with the old focus, which are still on the old tree's nodes
                if node is None: continue      # a node of the focus chain that the new read no longer holds (a closed menu's link): there is no state of it to say
                o.IAccessibleObject = self.world.facade(node); o._treeInterceptor = weakref.ref(self.b) if o is old else getattr(o, '_treeInterceptor', None)
                o.invalidateCache()
                # Chromium raises a state change on a node whose states changed, and on no other. NVDA keeps the states it has said of an object, so the focus is offered every tree; an ancestor never spoken has none kept, and would say them all (A11-1254)
                if o is globalVars.focusObject or _states_changed(was, o.IAccessibleObject.pn): o.event_stateChange()

    def _same_node(self, pn):
        """The node of the tree just read that is `pn`, a node of the one before: by the id the page's node has (`uid`), since indexes are renumbered at every read (a node added before it moves it: a typed key's read had the focused editor at
        another index, and its old one held a table row, which NVDA's focus object then was). A tree whose nodes carry no id is matched by index, as it always was."""
        uid = pn.raw.get('uid')
        if uid is None: return self.world.by_ix.get(pn.ix)
        if self._uids is None: self._uids = {n.raw['uid']: n for n in self.world.by_ix.values() if n.raw.get('uid') is not None}
        return self._uids.get(uid)

    def refresh_in_place(self):
        """Re-read the tree when nothing but the page's scroll position moved: the focus chain keeps its nodes (same indexes), pointed at the new tree."""
        self.refresh()
        for o in [globalVars.focusObject] + list(globalVars.focusAncestors):
            try: ix = o.IAccessibleObject.pn.ix
            except AttributeError: continue
            node = self._same_node(o.IAccessibleObject.pn)
            if node is not None: o.IAccessibleObject = self.world.facade(node); o.invalidateCache()

    def _click_cb(self, x, y):
        # node locations are screen coordinates; the browser takes viewport coordinates: subtract the top web area's origin (measured: 10, 153 in this window)
        loc = self.world.root.raw.get('location') or {}
        self._focus_requested = True; self._acted = True; self.s.click(x - loc.get('left', 0), y - loc.get('top', 0))

    scroll_browser = True      # False: NVDA's scrollIntoView (IA2 scrollTo) is not delivered to the browser; the Q3 sweeps do that to run in seconds, not minutes

    _pending_scroll = None      # the node NVDA last asked the browser to scroll into view while scroll_browser was off, by its uid: an index names a node of one read of the tree only

    def _scroll_cb(self, ix):
        if not self.scroll_browser: self._pending_scroll = self.world.by_ix[ix].uid; return
        self.s.scroll(ix); self._scrolled = True

    SCROLL_SETTLE = 1.5      # seconds: a page's handlers for the scroll run before the tree is read again (ICO's listener is rate-limited to 500 ms)

    def deliver_pending_scroll(self):
        """Scroll the browser to where NVDA's caret last asked it to (IA2 scrollTo), once, and read the tree again. With scroll_browser off a key does not scroll,
        so this is the one scroll that puts the page where the fleet's sits when its read-through ends and the sweeps begin. Returns whether the page was scrolled:
        not when there was no request, or the node it named is no longer in the tree."""
        uid, self._pending_scroll = self._pending_scroll, None
        node = next((pn for pn in self.world.by_ix.values() if uid is not None and pn.uid == uid), None)
        if node is None: return False
        self.s.scroll(node.ix); time.sleep(self.SCROLL_SETTLE); self.refresh_in_place()
        return True

    def _action_cb(self, ix):
        self._focus_requested = True; self._acted = True; self.s.action(ix)

    def _focus_cb(self, ix):
        self._focus_requested = True; self._focus_moved = True; self.s.focus(ix)

    def browse_mode_script_key(self, key):
        """Tab, Enter and Space in browse mode are NVDA's own scripts (script_tab, script_activatePosition...): _tabOverride finds the next focusable node from the virtual caret
        and focuses it (obj.setFocus -> accSelect -> the browser), or else the key is sent on (gesture.send) to the browser. Either way the
        tree is re-read and the focus event NVDA would have received is delivered."""
        import scriptHandler
        name, mods = {'tab': ('Tab', 0), 'shift+tab': ('Tab', 8), 'enter': ('Enter', 0), 'space': ('Space', 0)}[key]
        g = driver.Gesture(key); self._focus_requested = False; self._focus_moved = False; self._acted = False
        def send(_=None): self.s.key(name, mods); self._focus_requested = True; self._focus_moved = key in ('tab', 'shift+tab')
        g.send = send
        sc = scriptHandler._getObjScript(self.b, g, [])
        if sc is None: send(); sc = lambda _g: None
        sc(g)
        if self._focus_requested: self.settle(moves_focus=self._focus_moved, acted=self._acted)

    def focus_mode_arrow(self, key):
        """An arrow key in focus mode goes to the page: NVDA's own EditableText script on the focused object runs, calls gesture.send()
        (here: the key goes to Chrome and the tree is re-read, the focused object pointed at the new tree's node), and then compares
        the caret before and after and speaks it with NVDA's own caret-moved helper."""
        name, mods = ARROWS[key]; obj = globalVars.focusObject
        g = driver.Gesture(key)
        def send(_=None):
            self.s.key(name, mods); self.refresh(); self.repoint(obj)
        g.send = send
        sc = obj.getScript(g)
        if sc is None: raise NotImplementedError(f'no object script for {key} on {type(obj).__mro__[:3]}')
        sc(g)

    def repoint(self, obj):
        """The focused NVDAObject keeps its identity across a refresh; its IAccessible is the new tree's facade for the same node. With neither that node nor one at its number in the new tree, it is left as it was."""
        node = self._same_node(obj.IAccessibleObject.pn) or self.world.by_ix.get(obj.IAccessibleObject.pn.ix)
        if node is None: return
        obj.IAccessibleObject = self.world.facade(node)
        obj._treeInterceptor = weakref.ref(self.b)

    def close(self): self.s.close()
