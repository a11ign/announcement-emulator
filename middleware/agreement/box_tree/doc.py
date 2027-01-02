"""The box's document as NVDA's own Python reads it: `LivePage` (q3/livepage.py) with its buffer and nodes taken from the record in place of a browser's tree. Import it after `predictor.nvda.boot_nvda`.

No key reaches a browser: what a key did in the box's browser is in the record, and `run` delivers it."""
import globalVars, treeInterceptorHandler
import IAccessibleHandler

import driver, livepage, objlayer, standin

from box_tree import markup, nodes

L = driver.L


class BoxFacade(objlayer.Facade):
    def accRole(self, c=0): return self.pn.msaa_role()


class BoxWorld(objlayer.World):
    def facade(self, pn):
        if pn.ix not in self._f: self._f[pn.ix] = BoxFacade(pn, self)
        return self._f[pn.ix]


class NoBrowser:
    """The session of a document that no browser holds: every input is refused, and counted."""
    def __init__(self): self.refused = []
    def __getattr__(self, what): return lambda *a, **k: self.refused.append(what)


class BoxDoc(livepage.LivePage):
    def __init__(self, address=None):
        self.s = NoBrowser(); self.address = address
        self.b = None; self.world = None; self.focus_ix = None; self._scrolled = False; self._uids = None; self.navigated = {}

    def load(self, text, chain=None, offset=None, edit=None):
        """The buffer the box had: its markup, what the browser said of the focus, and the cursor's offset as NVDA counts it. With no offset the caret goes on as NVDA carries it over a new buffer (storage.cpp:742-760)."""
        buffer = markup.parse(text)
        if edit: edit(buffer)
        focused = None if self.b is None else self.focus_ix
        self.world = BoxWorld(nodes.build(buffer, chain, self.address))
        self._uids = None      # of the world before, as `LiveDoc.refresh` forgets them
        self._raised_from = self.world      # `LiveDoc.settle` offers the state changes since this tree; there is no later one to read
        self.world.focus_cb = self._focus_cb; self.world.action_cb = self._action_cb; self.world.scroll_cb = self._scroll_cb; self.world.sel = None; L.world = self.world
        self._reach_objects(self.world)
        first = self.b is None
        carried = [] if first else L.buffers[self.b._h].selection_identifiers()
        sel = (0, 0) if first else L.buffers[self.b._h].sel
        replaced = [] if first else [self.b._h]
        L._n += 1; handle = L._n; L.buffers[handle] = buffer
        native = L.VBufRemote_bufferHandle_t(); native.value = handle
        if first:
            self.b = driver.EmuBuffer.__new__(driver.EmuBuffer)
            self.b.__init__(native, self.world.root.value(), self.world.root.name())
        self.b.VBufHandle = native; self.b._h = handle; buffer.sel = sel
        if offset is None: buffer.correct_selection(carried)
        else:
            at = markup.code_point_offset(buffer.all_text(), offset)
            buffer.sel = (at, at)
        self.root_obj = self.obj(self.world.root.ix)
        self.b.rootNVDAObject = self.root_obj; self.b.rootDocHandle = markup.HANDLE; self.b.rootID = self.world.root.ix
        treeInterceptorHandler.runningTable.clear(); treeInterceptorHandler.runningTable.add(self.b)
        self.b._emuLive = self
        for old in replaced: L.VBuf_destroyBuffer(old)
        self._point_focus(chain, focused, first)

    def _reach_objects(self, world):
        """The natives by which NVDA reaches an object from an ID, over this world (emu/live.py `LiveDoc.refresh`)."""
        def find_content_descendant(binding, hwnd, uid, what, id_ref, offset_ref):
            found = objlayer.find_content_descendant(world, world.facade(world.by_ix[uid]), what)
            if found is not None: standin._set(id_ref, found[0]); standin._set(offset_ref, found[1])
            return 0

        def accessible_object_from_event(window, object_id, child_id):
            node = world.by_ix.get(child_id)
            return (world.facade(node), 0) if node is not None else None

        L.nvdaInProcUtils_IA2Text_findContentDescendant = find_content_descendant
        IAccessibleHandler.accessibleObjectFromEvent = accessible_object_from_event

    def _point_focus(self, chain, focused, first):
        """NVDA's focus after a new buffer: the object the chain names, else the one that had it, else the document."""
        named = markup.own_id(chain[0]['uniqueID']) if chain and 'uniqueID' in chain[0] else focused
        self.focus_ix = named if named in self.world.by_ix else self.world.root.ix
        if first: self.b._hadFirstGainFocus = True
        globalVars.focusObject = self.root_obj; globalVars.focusAncestors = []; globalVars.focusDifferenceLevel = 0
        if self.focus_ix != self.world.root.ix: self.set_focus(self.obj(self.focus_ix))
        else:
            import api
            api.setNavigatorObject(self.root_obj, isFocus=True)

    def refresh(self):
        """There is no browser to read again."""
        return []

    def refresh_in_place(self): pass

    def focus_event(self):
        """The box's focus event on the object `load` named."""
        self.gain_focus()

    def census(self):
        counted = {}
        for node in self.world.by_ix.values(): counted[node.role] = counted.get(node.role, 0) + 1
        return {'heading': counted.get('heading', 0), 'link': counted.get('link', 0), 'graphic': counted.get('image', 0),
                'landmark': sum(counted.get(role, 0) for role in nodes.LANDMARKS), 'roles': counted}
