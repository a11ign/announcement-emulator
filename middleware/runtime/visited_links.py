"""Which links Chromium would hold as visited for a person with a normal profile (A11-1164). The protocol's accessibility tree does not say, and a Playwright context keeps no history, so an account is kept here from what the
browser says of each navigation (cdp.py feeds it), and the link nodes of a tree are marked from it. Plain data in and out, with no connection of its own.

The rule is Chromium's (lines are 159 / 160; middleware/docs/rules.md `link-words`):
* a link is looked up by its whole address with the fragment, the top-level site and the origin of its frame (`visited_link_state.cc`), and an address is also entered as a link of its own site to itself (`visited_link.cc:9-24`);
* an entry needs a top-level address and a frame address, the frame's being the origin of the document that asked for the navigation, which a test's `goto` has not (`history_backend.cc:287/288`, `history_tab_helper.cc`);
* a same-document navigation to the address the page is already at, without a user gesture, is not entered (`navigation_request.cc:9758/10033`). The gesture is a person's: a key or a press the page was sent in the five
  seconds before the call (`user_activation_state.h:23`), and not a driver's script alone, which gives Chromium one too (A11-1223);
* such an entry marks the documents that are open as well, as Chromium restyles their links when it makes one (`visitedlink_reader.cc:140/139`, `page.cc:803/820`, `visited_link_state.cc:170`);
* frames loaded with the page are left out (`history_tab_helper.cc:528-536`, 160).

Who asked is named by the browser only for a frame in a process of its own. A frame kept in the page's process is told on the page's session (Playwright's headless shell, unless site isolation is asked for), so where the
page holds documents of other origins than the one taken, the document that the navigation loads (a reload apart) is asked for its referrer (A11-1184): `committed` returns the question and `referred` takes the answer. No referrer (`noreferrer`, a
`no-referrer` policy, https to http), or one of an origin the page did not hold, leaves the origin that was taken.

A document knows the entries made up to and including the navigation that loaded it, those a history call made with a gesture, and those a new tab made.
Chromium marks the open documents for every entry; for the others this account does not.
"""
import threading
import time
from urllib.parse import urlsplit

ENTERED_SCHEMES = ('http', 'https', 'file')      # what is in a history: not `about:`, `data:` or `javascript:`
# `frameStartedNavigating`'s types: a history entry that is loaded again, and a move within the document that the browser began and not the page
GESTURE_LASTS = 5.0      # seconds that a key or a press stays a user gesture (`user_activation_state.h:23`, `kActivationLifespan`)
LOADED_AGAIN = ('reload', 'historyDifferentDocument', 'historySameDocument')
BROWSERS_MOVE = ('sameDocument', 'historySameDocument')


def origin_of(address):
    """The origin of an address, which stands for its site too: a site needs the public suffix list."""
    parts = urlsplit(address)
    return f'{parts.scheme}://{parts.netloc}'


def address_of(frame):
    """The address of a `Frame` of the protocol, with the fragment."""
    return frame['url'] + frame.get('urlFragment', '')


class Account:
    """The entries of one browser context, each with its place in the order they were made."""
    def __init__(self): self.entries = {}; self.live = set(); self.made = 0; self.held_back = {}      # `live`: the entries that open documents know too;  `held_back`: (page, address) -> the origins of a history call that waits for its entry to be loaded again

    def place(self):
        self.made += 1
        return self.made

    def enter(self, address, top, frame, place=None):
        """`address` as followed from a document of the origin `frame` under a top-level page of the origin `top`."""
        place = place or self.place()
        self._hold((address, top, frame), place)
        self.enter_own(address, place)

    def show_open_documents(self, address, top, frame):
        """The entry just made for `address` is known by the documents that are open too, as Chromium restyles their links (`visitedlink_reader.cc`)."""
        self.live |= {(address, top, frame), (address, origin_of(address), origin_of(address))} & self.entries.keys()

    def enter_own(self, address, place):
        """`address` as a link of its own site to itself, which every entry is too."""
        self._hold((address, origin_of(address), origin_of(address)), place)

    def _hold(self, key, place):
        if urlsplit(key[0]).scheme in ENTERED_SCHEMES: self.entries[key] = min(place, self.entries.get(key, place))

    def knows(self, address, top, frame, upto):
        place = self.entries.get((address, top, frame))
        return place is not None and (place <= upto or (address, top, frame) in self.live)


class Document:
    """What is in one frame: the page that holds it, its address now, its origin, and the last entry it knows."""
    def __init__(self, page, address, origin, upto): self.page, self.address, self.origin, self.upto = page, address, origin, upto


class VisitedLinks:
    """A page is named by its DevTools target, which is also the id of its main frame. Told from the thread that reads the socket, and asked from the threads that read trees."""
    def __init__(self):
        self.lock = threading.Lock()
        self.forget_all()

    def forget_all(self):
        """The connection to the browser is lost: nothing it said holds for the next one."""
        with self.lock:
            self.accounts = {}      # browser context -> Account
            self.context_of = {}; self.openers = {}      # page -> its context; a page another page opened -> (top origin, frame origin), until its first document
            self.documents = {}      # frame -> Document, the latest last
            self.asked = {}      # frame -> the navigation the page asked for, until it commits
            self.started = {}      # frame -> (how the browser says the navigation under way was started, its address)
            self.blank = set()      # pages whose script has just opened a window with no address
            self.acted_at = {}      # page -> when it last was given a gesture by a key or a press
            self.unanswered = {}      # frame -> the question of who asked for the document it holds, until it is answered

    def attached(self, page, context, opener=None, opener_frame=None):
        with self.lock:
            self.context_of[page] = context
            top = self.documents.get(opener)
            if top is None: return
            by = self.documents.get(opener_frame) or top
            if opener not in self.blank: self.openers[page] = (top.origin, by.origin)
            else:      # the window is the opener's blank document until something navigates it: the opener's script, which says so (`requested`), or the test, which does not
                self.blank.discard(opener)
                self.documents[page] = Document(page, 'about:blank', by.origin, 0)

    def already_holds(self, page, tree):
        """`tree`: the `frameTree` that `Page.getFrameTree` answered as `page`, or a frame of another site in it, was attached (A11-1269). Each of its frames holds a document that knows the entries made so far; what
        happened in it before the attach is not known, so none is made. A frame whose commit was heard is left alone: that is newer than the answer. A blank document is not taken: `attached` and the commits say what
        a window with no address is."""
        with self.lock:
            account, below = self._account(page), [tree]
            for held in below:      # grows as it is walked: parents ahead of their frames
                below += held.get('childFrames', [])
                frame = held['frame']
                if frame['url'] in ('', 'about:blank') or frame['id'] in self.documents: continue      # '': a popup or a frame that is still held
                self.documents[frame['id']] = self._document(page, frame, account.made)

    def opening(self, page, address):
        """`Page.windowOpen`, which comes before the new page does."""
        with self.lock:
            if address in ('', 'about:blank'): self.blank.add(page)

    def removed(self, frame):
        """A frame taken out of its page."""
        with self.lock:
            self._settle(frame)
            for held in (self.documents, self.asked, self.started): held.pop(frame, None)

    def closed(self, page):
        """The page's frames are forgotten; what it followed stays with its context."""
        with self.lock:
            for frame in [frame for frame, document in self.documents.items() if document.page == page]:
                self._settle(frame)
                for held in (self.documents, self.asked, self.started): held.pop(frame, None)
            self.context_of.pop(page, None); self.openers.pop(page, None); self.acted_at.pop(page, None)

    def requested(self, page, frame, address, reason, disposition, asker=None):
        """`Page.frameRequestedNavigation`: a navigation the page made, which a test's `goto` and `page.reload()` are not. `frame` is the one that navigates; `asker`, the one that asked, where the browser says it is another
        (a `target=_top` link in a frame of another site, told on that frame's own session)."""
        if reason == 'initialFrameNavigation' or disposition != 'currentTab': return      # a new tab is told by its opener
        with self.lock:
            top, by = self.documents.get(page), self.documents.get(asker or frame)
            if top is None or by is None: return
            origins = {document.origin for document in self.documents.values() if document.page == page}
            # a frame kept in the page's process may have asked. Not of a reload: the referrer of what it loads is that document's own address, which names no asker
            unsure = asker is None and reason != 'reload' and origins != {by.origin}
            self.asked[frame] = {'address': address, 'top': top.origin, 'by': by.origin, 'origins': origins if unsure else None, 'loader': None}

    def starting(self, frame, address, loader, kind):
        """`Page.frameStartedNavigating`: what the page asked for is dropped where another navigation takes its place."""
        with self.lock:
            self.started[frame] = (kind, address)
            asked = self.asked.get(frame)
            if asked is None: return
            if asked['loader'] is None and asked['address'] == address: asked['loader'] = loader
            else: del self.asked[frame]

    def committed(self, page, frame):
        """`Page.frameNavigated`: `frame` holds a new document. Its entries are made here, and not when the navigation was asked for, so that a download or a cancelled one makes none. Returns None, or what to give `referred`
        where who asked is not known: the entries then take the place of the commit, not of the answer."""
        ident, address = frame['id'], address_of(frame)
        with self.lock:
            self._settle(ident)      # the document that was asked is gone
            account, question = self._account(page), None
            asked, (kind, begun) = self.asked.pop(ident, None), self.started.pop(ident, (None, address))
            opened = self.openers.pop(page, None) if ident == page else None
            if not frame.get('unreachableUrl'):
                if asked and asked['origins']: question = self._hold_for_referrer(account, ident, asked, address)
                else: self._enter_followed(account, opened, asked, begun, address)
                if kind in LOADED_AGAIN: self._loaded_again(account, page, address)
            if ident == page: self.acted_at.pop(page, None)      # a gesture is the document's it was given to, not the next one's
            self.documents.pop(ident, None)      # the latest is last
            self.documents[ident] = self._document(page, frame, account.made)
            return question

    @staticmethod
    def _document(page, frame, upto):
        """The Document of a `Frame` as the protocol tells one."""
        address = address_of(frame)
        return Document(page, address, frame.get('securityOrigin') or origin_of(address), upto)

    def _hold_for_referrer(self, account, frame, asked, address):
        """The question of who asked, with what is known without its answer entered."""
        question = self.unanswered[frame] = {**asked, 'frame': frame, 'account': account, 'addresses': (asked['address'], address), 'place': account.place()}
        for followed in question['addresses']: account.enter_own(followed, question['place'])      # whoever asked
        return question

    def referred(self, question, referrer):
        """The answer to what `committed` returned: `document.referrer` of the document that was asked, or None where there is none. It counts only while the frame still holds that document. True where the entries are for
        another origin than the one taken: a tree read before this answer may lack a mark."""
        with self.lock:
            return self.unanswered.get(question['frame']) is question and self._settle(question['frame'], referrer)

    def _settle(self, frame, referrer=None):
        """Makes the entries that wait for `frame`'s answer, with the lock held: for the origin of `referrer` where the page held it, else for the one that was taken."""
        question = self.unanswered.pop(frame, None)
        if question is None: return False
        origin = origin_of(referrer) if referrer else None
        by = origin if origin in question['origins'] else question['by']
        for followed in question['addresses']: question['account'].enter(followed, question['top'], by, question['place'])
        return by != question['by']

    @staticmethod
    def _enter_followed(account, opened, asked, begun, address):
        """The entries of a navigation that ended at `address`: none where neither an opener nor the page asked for it. Both ends of a redirect are entered: `begun`, what was clicked, and where it led."""
        if opened:      # the opener stays open (A11-1232; the boxes say `visited` on the link that opened the tab)
            for followed in (begun, address):
                account.enter(followed, *opened)
                account.show_open_documents(followed, *opened)
        elif asked:
            for followed in (asked['address'], address): account.enter(followed, asked['top'], asked['by'])

    def known_while_open(self):
        """How many entries the open documents of each browser context have come to know, for `pages_that_learned`."""
        with self.lock: return {context: len(account.live) for context, account in self.accounts.items()}

    def pages_that_learned(self, known, but_for):
        """The pages of each context whose open documents know more than when `known_while_open` gave `known`: a tree read of one may lack a mark. Not `but_for`, whose navigation told it: it is read for its own."""
        with self.lock:
            grown = {context for context, account in self.accounts.items() if len(account.live) > known.get(context, 0)}
            return {document.page for document in self.documents.values() if self.context_of.get(document.page) in grown} - {but_for}

    def acted(self, page):
        """A key or a press that gives a user gesture was heard from `page`."""
        with self.lock: self.acted_at[page] = time.monotonic()

    def had_gesture(self, page):
        """Whether the last of them still is one."""
        with self.lock: return page in self.acted_at and time.monotonic() - self.acted_at[page] <= GESTURE_LASTS

    def moved_within(self, page, frame, address):
        """`Page.navigatedWithinDocument`: a history call or a move to a fragment. Returns None, or what to give `gesture` where the call was to the address the document was at, and counts only if the page had a user
        gesture."""
        with self.lock:
            document, top = self.documents.get(frame), self.documents.get(page)
            if document is None or top is None: return None
            before, document.address = document.address, address
            account = self._account(page)
            kind = self.started.get(frame, (None,))[0]
            if kind in BROWSERS_MOVE:      # a test's `goto`, or back and forward: no entry is made. A kind of another document's navigation is left for its commit
                del self.started[frame]
                if kind in LOADED_AGAIN: self._loaded_again(account, page, address)
                return None
            if address != before:
                account.enter(address, top.origin, document.origin)
                return None
            account.held_back[page, address] = (top.origin, document.origin)
            return account, address, top.origin, document.origin, account.place()

    def gesture(self, held, had_one):
        """The answer to what `moved_within` returned: the entry takes the place of the call, not of the answer, and the open documents know it. True where they did not before: a tree read ahead of this may lack a mark."""
        account, address, top, frame, place = held
        if not had_one: return False
        with self.lock:
            account.enter(address, top, frame, place)
            made = {(address, top, frame), (address, origin_of(address), origin_of(address))} & account.entries.keys()
            new = made - account.live
            account.live |= new
            return bool(new)

    def _account(self, page): return self.accounts.setdefault(self.context_of.get(page), Account())

    def _loaded_again(self, account, page, address):
        held = account.held_back.pop((page, address), None)
        if held: account.enter(address, *held)

    # ---------------------------------------------------------------------------------------- the marks

    def as_of_now(self, page):
        """The documents `page` holds and its context's account, to be taken as a read begins: a navigation that commits during the read does not mark the tree of the document before it."""
        with self.lock: return {frame: document for frame, document in self.documents.items() if document.page == page}, self._account(page)

    def marked(self, page, tree, as_of):
        """`tree` with `visited` on each link that its document knows as followed, in `nodes` and `topLinks`; `as_of` is what `as_of_now` gave as it was read. The marked nodes are copies: the tree's reader keeps its own between reads."""
        held, account = as_of
        with self.lock:
            top = held.get(page)
            if top is None: return tree
            documents = self._documents_of(tree['nodes'], held, top)
            out = {**tree, 'nodes': [self._mark(account, top, document, node) for node, document in zip(tree['nodes'], documents)]}
            if tree.get('topLinks'):
                out['topLinks'] = [{**link, 'nodes': [self._mark(account, top, documents[link['parentIx']], node) for node in link['nodes']]} for link in tree['topLinks']]
            return out

    @staticmethod
    def _documents_of(nodes, held, top):
        """The Document of each node of a tree, in the tree's order: that of the nearest `rootWebArea` above it, which for a frame is known by its address. None under a frame whose document is not known."""
        by_address = {document.address: document for document in held.values()}
        holders, documents = [], []      # `holders`: (depth, Document) of each document above the node
        for node in nodes:
            while holders and holders[-1][0] >= node['depth']: holders.pop()
            if node['role'] == 'rootWebArea': holders.append((node['depth'], by_address.get(node.get('url')) if holders else top))
            documents.append(holders[-1][1] if holders else top)
        return documents

    def marked_nodes(self, page, frame, nodes, as_of):
        """`nodes` of a part of the tree of `frame`'s document (a `focusin`'s `focusTree`), marked."""
        held, account = as_of
        with self.lock:
            top, document = held.get(page), held.get(frame or page)
            if top is None: return nodes
            return [self._mark(account, top, document, node) for node in nodes]

    @staticmethod
    def _mark(account, top, document, node):
        if document is None or node['role'] != 'link' or not node.get('url') or not account.knows(node['url'], top.origin, document.origin, document.upto): return node
        return {**node, 'state': {**node['state'], 'visited': True}}
