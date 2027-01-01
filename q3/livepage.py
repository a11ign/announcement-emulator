"""A live page in the emulator, driven the way the worker drives NVDA: keys NVDA's own scripts answer, with the browser told what NVDA would tell it."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'emu'))
import boot, driver, live, globalVars


class LivePage(live.LiveDoc):
    scroll_browser = False      # sweeps run in seconds, not minutes: NVDA's scrollIntoView is not delivered to the browser (see live.LiveDoc.scroll_browser)

    _held_scrolls = ()      # the uid of each node NVDA asked to scroll to while its scrolls did not reach the page, in order, none twice in a row

    def caret(self): return tuple(driver.L.buffers[self.b._h].sel)

    def go_live(self):
        """From here on NVDA's scrolls reach the page, through a session whose `scroll` answers whether the tree changed (middleware/runtime/lists_as_scrolled.py). Those asked for while they did not go first, in
        order: each caret move of the read-through ends in one (browseMode.py `_set_selection`, `:1973`), and what the page does of each is what its sweeps begin on (A11-1199). A node that has gone is passed over."""
        self.scroll_browser = True
        held, self._held_scrolls = self._held_scrolls, ()
        at = {pn.uid: pn.ix for pn in self.world.by_ix.values()}
        if self.s.scroll_through([at[uid] for uid in held if uid in at]): self._scrolled = True
        self._read_what_scrolled()

    def _scroll_cb(self, ix):
        """NVDA says a target and then scrolls to it (browseMode.py `_quickNavScript`: `item.report()`, then `item.moveTo()`): the words are of the tree in hand, and the tree is read again after the script.
        While scrolls do not reach the page (the read-through), each is held for `go_live`."""
        if not self.scroll_browser:
            uid = self.world.by_ix[ix].uid
            if self._held_scrolls[-1:] != (uid,): self._held_scrolls += (uid,)
            return super()._scroll_cb(ix)
        if self.s.scroll(ix): self._scrolled = True

    def _read_what_scrolled(self):
        """The next target is looked for in the page as the scroll left it."""
        if self._scrolled: self._scrolled = False; self.refresh_in_place()

    def quick_press(self, key):
        """One key as `nvda.perform` / `nvda.press` sends it. In focus mode a letter is the page's input, not NVDA's command (the worker met this on
        2,122 captures and answers it with Escape); otherwise it is NVDA's own script, and a focus change the script asked for reaches the browser
        and comes back as the focus event."""
        self._focus_requested = False; self._focus_moved = False; self._acted = False
        k = key.lower()
        if k == 'escape': return self._escape()
        if k in ('enter', 'tab', 'shift+tab', 'space'): return self.press(key)
        if self.b.passThrough and (len(k) == 1 or (k.startswith('shift+') and len(k) == 7)):      # focus mode: NVDA speaks the typed character
            import speech.speech; speech.speech.speakTypedCharacters(k[-1].upper() if k.startswith('shift+') else k)
            driver._flush(); return
        driver.press(self.b, key)
        if self._focus_requested: self.settle(moves_focus=True)
        self._read_what_scrolled()

    def _escape(self):
        """kb:escape is browse mode's disablePassThrough: out of focus mode if in it; in browse mode it sends the key on to the page."""
        g = driver.Gesture('escape')
        def send(_=None): self.s.key('Escape'); self.settle()
        g.send = send
        import scriptHandler
        sc = scriptHandler._getObjScript(self.b, g, [])
        if sc is None: send(); return
        sc(g); driver._flush()

    def census(self):
        """Counts by chrome.automation role, to compare with the worker's accessibility-tree census (`censusFromAXTree`)."""
        n = {}
        def walk(pn, top):
            if pn.raw.get('role') == 'rootWebArea' and not top: return      # the worker's census is Accessibility.getFullAXTree, one frame; an iframe's document is not in it
            n[pn.raw.get('role')] = n.get(pn.raw.get('role'), 0) + 1
            for k in pn.kids: walk(k, False)
        walk(self.world.root, True)
        landmarks = sum(n.get(r, 0) for r in ('banner', 'complementary', 'contentInfo', 'main', 'navigation', 'search', 'form', 'region'))
        return {'heading': n.get('heading', 0), 'link': n.get('link', 0), 'graphic': n.get('image', 0) + n.get('graphicsSymbol', 0), 'landmark': landmarks, 'roles': n}
