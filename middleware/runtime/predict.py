"""Layer 5 of the emulator, on a browser it did not launch (A11-208).

`emu/live.py` drives a Chrome it started and asks it for the tree after each key it sends. A running Playwright test sends its own keys, so this is given the tree after each
change instead (cdp.py reads it through the browser's DevTools port, axtree.py converts it) and works out from two trees in a row what NVDA would have been told:

    a document loaded      NVDA's own treeInterceptor_gainFocus on a fresh buffer: the title, then the line the caret starts on
    the focus moved        NVDA's own event_gainFocus through the browse-mode buffer, as `LiveDoc.gain_focus` does
    something on the focus changed   NVDA's own event_stateChange on the focus and its ancestors, as `LiveDoc.settle` does
    a key was typed        NVDA's own speakTypedCharacters, when focus mode is on (the key comes from the page, through cdp.py)
    an alert appeared      NVDA's own event_alert on the alert's object (`alert_the_new`): Chromium raises the event for an alert that is new to its tree, and not for text put into one it holds
    a live region changed  the rules of nvdaHelper/remote/ia2LiveRegions.cpp, applied to the page's own changes (the script cdp.py installs), spoken the way nvdaControllerInternal_reportLiveRegion
                           speaks (speech.speakText). The page reports them, and not the tree, because a test that ends on a change closes the page before the tree can say so

What the test's keys do is not modelled: they reach Chrome over the DevTools protocol and not through NVDA, so this is NVDA's answer to the browser's events, and not NVDA's answer
to the key. What that leaves out is listed in docs/playwright-middleware-spike.md. One key is modelled, since A11-797: a Tab in browse mode, which NVDA moves from its caret and not from the browser's focus
(`tab_from_the_caret`, browseMode.py `_tabOverride`).

Every record it emits is a prediction (ADR 0047): `kind` is `speech`, `observe`, `dialogs`, `sweep`, `sweep-skipped` or `flag`, and none of them is named for an a11ign evidence field.
"""
import collections, gc, hashlib, json, math, os, re, sys, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
for sub in ('emu', 'q3'): sys.path.insert(0, os.path.join(ROOT, sub))      # the bundle keeps the repository's own layout
os.environ.setdefault('EMU_NVDA_INI', os.path.join(ROOT, 'q3', 'nvda-fleet.ini'))      # the fleet's NVDA settings, as q3/emulate.py runs them
os.environ.setdefault('EMU_FLEET_VOICES', '1')
import flags, focus_tree, frame_tree
from dialog_events import DialogLog
from sweeper import sweep_snapshot
import sweeper as sweeper_module

DRAWN_FROM = 0x2100      # the first code point an icon CSS draws is taken to have (cdp.py `LISTENER` takes the same): symbols, arrows and private-use glyphs lie above it, Latin letters and punctuation below
PAGE_SWEEP_LIMIT = 6      # the most sweeps of one page's later states (a route, a dialog): each costs seconds on a real page, and a page can change state without end. A `load` is always swept, and is not counted
STATE_QUIET = 1.5      # seconds without a new tree after which the state of a page is taken as complete and swept
BUSY_HOLD = 10      # seconds a tree being read may hold a state open past its quiet (A11-875): a page that keeps a read wanted would otherwise be swept by the drain alone, and get no late sweep
UNANSWERED = ('timeout', 'no-element')      # how cdp.py's question of which element took the focus ended (`resolution`) where the browser was too busy to answer it (A11-959)
LATE_SWEEPS = 1      # how many times a page whose `load` went quiet is swept again because it changed afterwards (A11-609): a page can change without end, and each sweep costs seconds on a real page
LATE_GROWTH_SWEEPS = 2      # how many more times, after those, it is swept again because it grew: a tree that lists something that no sweep of the load listed (A11-713). A page that is drawn in more than two bursts after its first quiet (walmart.com's assistant button, 4 s after its carousels) was left at the second; a page that only turns over what it shows (a carousel) lists nothing new and is not swept again
NOTICE_BEFORE_THE_READ_MS = 10000      # a modal dialog that opens within this long of a state's start is what the fleet's NVDA reads, and replaces the page as the state's tree: its earliest structure sweep began 12.3 s after the page landed (100 records of rounds 2 and 4, results/round-2-causes/a11-686-notice-before-the-read.md; A11-686), and this keeps a margin under it
SETTLE_MS = 400      # an event of the page that no later tree has come to answer, after this long, is answered with the tree there is
AWAIT_TREE_MS = 6000      # how long after an event its page's first tree is still expected (what `Cdp.wait_for_first_reads` gives a read): a page closed before it was read gets none, and sweeps do not wait for it for ever
LATE_FOCUS_MS = 1500      # how long after a focus move it may be told: cdp.py holds it that long at most for the browser's answer (`Resolution.WAIT`), and trees read meanwhile can come first
KEPT_TREES = 16      # the most trees of a document a page keeps for a focus move, however fast the page changes
NEAR_EMPTY_ITEMS = 1      # a sweep that lists no more than this many items of any kind altogether has found next to nothing (agreement/round2_records.py calls a `load` sweep empty at none)
PAGE_CONTENT_NODES = 50      # a tree with more nodes than this (text boxes and line breaks not counted) is of a page with content: a sweep that finds next to nothing in one is not a prediction of it
TEXT_NODES = ('inlineTextBox', 'lineBreak')
DIALOG_ROLES = ('dialog', 'alertDialog')
PASSED_OVER_IN_BROWSE_MODE = ('article', 'document')      # NVDA takes both for a DOCUMENT and says nothing of the focus of one that is not editable, in browse mode (`virtualBuffers/gecko_ia2.py` `_shouldIgnoreFocus`); an authored `role="article"` is an `article` here too, and is spoken (A11-960)
# What makes NVDA's buffer render a node again, and so read its action again (NVDA 2026.3.2, `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp`; `keep_read_actions`):
ALWAYS_RENDERED_AGAIN = ('link', 'button', 'toggleButton', 'popUpButton', 'menuItem', 'menuItemCheckBox', 'menuItemRadio', 'image', 'heading', 'tab', 'checkBox', 'radioButton')      # `nameIsContent` (786-796, 1031-1033): never reused, nor is what they hold
UPDATES_ITS_PARENT = ('rowGroup', 'caption')      # `requiresParentUpdate` (891-907): what is in a table, above its rows. The table itself is not marked (`paccTable2` is null when it is rendered, 938-960)
RENDERS_ITS_CHILDREN_AGAIN = (*UPDATES_ITS_PARENT, 'row', 'layoutTableRow')      # `alwaysRerenderChildren` (908-912)
NOT_REUSED_AFTER_A_CHANGE_BEFORE_IT = (*RENDERS_ITS_CHILDREN_AGAIN, 'cell', 'layoutTableCell', 'gridCell', 'columnHeader', 'rowHeader')      # `denyReuseIfPreviousSiblingsChanged` (893-896)
SELECTS_ITS_ITEMS = ('listBox', 'tree')      # NVDA renders the selected item alone, and its parent with it (`renderSelectedItemOnly`, 1215-1226)
RAISES_AN_EVENT = ('role', 'name', 'value', 'description', 'checked', 'selected', 'restriction', 'invalidState', 'hierarchicalLevel', 'hasPopup', 'ariaCurrentState', 'sortDirection', 'roleDescription',
                   'placeholder', 'autoComplete', 'liveStatus', 'liveAtomic', 'liveRelevant', 'liveBusy')      # what a node changes in for Chromium to send one of the events NVDA renders it again on (1406-1422)
BROUGHT_BY_THE_SCROLL = 'broughtByTheScroll'      # on a node whose listener a scroll of the loading page brought (`brought_by_the_scroll`)
SILENT_STATES = ('offscreen', 'focused')      # the states that change with no such event, or one that renders nothing again (focus: 1446-1453)
EXPANSION_STATES = ('expanded', 'collapsed')      # the two states a load takes from before the test's first key (`with_expansion_as_before`; A11-954)


JS_SPACE = r'[\s\ufeff]'      # JavaScript's `\s`, which takes the zero-width mark U+FEFF; Python's does not


def as_logged(text):
    r"""A string of speech as the fleet's records have it: Guidepup, which logs NVDA there, trims it and makes one space of a run, by JavaScript's `\s` (q3/sweep.py `phrase_of`). A single mark inside a word stays."""
    text = re.sub(r'\s+', ' ', re.sub(JS_SPACE + '{2,}', ' ', text))
    return re.sub(f'^{JS_SPACE}+|{JS_SPACE}+$', '', text)


def phrase(strings, placeholder=None):
    """A sequence's strings as `as_logged` has them, joined; one that leaves nothing is dropped. Not where `placeholder`, that of the control spoken of, is white space alone: NVDA says it as an empty string, which the fleet's record keeps (18122)."""
    keeps_empty = bool(placeholder) and not as_logged(placeholder)
    return ', '.join(said for said in (as_logged(x) for x in strings if isinstance(x, str)) if said or keeps_empty)


def placeholder_to_keep(node):
    """`speak`'s `placeholder` argument for a focus move to `node`: given where its placeholder is white space alone, the one kind `phrase` acts on, and left out for every other control."""
    placeholder = node.get('placeholder')
    return {'placeholder': placeholder} if placeholder and not as_logged(placeholder) else {}


class SnapshotSession:
    """What `session.Session` answers for a browser nobody here launched: the tree of one snapshot, and a refusal for each thing that would reach the page.
    Everything refused is counted, so that a sweep can say how many keys it did not deliver."""
    def __init__(self, snap):
        self.snap = snap; self.sel = snap['sel']; self.refused = []

    def dump(self):
        """The nodes as the emulator reads them, with the document's value (its address) the one it has as of this tree: the web area's own `url` is the one it had when it was made, and a link is "same page" or not by the document's."""
        self.sel = self.snap['sel']; nodes = self.snap['nodes']
        return [dict(nodes[0], url=address_of(self.snap)), *nodes[1:]], self.snap['focusIx']
    def _refuse(self, what, *args, **kwargs): self.refused.append(what)
    def key(self, *a, **k): self._refuse('key')
    def focus(self, *a, **k): self._refuse('focus')
    def action(self, *a, **k): self._refuse('action')
    def scroll(self, *a, **k): self._refuse('scroll')
    def click(self, *a, **k): self._refuse('click')
    def eval(self, *a, **k): self._refuse('eval')
    def close(self): pass


class SweepSession(SnapshotSession):
    """The session a sweep reads a tree through: a tree that is a modal dialog alone is read from the dialog (`rooted_at_the_dialog`), as NVDA's buffer of it is, and what the page marks `aria-hidden` is left out
    (`without_aria_hidden`). The speech of a page is made from `SnapshotSession`, from the document."""
    def dump(self):
        nodes, focus_ix = super().dump()
        nodes = without_aria_hidden(nodes, focus_ix)      # first: what is hidden beside a dialog leaves the dialog alone in the tree, as the page's was
        if self.snap.get('rootedAt') is not None: nodes = rooted_at_the_dialog(nodes, address_of(self.snap), self.snap['rootedAt'])      # the dialog that holds the focus, by its uid (`walked_for`)
        elif behind_a_modal_dialog({'nodes': nodes, 'focusIx': focus_ix}): nodes = rooted_at_the_dialog(nodes, address_of(self.snap))
        return nodes, focus_ix


def without_aria_hidden(nodes, focus_ix=None):
    """The nodes of a tree without those the page marks `aria-hidden` (axtree.py `ariaHidden`) and what is below them, as the page's tree was before the focus went among them: a screen reader lists a page it has
    just loaded, and the tree a sweep is made from is often the one the test's Tabs left. A part that holds the focus stays whole, as Chromium keeps it, and so does the root of the buffer."""
    if not any(n.get('ariaHidden') for n in nodes): return nodes
    holding = with_ancestors(nodes, focus_ix)
    kept = {None} | {n.get('ariaHidden') for n in nodes if n['ix'] in holding}      # the marks that stay: none, and those the focus is under
    gone = set()
    for n in nodes[1:]:      # depth first: a node is listed before what is below it
        if n['ix'] in gone or n.get('ariaHidden') not in kept: gone.update((n['ix'], *n.get('childrenIx', [])))
    return [without_children(n, gone) for n in nodes if n['ix'] not in gone]


def with_ancestors(nodes, ix):
    """The node `ix` and every node above it, by ix."""
    parent = {kid: n['ix'] for n in nodes for kid in n.get('childrenIx', [])}
    found = {ix}
    while ix in parent: ix = parent[ix]; found.add(ix)
    return found


def without_children(node, gone):
    if 'childrenIx' not in node: return node
    return {**node, 'childrenIx': [kid for kid in node['childrenIx'] if kid not in gone]}


def with_parts(snap, parts):
    """`snap` with more nodes in it. `parts` is, by the ix of a node of `snap`, the parts to put under it in turn: `(before, nodes, root)`, where `before` is the ix of the child of `snap`'s they go before (None: after
    the last), `root` the ix of the part's top node, and `nodes` the part's nodes by their ix, which are of a numbering of their own. The nodes are listed and numbered anew in the depth-first order the buffer is built
    from (emu/standin.py `build_platform_tree`), every reference to a node with them; `snap` and the parts are not changed."""
    return renumbered_tree(snap, parts) if parts else snap


def without_elements(snap, uids):
    """`snap` without the nodes of `uids` and what is under each, numbered anew as `with_parts` numbers a tree; `snap` is not changed."""
    gone = {n['ix'] for n in snap['nodes'] if n['uid'] in uids}
    return renumbered_tree(dict(snap, nodes=[without_children(n, gone) for n in snap['nodes']]), {})


def renumbered_tree(snap, parts):
    """The tree of what `snap` and `parts` (`with_parts`) reach from its first node, listed and numbered anew."""
    own = {n['ix']: n for n in snap['nodes']}
    ix_of_uid = {n['uid']: n['ix'] for n in snap['nodes']}
    order = []      # (where a node is from, the node, its depth, where its children are from and their ix)
    def walk(source, ix, depth):
        node = source[ix]
        kids = [(source, k) for k in node.get('childrenIx', []) if k in source]
        for before, part, root in parts.get(ix, ()) if source is own else ():
            place = next((i for i, (from_, k) in enumerate(kids) if from_ is own and k == before), len(kids))
            kids.insert(place, (part, root))
        order.append((source, node, depth, kids))
        for from_, kid in kids: walk(from_, kid, depth + 1)
    walk(own, snap['nodes'][0]['ix'], snap['nodes'][0]['depth'])
    number = {(id(source), node['ix']): i for i, (source, node, _, _) in enumerate(order)}
    def renumbered(source, ix):
        """The new number of the node a reference names, or None where that node is not in the tree."""
        if (id(source), ix) in number: return number[id(source), ix]
        uid = source.get(ix, {}).get('uid')      # a reference of a part's to a node that `snap` has its own of
        return number.get((id(own), ix_of_uid.get(uid)))
    out = []
    for i, (source, node, depth, kids) in enumerate(order):
        new = dict(node, ix=i, depth=depth)
        for key, value in node.items():
            if not key.endswith('Ix') or key == 'childrenIx': continue
            if isinstance(value, list): new[key] = [-1 if found is None else found for found in (renumbered(source, ix) for ix in value)]      # -1: a target that is in no tree, as frame_tree.py keeps it
        if kids: new['childrenIx'] = [number[id(from_), k] for from_, k in kids]; new.pop('children', None)
        elif new.pop('childrenIx', None): new['children'] = []      # all it held is elsewhere in the tree
        out.append(new)
    for new in out:
        for place, kid in enumerate(new.get('childrenIx', [])): out[kid]['indexInParent'] = place
    focus = number.get((id(own), snap.get('focusIx')), -1)
    return dict({k: v for k, v in snap.items() if not k.startswith('_')}, nodes=out, focusIx=focus)      # not `index_children`'s lookups, which are of the nodes as they were


def stays_in_the_window(node, low, other):
    """Whether `node` of the tree `low` is fixed in the window and on screen there: the tree `other`, read at another depth, has it at the same place in the window. A recorded tree says nothing of an element's
    `position`, and this is what it shows of it."""
    def in_window(tree, found):
        box = (found or {}).get('location')
        return None if box is None else box['top'] - scrolled_to(tree)
    if other is None or scrolled_to(other) == scrolled_to(low): return False
    here, there = in_window(low, node), in_window(other, node_of(other, node['uid']))
    if here is None or there is None or abs(here - there) > SAME_PLACE: return False
    return here + node['location'].get('height', 0) > 0 and here < low['viewport'].get('clientHeight', float('inf'))      # a header slid above the window is not shown


def repeats_navigation(root, low_at, listed):
    """Whether the part of `low` under `root` is a navigation landmark all of whose links are among `listed`, names of links: a copy of the page's menu that follows the window. The fleet lists no second copy (18634 of the
    development set, A11-909)."""
    if root['role'] != 'navigation': return False
    links = []; waiting = [root]
    while waiting:
        node = waiting.pop()
        if node['role'] == 'link': links.append(node.get('name'))
        waiting.extend(low_at[k] for k in node.get('childrenIx', []))
    return bool(links) and listed.issuperset(links)


def parts_shown_by_scrolling(snap, low, other):
    """The parts of `low` that are added to `snap` (`with_what_scrolling_shows`), as `with_parts` takes them."""
    ix_of_uid = {n['uid']: n['ix'] for n in snap['nodes']}
    backends = {n['backendId'] for n in snap['nodes'] if 'backendId' in n}
    links = {n.get('name') for n in snap['nodes'] if n['role'] == 'link'}
    holds = {n['uid']: set(n.get('childrenIx', [])) for n in snap['nodes']}
    at_the_end = with_ancestors(snap['nodes'], snap['nodes'][-1]['ix'])      # the last node and what holds it: a part after all their children is after everything
    low_at = {n['ix']: n for n in low['nodes']}
    def is_new(node): return node['uid'] not in ix_of_uid and node.get('backendId') not in backends

    def as_added(node):
        """A node of `low` as it is added: not off the screen, and holding only what `snap` has not."""
        return dict(node, state={k: v for k, v in node['state'].items() if k != 'offscreen'}, childrenIx=[k for k in node.get('childrenIx', []) if is_new(low_at[k])])

    source = {ix: as_added(node) if is_new(node) else node for ix, node in low_at.items()}      # one for all the parts, so that a reference from one finds its node in another, or `snap`'s own of it
    parts = {}
    for node in low['nodes']:
        if node['uid'] not in ix_of_uid: continue
        under = ix_of_uid[node['uid']]
        kids = [low_at[k] for k in node.get('childrenIx', [])]
        for place, kid in enumerate(kids):
            if not (is_new(kid) and 'backendId' in kid): continue
            before = next((ix_of_uid[later['uid']] for later in kids[place + 1:] if ix_of_uid.get(later['uid']) in holds[node['uid']]), None)      # one that has moved elsewhere says nothing of the place
            after_everything = before is None and under in at_the_end
            if (after_everything or stays_in_the_window(kid, low, other)) and not repeats_navigation(source[kid['ix']], source, links):
                parts.setdefault(under, []).append((before, source, kid['ix']))
    return parts


def top_links_of(snap, merged, became={}):
    """`snap`'s `topLinks` as `merged`, made from it by `with_parts`, has them: their places are numbers of nodes. A link that `merged` has is left out. `became` is, by the uid of a node of `snap` that `merged` has
    no more, the uid of the one in its place."""
    number = {n['uid']: n['ix'] for n in merged['nodes']}
    shown = {n.get('backendId') for n in merged['nodes']}
    def renumbered(ix): return None if ix is None else number[became.get(snap['nodes'][ix]['uid'], snap['nodes'][ix]['uid'])]
    return [dict(found, parentIx=renumbered(found['parentIx']), before=renumbered(found['before'])) for found in snap['topLinks'] if found['nodes'][0].get('backendId') not in shown]


def with_what_scrolling_shows(snap, low, other=None):
    """`snap` with what `low`, a tree of the same document read further down, shows and it lacks, each part at its place (A11-909). The fleet's NVDA scrolls the page as it reads and lists the page as the reading left
    it, so a button a page shows only once it is scrolled, or a box it draws after its footer, is in the lists. Nothing is taken away here: what a page hides on the way down, NVDA reads again only where its walk goes on from the
    top. A walk that goes up from the end and reaches the top does not meet it (`unmet_walking_up`, A11-987).
    A part is an element the browser holds (`backendId`) that `snap` has no node for, under an element that it has; what has only moved is not added twice. Only what is fixed in the window (`stays_in_the_window`,
    told with `other`, a tree read at another depth) or stands after everything in `snap` is added: what else a tree read on the way down has and `snap` has not is mostly what the page has since taken away or drawn
    anew, such as the items of a carousel. Nor is a second copy of a menu (`repeats_navigation`). An added node is not `off screen`, and only the sweeps read one."""
    parts = parts_shown_by_scrolling(snap, low, other)
    if not parts: return snap
    merged = with_parts(snap, parts)
    if snap.get('topLinks'): merged['topLinks'] = top_links_of(snap, merged)
    return merged


WALKED_UP_ONCE = {'heading': 'heading', 'link': 'link', 'image': 'graphic'}      # by role, the sweeps that may walk up to their elements from the page's end and no further (q3/sweep.py `forward_walk_after`)


def needs_a_scroll(snap, node, low):
    """Whether the page must be scrolled down to bring `node` of `snap`, by its place in the document, to the middle of the window. One that is fixed in the window (`stays_in_the_window`, told with `low`) is
    shown without a scroll, and False too where the tree does not say the place."""
    box, height = node.get('location'), (snap.get('viewport') or {}).get('clientHeight')
    if box is None or height is None or stays_in_the_window(node, snap, low): return False
    return box['top'] + box.get('height', 0) / 2 > height / 2


def nodes_under(nodes_at, ix):
    """The node `ix` of `nodes_at` and everything under it."""
    waiting = [ix]
    while waiting:
        node = nodes_at[waiting.pop()]
        waiting.extend(node.get('childrenIx', []))
        yield node


def buttons_in_the_same_place(snap, low):
    """(the button of `snap`, the ix of its parent, the one of `low`) wherever the scroll to `low` drops a button and shows another as the same child of the same element, which holds as many buttons in both. They are
    paired by their place alone: two such buttons need not share a name (18689's header). One that holds the focus stays, and so does one whose other a sweep does not read (`swept_nodes`)."""
    held, own = ({n.get('backendId') for n in tree['nodes']} for tree in (low, snap))
    low_at = {n['ix']: n for n in low['nodes']}
    low_of = by_uid(low)
    read = {n['uid'] for n in swept_nodes(low)}
    holding_focus = with_ancestors(snap['nodes'], snap.get('focusIx'))
    for parent in snap['nodes']:
        if parent['uid'] not in low_of: continue
        kids = [snap['nodes'][k] for k in parent.get('childrenIx', [])]
        low_kids = [low_at[k] for k in low_of[parent['uid']].get('childrenIx', [])]
        if sum(n['role'] == 'button' for n in kids) != sum(n['role'] == 'button' for n in low_kids): continue
        for old, new in zip(kids, low_kids):
            if not (old['role'] == new['role'] == 'button' and 'backendId' in old and 'backendId' in new): continue
            if old['backendId'] in held or new['backendId'] in own or old['uid'] == new['uid']: continue
            if old['ix'] not in holding_focus and new['uid'] in read: yield old, parent['ix'], new


def swapped_walking_up(snap, low):
    """The pairs of `buttons_in_the_same_place` of which a walk up from the end of the page meets the one of `low`: the next button below that the scroll does not take needs a scroll (`needs_a_scroll`), so the page
    still shows what it swapped in as the walk goes on up (`unmet_walking_up` tells a dropped element the same way)."""
    pairs = {old['uid']: (old, under, new) for old, under, new in buttons_in_the_same_place(snap, low)}
    held = {n.get('backendId') for n in low['nodes']}
    below, met = None, []
    for node in reversed(swept_nodes(snap)):
        if node['role'] != 'button': continue
        if node.get('backendId') in held: below = node
        elif node['uid'] in pairs and below is not None and needs_a_scroll(snap, below, low): met.append(pairs[node['uid']])
    return met


def with_swapped_buttons(snap, low):
    """`snap` with the button of `low`, and what it holds, in the place of each one that a walk up meets swapped (`swapped_walking_up`, A11-996): the fleet lists the one the scrolled page shows. One that holds an
    element `snap` has elsewhere is not put in, so that nothing is listed twice. What is put in is not `off screen`, as no added node is."""
    source = {n['ix']: dict(n, state={k: v for k, v in n['state'].items() if k != 'offscreen'}) for n in low['nodes']}
    old_at = {n['ix']: n for n in snap['nodes']}
    own = {n.get('backendId') for n in snap['nodes']} - {None}
    parts, gone, became = {}, set(), {}
    for old, under, new in swapped_walking_up(snap, low):
        replaced = list(nodes_under(old_at, old['ix']))
        elsewhere = own - {n.get('backendId') for n in replaced}
        if any(n.get('backendId') in elsewhere for n in nodes_under(source, new['ix'])): continue
        parts.setdefault(under, []).append((old['ix'], source, new['ix']))
        gone.add(old['uid'])
        became.update({n['uid']: new['uid'] for n in replaced})
    if not parts: return snap
    swapped = without_elements(with_parts(snap, parts), gone)
    if snap.get('topLinks'): swapped['topLinks'] = top_links_of(snap, swapped, became)
    return swapped


def unmet_walking_up(snap, low, at_top):
    """By sweep, the uids of the elements of `snap` that a walk up from the end of the page does not meet (A11-987, 18521): `at_top`, read before the page was scrolled, has them, `low`, the tree read furthest
    down, has none, and `snap`, read after the scroll, has drawn them again. The walk meets such an element all the same where the next one of its kind below it needs no scroll: the page is then
    drawn as it was when the walk goes on up (18128). The limit: a tree does not say at what depth a page drops an element, so one dropped only far down, above an element that needs a short scroll, is left out wrongly."""
    held = {node.get('backendId') for node in low['nodes']}
    dropped = {node['backendId'] for node in at_top['nodes'] if 'backendId' in node} - held
    below, unmet = {}, {}      # `below`: the nearest element of each role, after the one at hand, that the scroll does not take
    for node in reversed(swept_nodes(snap)):
        role = node['role']
        if role not in WALKED_UP_ONCE: continue
        if node.get('backendId') not in dropped: below[role] = node
        elif role in below and needs_a_scroll(snap, below[role], low): unmet.setdefault(WALKED_UP_ONCE[role], []).append(node['uid'])
    return unmet


SAME_PLACE = 3      # how many pixels a fixed element's place in the window may differ between two trees: whole pixels, as the browser rounds them


def scrolled_to(snap): return (snap.get('viewport') or {}).get('pageY', 0)


def by_uid(snap): return {n['uid']: n for n in snap['nodes']}
def focus_node(snap): return next((n for n in snap['nodes'] if n['ix'] == snap['focusIx']), None)
def share_nodes(before, snap):
    """Have `snap`, the tree read after `before` of the same page, hold `before`'s objects for what did not change. The predictor keeps several trees of a page, and most of their nodes are the same (A11-861): a node equal
    to the one of its `uid` becomes that object, and a node that differs takes `before`'s lists, dicts and strings where they are equal and of the same type. This rests on a rule: a node of a tree, and what it holds, is
    never changed in place once the predictor has it, but for this swap of a value for an equal one; whatever changes one copies it first (`focused_on`, `named_while_focused`, `focus_tree.graft`)."""
    old = by_uid(before); nodes = snap['nodes']
    for place, node in enumerate(nodes):
        was = old.get(node['uid'])
        if was is None or was is node: continue
        if was == node: nodes[place] = was
        else: share_values(was, node)


def share_values(was, node):
    for key, value in node.items():
        if isinstance(value, (list, dict, str)) and type(was.get(key)) is type(value) and was[key] == value: node[key] = was[key]


def keep_read_actions(before, snap):
    """Have each node of `snap`, the tree read after `before` of the same document, say `click` or not as NVDA's buffer has it. The buffer reads a node's actions only when it renders the node, and Chromium on Windows sends
    nothing when a click listener is added to an element or taken from it (`browser_accessibility_manager_win.cc`, `DEFAULT_ACTION_VERB_CHANGED` is unused), so NVDA goes on saying `clickable`, or not, as it last read the node,
    until something else has it render the node again (`rendered_again`; A11-883). `before` holds what was kept the time before. The list of nodes of `snap` is left as it was, and another put in its place: it is the
    reader's too (page_reader.py `_tree_of`), whose next tree is the browser's.
    A `before` read while the document was still loading says nothing: NVDA renders its buffer when the document has loaded, after the page's scripts have added their listeners (A11-909). Not so of a node that holds most
    of the page, which keeps what that tree said of it: a script framework's own listener on the box it draws the page in (`#app`, 18710), of which the fleet's NVDA says no `clickable`. And so does a node that was below
    the window there and gains its listener once the page is scrolled down to it: the page adds it as the node comes into view (a carousel, 18663), and NVDA's buffer was built before any scroll (A11-998)."""
    loading = not before['nodes'][0].get('docLoaded', True)
    old = by_identity(before)
    stale = [place for place, node in enumerate(snap['nodes'])
             if identity(node) in old and is_click(node) != is_click(old[identity(node)])
             and (not loading or (is_click(node) and (holds_most_of_the_page(snap['nodes'], place) or brought_by_the_scroll(before, old[identity(node)], snap))))]
    if not stale: return
    fresh = rendered_again(before, snap)
    nodes = list(snap['nodes'])
    for place in stale:
        which = identity(nodes[place])
        if which in fresh: continue
        mark = {BROUGHT_BY_THE_SCROLL: True} if brought_by_the_scroll(before, old[which], snap) else {}
        nodes[place] = {**nodes[place], 'defaultActionVerb': old[which]['defaultActionVerb'], **mark}
    snap['nodes'] = nodes


def window_bottom(snap): return scrolled_to(snap) + (snap.get('viewport') or {}).get('clientHeight', 0)


def brought_by_the_scroll(before, was, snap):
    """Whether the node that `was` in `before` was below the window there and `snap` is of the page scrolled down to it, or it was found so before (a later tree of a loading page would otherwise forget it)."""
    if was.get(BROUGHT_BY_THE_SCROLL): return True
    top = was.get('location', {}).get('top')
    return top is not None and window_bottom(before) <= top < window_bottom(snap)


def with_expansion_as_before(before, snap):
    """`snap`, the tree read for the test's first key, with each node that `before`, the tree read before it, also has saying `expanded` or `collapsed` as it did there. The fleet's NVDA reads its lists before it presses Tab, and a
    page's script may set the state at the key (18540: `aria-expanded="false"` on a button at the first Tab). What else the read shows stays, a late draw too (A11-740). A node new in `snap` keeps its own state. `snap` itself where
    nothing differs; else another tree, and `snap` and its nodes are left as they were, since a Tab stop is told from them."""
    old = by_identity(before)
    nodes = [with_expansion_of(old.get(identity(node)), node) for node in snap['nodes']]
    if all(node is read for node, read in zip(nodes, snap['nodes'])): return snap
    return index_children(dict(snap, nodes=nodes))


def with_expansion_of(was, node):
    """`node` saying `expanded` and `collapsed` as `was`, the same node read before, did; `node` itself where it does already, or where there is no `was`."""
    if was is None: return node
    state, earlier = node.get('state', {}), was.get('state', {})
    restored = {key: value for key, value in state.items() if key not in EXPANSION_STATES}
    restored.update({key: earlier[key] for key in EXPANSION_STATES if key in earlier})
    return node if restored == state else {**node, 'state': restored}


def no_key_read_yet(state):
    """Whether no tree of the state was read for a key, so that the next such read is the test's first: a quick test's first Tab can be merged into the read of the load, and a `late` state may be opened after it. From
    either, a state that a later key set is the page's to say (A11-954)."""
    return 'late' not in state and not state.get('key_read')


def holds_most_of_the_page(nodes, place):
    """Whether more than half of the tree's nodes, listed depth first, are under the one at `place`."""
    end = place + 1
    while end < len(nodes) and nodes[end]['depth'] > nodes[place]['depth']: end += 1
    return 2 * (end - place - 1) > len(nodes)


def is_click(node): return node.get('defaultActionVerb') == 'click'      # the one action NVDA speaks of (`virtualBuffers/gecko_ia2.py:148-149`)


def identity(node):
    """What makes a node of two trees one object to NVDA. A frame's nodes are numbered anew at each read (cdp.py `_read_frame`), so a `uid` alone can pass to another element."""
    return node['uid'], node.get('backendId')


def by_identity(snap): return {identity(node): node for node in snap['nodes']}


def rendered_again(before, snap):
    """The nodes of `snap`, by `identity`, that NVDA's buffer of `before` renders again, or for the first time: those an event names, those new to it, and those it does not reuse when it renders their parent."""
    old, now, was_in, is_in = by_identity(before), by_identity(snap), platform_places(before), platform_places(snap)
    new = now.keys() - old.keys()
    moved = {which for which, (parent, _) in is_in.items() if which not in new and was_in.get(which, (None,))[0] != parent}      # hidden and shown again elsewhere, with all it holds (1474-1483)
    invalid = with_invalid_parents(new | moved | changed_nodes(before, snap), old, now, is_in)
    fresh, whole = set(), set()      # `whole`: those of which everything below is rendered again too
    for which, node in now.items():      # depth first, as the tree lists them: a node comes after the one that holds it
        parent, previous = is_in.get(which, (None, None))
        refused = parent in fresh and not is_reused(node['role'], now[parent]['role'], same_previous=was_in.get(which, (None, None))[1] == previous)
        if which not in invalid and parent not in whole and not refused: continue
        fresh.add(which)
        if parent in whole or which in moved or node['role'] in ALWAYS_RENDERED_AGAIN: whole.add(which)
    return fresh


def is_reused(role, parent_role, same_previous):
    """Whether NVDA, as it renders a node again, keeps what it had of a child that nothing invalidated."""
    if role in ALWAYS_RENDERED_AGAIN or parent_role in RENDERS_ITS_CHILDREN_AGAIN: return False
    return same_previous or role not in NOT_REUSED_AFTER_A_CHANGE_BEFORE_IT


def with_invalid_parents(invalid, old, now, places):
    """`invalid`, and the parent of each of those that NVDA invalidates with it: of what is between a table and its rows, and of an item of a list or a tree that is or was the selected one."""
    invalid = set(invalid)
    for which, node in reversed(now.items()):      # a node before the one that holds it, so that an update goes up through every level
        if which not in invalid or which not in places: continue
        parent = places[which][0]
        selected = node.get('selected') or old.get(which, {}).get('selected')
        if node['role'] in UPDATES_ITS_PARENT or (selected and now[parent]['role'] in SELECTS_ITS_ITEMS): invalid.add(parent)
    return invalid


def changed_nodes(before, snap):
    """The nodes in both trees, by `identity`, that an event names: one of its own properties changed, or what it holds itself."""
    was_holding, holding = held_by(before), held_by(snap)
    old = by_identity(before)
    return {which for which, node in by_identity(snap).items() if which in old and (told_of(node) != told_of(old[which]) or holding[which] != was_holding[which])}


def told_of(node):
    """What of a node itself Chromium tells NVDA of when it changes."""
    states = {state: value for state, value in node.get('state', {}).items() if state not in SILENT_STATES}
    return [node.get(key) for key in RAISES_AN_EVENT], states


def platform_children(snap):
    """(node, its children) as the platform's tree has them, in order: a line box is none (IAccessible2 has no object for one)."""
    by_ix = {node['ix']: node for node in snap['nodes']}
    for node in snap['nodes']:
        yield node, [kid for kid in (by_ix[ix] for ix in node.get('childrenIx', [])) if kid['role'] != 'inlineTextBox']


def held_by(snap):
    """By `identity`, what each node holds itself: its children, a text with its words, whose change is told of the node that holds it."""
    return {identity(node): [(identity(kid), kid.get('name') if kid['role'] == 'staticText' else None) for kid in kids] for node, kids in platform_children(snap)}


def platform_places(snap):
    """By `identity`, (the node that holds each node, the one before it there or None)."""
    return {identity(kid): (identity(node), identity(kids[at - 1]) if at else None) for node, kids in platform_children(snap) for at, kid in enumerate(kids)}


def alerts_of(snap):
    """The alerts of a tree that the browser's tree holds (not those the page marks `aria-hidden`), by the DOM node of each: a frame's nodes are numbered anew at each read (cdp.py `_read_frame`), their DOM nodes are not."""
    return {n.get('backendId', n['uid']): n for n in swept_nodes(snap) if n['role'] == 'alert'}


def frames_of(snap):
    """The frames whose nodes a tree holds, by the number frame_tree.py gave each; 0 is the page's own."""
    return {n['uid'] // frame_tree.FRAME_BASE for n in snap['nodes']}


def index_children(snap):
    """Lookups the dump does not carry: node by ix, children by ix, parent by ix (the dump lists a node's children by the ix of each)."""
    pos = {n['ix']: n for n in snap['nodes']}
    snap['_pos'] = pos
    snap['_index'] = {n['ix']: [pos[c] for c in n.get('childrenIx', []) if c in pos] for n in snap['nodes']}
    snap['_parent'] = {c['ix']: pos[ix] for ix, kids in snap['_index'].items() for c in kids}
    return snap


def swept_nodes(snap):
    """The nodes of a tree that a sweep of it reads: without what the page hides (`without_aria_hidden`), a part that holds the focus kept."""
    return without_aria_hidden(snap['nodes'], snap.get('focusIx'))


def tree_signature(snap):
    """What a screen reader reads of a state: roles and names, in order. Two states with the same signature are one state to a sweep."""
    rows = [(n['role'], n.get('name') or '', n.get('value') or '') for n in swept_nodes(snap) if n['role'] not in ('inlineTextBox', 'lineBreak')]
    return hashlib.sha1(json.dumps(rows).encode()).hexdigest()[:16]


def sweep_key(snap):
    """What `Page.swept` holds a state under: by its own tree's address, as the page may be at its next one when the state ends (A11-640)."""
    return address_of(snap), tree_signature(snap)


CAPTURE_FIELDS = ('t', 'seq', 'ms', 'why', 'doc')      # of the capture of a tree, not of the tree: they differ between any two (`doc`: which document it was read of, which a reload with the same content changes)
DIAGNOSTIC_FIELDS = ('viewport',)      # of a tree, for the table of units (A11-645): no walk reads them, so that two trees that differ in them alone are one tree to sweep


def tree_digest(snap):
    """Everything a walk can read of a tree, the states, levels and positions the signature leaves out included."""
    read = {k: v for k, v in snap.items() if k not in CAPTURE_FIELDS + DIAGNOSTIC_FIELDS and not k.startswith('_')}      # `_pos` and the like are index_children's, made from the nodes
    return hashlib.sha1(json.dumps(read, sort_keys=True).encode()).hexdigest()


def content_nodes(snap):
    """How many nodes of a tree are there for a screen reader to read: the ones `tree_signature` reads."""
    return sum(1 for n in swept_nodes(snap) if n['role'] not in TEXT_NODES)


LISTED_ROLES = frozenset(('heading', 'link', 'button', 'popUpButton', 'checkBox', 'radioButton', 'comboBoxSelect', 'textField', 'textFieldWithComboBox', 'searchBox', 'listBox', 'slider', 'spinButton', 'switch',
                          'image', 'list', 'banner', 'complementary', 'contentInfo', 'main', 'navigation', 'search', 'form', 'region', 'iframe', 'embeddedObject'))      # what the sweep's seven kinds list, by Chromium's names for the roles


def listed_signature(snap):
    """What a sweep of a tree would list, as a set of (role, name): two trees with the same one give the same lists, whatever else on the page was said or drawn again. Prose is not in it, nor is a node's place."""
    return frozenset((n['role'], n.get('name') or '') for n in swept_nodes(snap) if n['role'] in LISTED_ROLES)


def describe_tree(snap):
    """What a sweep record says of the tree it was made from, so that a sweep that found nothing can be read against the tree (A11-606): its size, which read it was, and whether the document had loaded."""
    described = {'nodes': len(snap['nodes']), 'content': content_nodes(snap), 'seq': snap.get('seq'), 't': snap['t'], 'docLoaded': snap['nodes'][0].get('docLoaded', True), 'why': snap.get('why'), 'dialogOnly': behind_a_modal_dialog(snap) or 'rootedAt' in snap or None}
    return {k: v for k, v in described.items() if v is not None}


def root_children(snap):
    """The nodes under the document's root. A tree that has been through `index_children` has them looked up; one that has not (the sweeper's process is sent the nodes alone) is read for them."""
    if '_index' in snap: return snap['_index'][snap['nodes'][0]['ix']]
    wanted = set(snap['nodes'][0].get('childrenIx', []))
    return [n for n in snap['nodes'] if n['ix'] in wanted]


def behind_a_modal_dialog(snap):
    """Whether a tree is a dialog and nothing else. Chromium leaves every node outside an open modal dialog (`showModal()`) out of its accessibility tree (DevTools' `activeModalDialog`, a reason a node is ignored),
    so a page that opens one, a consent notice, is read as the dialog alone from then on. The fleet's NVDA reads the same: only the dialog, as the buffer of a web dialog that is rooted at it (`WebDialog`,
    NVDA's `behaviors.py`; the records are in results/round-2-causes/a11-614-modal-at-load.md). A `load` is swept from the page's own tree, before the notice, where the notice opened after the fleet's NVDA reads (`keep_in_state`, NOTICE_BEFORE_THE_READ_MS; A11-686), and a tree that is the dialog alone is swept from the dialog (`rooted_at_the_dialog`)."""
    nodes = swept_nodes(snap)
    children = root_children(snap if nodes is snap['nodes'] else {'nodes': nodes})
    return len(children) == 1 and children[0]['role'] in DIALOG_ROLES


def rooted_at_the_dialog(nodes, address, uid=None):
    """The nodes of the dialog `uid` (of a tree that is a dialog alone, that dialog), as a buffer of the dialog has them: the dialog is the root (NVDA gives a web dialog a tree interceptor of its own, whose root is the dialog, and lists what is in it),
    with the document's address, which a link is "same page" or not by. A dialog that is not the root of its buffer is an embedded application with no children (`gecko_ia2.cpp`, `emu/standin.py`), and every kind would find nothing."""
    if uid is None: dialog = next(n for n in nodes if n['ix'] == nodes[0]['childrenIx'][0])
    else: dialog = next(n for n in nodes if n['uid'] == uid)      # not by its `ix`: a tree with parts added to it is numbered anew (`with_parts`)
    inside = set(dialog.get('childrenIx', []))
    below = []
    for n in nodes:      # depth first: a node is listed before what is below it
        if n['ix'] not in inside: continue
        inside.update(n.get('childrenIx', []))
        below.append(dict(n, depth=n['depth'] - dialog['depth'] + nodes[0]['depth']))
    return [dict(dialog, url=address, depth=nodes[0]['depth']), *below]


def dialog_with_the_focus(snap):
    """The innermost `dialog` or `alertDialog`, modal or not, that holds the focus of a tree, else None. NVDA gives it a buffer of its own as the focus enters it (`ia2Web.py` gives a dialog `WebDialog`, whose
    `_get_shouldCreateTreeInterceptor` is true in a page that has one; NVDA's `behaviors.py`), so its sweeps read the dialog and not the page. Whether a load is swept from it is `Predictor.dialog_read_from`'s."""
    nodes = {n['ix']: n for n in snap['nodes']}
    parents = {kid: n['ix'] for n in snap['nodes'] for kid in n.get('childrenIx', [])}
    ix = snap.get('focusIx')
    while ix in nodes:
        if nodes[ix]['role'] in DIALOG_ROLES: return nodes[ix]
        ix = parents.get(ix)
    return None


def left_the_dialog(snap, uid):
    """Whether the dialog `uid`, which held the focus, is still in `snap` with the focus on the document: the walk takes it there before its first Tab, and NVDA had read the dialog by then. A focus that the page
    put on another element is the page's to be read."""
    return snap.get('focusIx') == snap['nodes'][0]['ix'] and any(n['uid'] == uid for n in swept_nodes(snap))


def focused_dialog_uid(snap):
    dialog = dialog_with_the_focus(snap)
    return dialog and dialog['uid']


def not_the_dialog_s_reading(snap, dialog, held, began):
    """Whether a tree is not what NVDA read of a state that began `began`, with `dialog` the uid of the one the tree before was read from (`Predictor.dialog_read_from`) and `held` of the one that held the focus in it, either None: the page of that dialog with the focus taken out of
    it, or another dialog that took the focus after the fleet's NVDA reads (as a modal notice that late is, A11-686)."""
    if dialog is not None and left_the_dialog(snap, dialog): return True
    return focused_dialog_uid(snap) not in (None, held) and opened_after_the_read(snap, began)      # whatever it is read as: a late notice is not what was read, `aria-modal` or not


def not_what_nvda_reads(snap, quiet):
    """Whether a tree after the quiet of a `load` is not one the fleet's NVDA read: a modal dialog, or one that took the focus, more than NOTICE_BEFORE_THE_READ_MS after the `load` (A11-686), or the page of a
    dialog that held the focus, with the focus gone from it."""
    if behind_a_modal_dialog(snap) and not quiet.modal and opened_after_the_read(snap, quiet.t): return True
    return not_the_dialog_s_reading(snap, quiet.dialog, quiet.held, quiet.t)


def opened_after_the_read(snap, began):
    """Whether a tree is of a time past NOTICE_BEFORE_THE_READ_MS from `began`, the start of its state (both in milliseconds, the clock of a tree's `t`): later than the fleet's NVDA reads (A11-686)."""
    return snap['t'] - began > NOTICE_BEFORE_THE_READ_MS


def dialog_over_a_larger_page(snap, kept):
    """Whether `snap` is a dialog and nothing else, and `kept` a page that has more nodes to sweep than it."""
    return behind_a_modal_dialog(snap) and not behind_a_modal_dialog(kept) and len(swept_nodes(kept)) > len(swept_nodes(snap))


def hides_the_page(snap, kept, began):
    """Whether `snap`, a tree that is a dialog and nothing else, is a page that a modal dialog hides, and not the page's reading: the tree `kept` is a page it has fewer nodes than (else a page that is a dialog, after
    a tree with nothing drawn yet, is the dialog's), and it came more than NOTICE_BEFORE_THE_READ_MS after the state began `began`. A notice that opened sooner is open when the fleet's NVDA reads, and is the tree (A11-686);
    one that opens later (amtrak's and nationwide's, at the end of the test) is not, and the page is (A11-606)."""
    return dialog_over_a_larger_page(snap, kept) and opened_after_the_read(snap, began)


def nearly_empty(found, about):
    """`{treeNodes}` for a sweep that found next to nothing on a page that had content, else None: the page is the fullest tree of its state or the one that was swept, whichever had more of it. A page that is only a
    modal dialog is not told: NVDA reads only the dialog, and the sweep lists it (A11-614), so what it lists is the reading and not a miss of one."""
    if found['tree'].get('dialogOnly'): return None      # a notice that replaced the page in its state (A11-686) is what NVDA reads, whatever page the state had before it
    items = sum(len(kind) for kind in found['lists'].values())
    content = max(found['tree']['content'], about.get('fullest', {}).get('content', 0))
    if items > NEAR_EMPTY_ITEMS or content <= PAGE_CONTENT_NODES: return None
    return {'treeNodes': content}


KEY_READS = frozenset(('keydown', 'keyup'))      # why a tree was read (cdp.py `why`): the test pressed a key
LOAD_READS = frozenset(('installed', 'loadComplete', 'pageshow', 'readystatechange'))      # why a tree was read: the document loaded, which a quick test's first key can be merged with in one read


def read_for_a_key(snap):
    """Whether a tree was read because the test pressed a key, and for no load of the document. What the page draws from there is of the test's own making and is not the page as it loaded (A11-609): no tree from the first
    such one is part of a state, and the load of a page that never goes quiet before the first key (a carousel, a clock, a widget that keeps drawing) is swept from the last tree before it, and not, as it was, from the tree
    after the test's last key, which the readings' timing decided (A11-740)."""
    why = snap.get('why') or ()
    return not KEY_READS.isdisjoint(why) and LOAD_READS.isdisjoint(why)


MODIFIER_KEYS = frozenset(('Shift', 'Control', 'Alt', 'Meta'))


def keys_pressed(heard, page_uid, since, t):
    """The keys the test pressed on the page (a modifier alone is none) between the start of its state (`since`) and the start of a tree's read (`t`)."""
    return [e for e in heard if e['e'] == 'keydown' and e.get('page') == page_uid and e.get('key') not in MODIFIER_KEYS and since <= e['t'] < t]


def two_keys_pressed(heard, page_uid, since, t):
    """Whether the test had pressed two keys on the page (a modifier alone is none) between the start of its state (`since`) and the start of a tree's read (`t`)."""
    return len(keys_pressed(heard, page_uid, since, t)) >= 2


def opened_at_the_focus(snap, before):
    """Whether `snap` shows something the tree `before` did not where the focus is: the node with the focus or one that holds it, or a part of that node or of what holds it directly, as the menu a button opens is when
    the Tab comes to it (A11-889: 18702). What the page adds to its top level beside the focus is the page drawing itself, and is not this."""
    node = focus_node(snap)
    if node is None: return False
    holder = snap['_parent'].get(node['ix'])
    beside = snap['_index'].get(holder['ix'], []) if holder is not None and holder['ix'] in snap['_parent'] else []      # not of the root: a page draws its late parts there
    at_the_focus = [*holding(snap, node), *snap['_index'].get(node['ix'], []), *beside]
    shown = {n['uid'] for n in before['nodes'] if not is_invisible(n)}
    return any(n['uid'] not in shown and not is_invisible(n) for n in at_the_focus)


def is_invisible(node): return bool(node.get('state', {}).get('invisible'))


def holding(snap, node):
    """`node` and every node that holds it, up to the root."""
    while node is not None:
        yield node
        node = snap['_parent'].get(node['ix'])


def read_over_the_move(snap, event):
    """Whether `snap` was being read when the page told the focus move `event`, and has the focus on the very element that took it: it shows the page after the move, though it is dated before it. Waiting for a tree
    dated after the move would tell it from one read after the test's next key, by which the page may have taken back what it showed on focus (A11-889)."""
    if event['e'] != 'focusin' or event.get('backendNodeId') is None or not snap['t'] <= event['t'] <= snap['t'] + snap.get('ms', 0): return False
    focused = focus_node(snap)
    return focused is not None and focused.get('backendId') == event['backendNodeId']


def tree_has_come(page, event, t, behind):
    """Whether the tree that answers `event` is there, by the trees read up to `t`: the first dated at or after it, or for a focus move with none of the page's events waiting ahead of it (`behind`) the one being read
    as it happened (`read_over_the_move`)."""
    if event['t'] <= t and event['t'] <= page.last['t']: return True
    return not behind and read_over_the_move(page.last, event)


def about_state(state, swept, ended_by):
    """What the record of a state's sweep says of the state (A11-606): the fullest of its trees, how many it had, what ended it, and its last tree where that is not the one swept."""
    about = {'fullest': describe_tree(state['fullest']), 'trees': state['trees'], 'endedBy': ended_by}
    if state['last'] is not swept: about['last'] = describe_tree(state['last'])
    if state.get('late'): about['late'] = state['late']
    if state['trigger'] == 'load' and notice_opened_over_the_page(state, swept): about['noticeAfterMs'] = swept['t'] - state['t']
    return about


def notice_opened_over_the_page(state, swept):
    """Whether the tree swept is a dialog alone that came after a larger page tree: one of the state's own, or the one the `load` was swept from before the state was opened again (`late`) (A11-686)."""
    if dialog_over_a_larger_page(swept, state['fullest']): return True
    return behind_a_modal_dialog(swept) and state.get('late', {}).get('quietNodes', 0) > len(swept['nodes'])


def without_fragment(url): return (url or '').split('#')[0]
def moved_to(event, address): return dict(event, url=address, pageUrl=address)


def holds_dom_nodes(snap): return any(node.get('backendId') is not None for node in snap['nodes'])


def unanswered(event, snap):
    """Whether the browser never said which element took the focus, of a tree that could have held it by its DOM node: a name is then no evidence, as a namesake has it too (A11-959)."""
    return event.get('resolution') in UNANSWERED and event.get('backendNodeId') is None and holds_dom_nodes(snap)


def read_as_it_happened(trees, event):
    """(the tree that was being read as the focus move `event` was made and shows it (`read_over_the_move`), the tree read after it), or None. `trees` in the order they were read."""
    return next(((over, after) for over, after in zip(trees, trees[1:]) if read_over_the_move(over, event)), None)


def next_focus_move(heard, event):
    """The page's first focus move after `event`, of those heard so far, or None."""
    return next((h for h in heard if h['e'] == 'focusin' and h.get('page') == event.get('page') and h['t'] > event['t']), None)


def focus_has_left(snap, event):
    focused = focus_node(snap)
    return focused is None or focused.get('backendId') != event.get('backendNodeId')


def tells_something(event):
    """Whether there is anything to say of an event. A page reports its dialogs and error messages when it loads even where it has none, and that report is not one a test can lose."""
    return event['e'] != 'observe' or bool(event['dialogs'] or event['errors'])      # what the dialog log (dialog_events.py) is told is not counted: an observe with only that is not an event a test can lose


ModalReport = collections.namedtuple('ModalReport', 'holds_focus t')      # of a page's last report of its dialogs: whether an open `aria-modal` one is among them that the focus went into, and when it was said
NO_MODAL_REPORT = ModalReport(False, None)


def address_of(snap):
    """The address of the document as of this tree: the document's own (`docUrl`: the tree data's, which follows a pushState), else the web area's."""
    root = snap['nodes'][0]
    return root.get('docUrl') or root.get('url') or snap['url']


Quiet = collections.namedtuple('Quiet', 'listed nodes modal t ever dialog held depth rested below gone')      # the tree a `load` was last swept from when its state went quiet: what a sweep of it lists, its size, whether it was a modal dialog alone, the state's time, and everything that any sweep of the load listed (A11-713), the dialog it was read from, by its uid, and the one that held the focus, how far down the page was scrolled in it, the last tree since that was scrolled no further, what the trees scrolled further down since have listed (`scrolled_on`), and what of the swept tree a scroll has taken away (`not_yet_back`)
def quiet_of(state, dialog, before=None):
    """The `Quiet` of a state's swept tree. For a late sweep, `before` is the `Quiet` it follows: what the load was swept from stays whether it was a modal dialog alone, and everything listed so far is kept (A11-713)."""
    snap = state['snap']; listed = listed_signature(snap); held = focused_dialog_uid(snap)
    gone = state.get('gone', frozenset())
    if before is None: return Quiet(listed, len(snap['nodes']), behind_a_modal_dialog(snap), state['t'], listed, dialog, held, scrolled_to(snap), None, frozenset(), gone)
    return before._replace(listed=listed, nodes=len(snap['nodes']), ever=before.ever | listed, dialog=dialog, held=held, depth=scrolled_to(snap), rested=None, below=frozenset(), gone=before.gone | gone)


def taken_by_the_scroll(shown, snap):
    """What `shown` lists and `snap`, of the same page scrolled further down, does not: a header that drops its menu. Empty where `snap` is scrolled no further. A tree that has lost something this way does not take
    the place of the one before it as the page's `load` (A11-971): where reads are slow the load is not yet quiet when the corpus walk scrolls to its start (18689)."""
    return listed_signature(shown) - listed_signature(snap) if scrolled_to(snap) > scrolled_to(shown) else frozenset()


def not_yet_back(quiet, snap):
    """Whether `snap` still lacks something of the swept tree that a scroll took away. A page scrolled back up draws its header again some moments after (18631): until then the tree is what the scroll left, and no
    late loading (A11-971). A tree that lists something neither the sweeps nor the scrolled trees did is the page's own drawing all the same, whether the header is back or not."""
    listed = listed_signature(snap)
    return bool((quiet.listed - listed) & quiet.gone) and listed <= quiet.ever | quiet.below


def scrolled_on(quiet, snap):
    """Whether `snap` is of the page scrolled further down than it was as its `load` was last swept. What differs in it may only follow the scroll (a header that drops its menu), and is not the page's
    own late loading: it opens no late sweep by itself (A11-971, 18631 and 18689, where the corpus walk scrolls to its start once the lists are read and stays there; the box swept first and was scrolled
    after). The limit: what the page draws by itself while it stays scrolled further down is not swept either, since the trees do not say why a page changed; it is treated as acted on, as after a key (the ticket's
    Decisions, 2026-12-26). Once the page is back where it was swept, what it showed further down counts (A11-909), and a tree there is compared as before (A11-609, A11-713)."""
    return quiet is not None and scrolled_to(snap) > quiet.depth


def left_by_a_scroll(quiet, snap):
    """Whether `snap` is not the page at rest where its `load` was swept: scrolled further down, or back and not yet drawn as it was."""
    return scrolled_on(quiet, snap) or not_yet_back(quiet, snap)


def tree_before_the_key(page, key):
    """The last tree the page was at rest in as the test pressed `key`: one read before it, and not for a key."""
    return next((tree for tree in reversed(page.trees) if tree['t'] <= key['t'] and not read_for_a_key(tree)), page.last)


def is_time(t):
    """Whether `t` is a time that events can be ordered by: a finite number (a boolean is not one, and neither is a string that reads as one)."""
    return type(t) is int or (type(t) is float and math.isfinite(t))      # an int is finite however large: `math.isfinite` would raise for one


Request = collections.namedtuple('Request', 'trigger t tree_at about', defaults=({},))      # one asking for a tree to be swept: what asked, the time it asked about, the time of the tree, and what its record says of the state it asks for (`about_state`)


class Walk:
    """One sweep of one tree of a page, and the names it is recorded under. A load and a route are states of the page and a dialog is not, so a tree walked for a dialog alone is still owed to the state it is
    (A11-582: a page with a dialog open as it loads had no `load` sweep). The state takes the dialog's walk only of the very same tree: a record's lists are what a walk of the tree at its `treeAt` says."""
    def __init__(self, page, snap, request, key, fullest=None, fallback=None):
        self.page, self.page_uid, self.url, self.snap, self.digest = page, page.uid, snap['url'], snap, tree_digest(snap)      # the page itself, and not its number: a runtime that is restarted numbers its pages again
        self.tree = describe_tree(snap)      # what its records say of the tree
        self.key = key      # what `Page.swept` holds it under
        self.fullest = fullest      # the fullest tree of the state a `load` is swept for, where it is not the one walked: it is walked in its place if this finds next to nothing (`retried`). Dropped with the result
        self.fallback = fallback      # for the sweep of a fuller tree that `retried` asked for: what the first sweep found and the request it was for, told if this one is not made
        self.requests = [request]      # one record is made for each
        self.found = None      # what the sweep found, once the tree has been walked
        self.not_made = None      # why the tree will never be walked, once that is known

    def owes(self, trigger): return trigger != 'dialog' and all(request.trigger == 'dialog' for request in self.requests)


class Retell:
    """A walk asked for before, told once more in its turn: it waits behind every walk asked for before now, so that its record is the last of them in the report (A11-935). What `fail_walk` reads of a `Walk`, it has."""
    def __init__(self, walk, request):
        self.walk, self.page_uid, self.url, self.requests = walk, walk.page_uid, walk.url, [request]
        self.not_made = self.fallback = None

    found = property(lambda self: self.walk.found)      # one that has been made is not lost with the sweeper


class Page:
    def __init__(self, uid):
        self.uid = uid; self.last = None; self.root_uid = None; self.url = None; self.spoke_load = False; self.focus_uid = None; self.focus_name = None; self.focus_sampled = None      # `focus_name`: what the browser named the focused node once it had the focus, where the tree read it with none (`named_on_focus`); `focus_sampled`: the focus last moved by the tree's own focus (`sampled_focus`), `'told'` or `'silent'`, and the page's `focusin` for that element is still to come
        self.alerts = set(); self.frames = {0}; self.alerts_read_to = 0      # the alerts of the last loaded tree and the frames it held, and the time up to which trees answer for an alert that appeared (`alert_the_new`)
        self.unseen_alerts = []      # alerts the page script saw appear, and no tree read since has shown (`say_unseen_alerts`)
        self.observed = set(); self.swept = {}; self.reports_focus = False; self.sweep_wanted = None; self.state = None
        self.dialogs = DialogLog()      # the dialogs the page opened and closed while it was walked, as the fleet's capture records them (dialog_events.py); told when the document or the run ends
        self.later_sweeps = 0      # the walks scheduled for states other than a load, against PAGE_SWEEP_LIMIT
        self.passed = None      # a tree of the same load read scrolled to another depth than `low`: what both have at one place in the window is fixed in it (`stays_in_the_window`)
        self.low = None      # the loaded tree of the document's `load` read furthest down the page before the test's first key: the sweep of the `load` adds what it shows (`with_what_scrolling_shows`)
        self.keys_since = 0; self.modal_dialogs = set()      # the time from which a key is of this document (0 for the page's first: a test can be faster than the first tree), and the dialogs a load is not read from as they are `aria-modal` (`dialog_read_from`)
        self.quiet = None      # the tree the document's `load` was swept from when it went quiet, as `Quiet`: a tree after it that lists differently is swept again (`late_tree`)
        self.at_top = None; self.scrolled_at = None      # the last tree of the document read before the page was first scrolled, a loading one too, and the time of the first tree read scrolled (`unmet_walking_up`)
        self.late_sweeps = 0      # the times the load has been swept again, against LATE_SWEEPS and LATE_GROWTH_SWEEPS
        self.trees = []      # the loaded trees of the current document that a focus move may still be answered from, in the order they were read
        self.first_read_end = None      # when the read of the current document's first tree ended: from then on a tree of it was in force, whether or not it is still kept
        self.held = []      # the trees whose focus is the document's first, held back (`sampled_focus`) until the page's own event answers it: (tree, time), one for each focus they show
        self.tab_target = None      # the node NVDA's Tab sends the focus to from its caret (`tab_from_the_caret`), `{'uid', 't'}`, until the browser's focus move for that Tab arrives
        self.heard_doc = None      # the document (`doc`, cdp.py) of the last key or focus move that was answered on this page (`page_typed_on`)
        self.focus_unknown = False      # the focus moved to an element the browser never named (`lose_unanswered`), and NVDA has not followed it
        self.stepped_over = None      # the browser's stop that NVDA's override replaced, `(tree, node, event)`, until the test acts on it or the focus moves again
        self.nvda_focus = None      # the node NVDA's Tab focused while the browser's focus stayed on the document, as the page cancels the test's own Tab (`take_nvdas_focus`), until a `focusin` moves the focus
        self.tab_at = None      # the time of the last key, where it was a plain Tab: a `focusin` soon after it is that Tab's move (`move_focus`)
        self.tab_stop = None      # the last stop, where the Tab before the next key moved the focus to it and the page may yet take it away (`tell_focus_left`), `{'t', 'doc'}`
        self.silent_tab = None      # a Tab whose `focusin` has not come (`tell_silent_tab`), `{'t', 'doc', 'tree'}`: `tree` is the first one whose read began at the key's millisecond or later


NO_PART_OF_A_NAME = ('inlineTextBox', 'listMarker')
SKIPPED_IN_A_NAME = ('alert', 'application', 'article', 'banner', 'blockquote', 'complementary', 'dialog', 'document', 'feed', 'figure', 'form', 'grid', 'group', 'header', 'listBox', 'log', 'main', 'menu', 'navigation',
                     'radioGroup', 'sectionHeader', 'status', 'tabPanel', 'toolbar', 'tree')      # Blink leaves what these hold out of a name made from contents
VALUED = ('textField', 'textFieldWithComboBox', 'searchBox', 'comboBoxSelect', 'comboBoxMenuButton', 'comboBoxGrouping', 'spinButton', 'slider')      # a control inside a name is said by its value
OWN_NAME = ('attribute', 'relatedElement', 'value')
NAMED_WHILE_FOCUSED = ('listItem', 'genericContainer', 'section')


NUMBER = re.compile(r'[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?')      # what a number field's value can be, as the browser keeps it
TAB_FOCUS_MS = 200      # a focus this soon after a Tab is the Tab's (the page tells it within some 20 ms)
CHANGES_A_NUMBER = ('ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Backspace', 'Delete')      # keys that change a field's value and are not typed characters (`before_typing` reads back past those)


def normal(text): return re.sub(r'\s+', ' ', text or '').strip()
def squashed(text): return re.sub(r'\s+', '', text or '')


def focused_on(snap, node, name=None, offscreen=False, described={}, shown=None):
    """The snapshot as it was when `node` took the focus: the tree is read some time after the move, and by then its `focused` flag may be on a later stop. The node that takes the focus has it, no other has,
    and it is on the screen (the browser scrolls a focused element into view), whatever the tree says of where it is now, unless `offscreen` says that the browser could not bring it there (`stays_off_screen`).
    `name` is what the browser named it once it had the focus, where the tree read it with none (`named_on_focus`), and `described` the description it was given then (`described_on_focus`). `shown` is True where the element was shown as it took the focus (`shown_on_focus`): the node loses `invisible`, which a tree read after a menu closed gives it."""
    nodes = []
    for n in snap['nodes']:
        want = n['ix'] == node['ix']
        if n is node or bool(n.get('state', {}).get('focused')) != want:
            state = {**n.get('state', {}), 'focused': want, **({'offscreen': offscreen} if want else {})}
            if want and shown: state.pop('invisible', None)
            n = dict(n, state=state, **({'name': name} if want and name is not None else {}), **(described if want else {}))
        nodes.append(n)
    return dict(snap, focusIx=node['ix'], nodes=nodes)


def with_number_selected(snap, uid):
    """`snap` with the value of the number field `uid` selected, as the browser leaves it when a Tab moves the focus there (`tabbed_to`): its caret cannot be asked (`selectionStart` is null), and `PAGE_JS` reads the
    document's selection only where the tree is read while the field still has the focus, which a test's next Tab seldom leaves time for (A11-809, P07). A value said in words (`aria-valuetext`) is not the digits selected."""
    n = node_of(snap, uid)
    value = str(n.get('value') or '')
    if n.get('inputType') != 'number' or not NUMBER.fullmatch(value): return snap
    return dict(snap, nodes=[dict(m, textSelStart=0, textSelEnd=len(value)) if m is n else m for m in snap['nodes']])


def with_tab_selected(snap, uid):
    """`snap` with the tab `uid` selected, where the browser selects it for having the focus (axtree.py `tabs_selected_by_focus`)."""
    n = node_of(snap, uid)
    if not n.get('selectsOnFocus'): return snap
    return dict(snap, nodes=[dict(m, selected=True) if m is n else m for m in snap['nodes']])


def tabbed_to(heard, t):
    """Whether the focus move at `t` was a Tab's, and the value it selected is still the field's. `heard` is the page's keys and focus moves as they arrived: the last key at `t` is a Tab (with no Ctrl, Alt or Meta) no more than
    TAB_FOCUS_MS before, no other focus move came between them (a click, a handler that sends the focus on), and no key since has changed a number without typing it."""
    keys = [e for e in heard if e['e'] == 'keydown']
    last = max((e for e in keys if e['t'] <= t), key=lambda e: e['t'], default=None)
    if last is None or last.get('key') != 'Tab' or last.get('ctrl') or last.get('alt') or last.get('meta') or t - last['t'] > TAB_FOCUS_MS: return False
    if any(e['e'] == 'focusin' and last['t'] <= e['t'] < t for e in heard): return False
    return not any(e['t'] > t and e.get('key') in CHANGES_A_NUMBER for e in keys)


def named_while_focused(snap, uid, name):
    """`snap` with the name the browser gave the node `uid` once it had the focus (`named_on_focus`), where this tree has the focus on it (`focusIx`) and reads it with none: the focus object NVDA holds is named so, and a tree that names it otherwise is
    taken for a focus that has moved. A tree where the node has not the focus is as it was read."""
    n = focus_node(snap)
    if n is None or n['uid'] != uid or normal(n.get('name')): return snap
    return dict(snap, nodes=[dict(m, name=name) if m is n else m for m in snap['nodes']])


def says_the_focus(tree, before):
    """Whether `tree` says where the focus was before `before`: its read had ended by then (one still being read can show the next move), and it has the focus on a node."""
    return tree is not None and tree['t'] + tree.get('ms', 0) <= before and focus_node(tree) is not None


def says_the_document(key, doc):
    """Whether the `keydown` `key` says the document of `doc` has the focus (`at`, `document.activeElement` as it is pressed: BODY). The key has to be of that document: a key heard inside a frame names none, and its
    BODY is the frame's (A11-982). No other tag names one node."""
    return (key.get('at') or {}).get('tag') == 'BODY' and key.get('doc') is not None and key['doc'] == doc


def document_the_key_says(trees, tab, key):
    """Where `key`, the `keydown` that ended the wait for the Tab `tab`, says the document has the focus (`says_the_document`), the newest of `trees` whose read had ended by then, as a copy with the focus on the
    document. Else None."""
    if not says_the_document(key, tab['doc']): return None
    snap = tree_in_force(trees, key['t'])
    if snap is None or of_another_document(key, snap): return None
    return focused_on(snap, snap['nodes'][0])


def subtree(snap, node):
    """`node` and every node it holds, in tree order."""
    waiting = [node]
    while waiting:
        each = waiting.pop(); yield each
        waiting.extend(reversed(snap['_index'].get(each['ix'], [])))


def redrawn(snap, node, drawn):
    """`snap` with the characters CSS draws in `node` and what it holds made those the element showed as it took the focus (`drawn`, cdp.py `LISTENER`), in the drawn texts and in the names made from contents. A
    character CSS draws is a text of its own in the tree, with no element behind it (no `backendId`). Where the tree has as many of them as the element showed, each is taken for the one shown in its place. The tree
    stands as it was read where it has not, where one character would become two, or where the page's own words have that character too, in a text or a name: which is which is not told. A name an author gave
    (`aria-label`) is never changed (A11-627: census.gov's cards change their arrow on `:focus`, and the walk was on before a tree showed it)."""
    inside = list(subtree(snap, node))
    texts = [n for n in inside if n['role'] == 'staticText' and n.get('name')]
    held = [n['name'] for n in texts if n.get('backendId') is None and len(n['name']) == 1 and ord(n['name']) >= DRAWN_FROM]
    if not drawn or len(held) != len(drawn) or held == list(drawn): return snap
    shown = dict(zip(held, drawn))
    if any(shown[old] != new for old, new in zip(held, drawn)): return snap      # one character would become two
    own = ''.join(n['name'] for n in texts if n.get('backendId') is not None)
    if any(old in own or any((n.get('name') or '').count(old) > held.count(old) for n in inside) for old in shown): return snap
    table, ixs = str.maketrans(shown), {n['ix'] for n in inside if n.get('nameFrom') == 'contents'}
    return index_children(dict(snap, nodes=[dict(n, name=n['name'].translate(table)) if n['ix'] in ixs and n.get('name') else n for n in snap['nodes']]))


def drawn_on_focus(snap, node, event):
    """What the element showed drawn as it took the focus, for a tree that may not show it: '' where `snap` itself was read with the focus on `node`, and so has what the page drew once it had it, the page's own
    handlers of the focus included, which run after the listener asked."""
    held = focus_node(snap)
    moved = (event or {}).get('t')
    began_before = moved is not None and snap['t'] < moved      # a read that began before the move may have had the characters before the focus changed them (A11-889)
    return '' if held is not None and held['uid'] == node['uid'] and not began_before else (event or {}).get('drawn') or ''


def left_out_of_a_name(child, node):
    """Whether `child` of `node` is no part of a name made from contents: a line box or a marker, a container Blink leaves out, what the page hides, or an image it did not name (the name it has is the browser's prompt)."""
    hidden = child.get('state', {}).get('invisible') or child.get('ariaHidden') != node.get('ariaHidden')
    return hidden or child['role'] in NO_PART_OF_A_NAME + SKIPPED_IN_A_NAME or bool(child.get('unnamedImage'))


def named_from_contents(snap, node):
    """The name Blink makes of what a focused list item holds: its text, with a control said by its value or by the name the page gave it, without what is `left_out_of_a_name`; a part laid out as a block is set apart by
    a space, a part of the line is not. Each rule was read from Chromium's own answer on a made-up page (A11-809)."""
    said = []
    for child in snap['_index'].get(node['ix'], []):
        if left_out_of_a_name(child, node): continue
        if child['role'] in VALUED: text = child.get('value') or ''
        elif child['role'] == 'lineBreak': text = ' '
        elif child['role'] == 'staticText' or child.get('nameFrom') in OWN_NAME: text = child.get('name') or ''
        else: text = named_from_contents(snap, child) or child.get('name') or ''      # a `title` names a part only where it holds no text
        said.append(text if child.get('display', 'inline') == 'inline' else f' {text} ')
    return ''.join(said)


def named_on_focus(snap, node, event):
    """The name of the element once it had the focus, for a node the tree read without one, else None. Blink names a focusable list item or section from its content only while it has the focus
    (`AXObject::SupportsNameFromContents`: `consider_focus && IsFocused()`), so a tree read before the move has `''` for it; the page's `focusin` is asked what the browser says of the element right after the move
    (cdp.py `what_is`), and its `axName` is that name. NVDA reads the name of the object it is told of, which has the focus (A11-622). Where the browser was asked and answered with no name, the focus may already
    have moved on, and the name of a list item or section is made of the tree (`named_from_contents`, A11-809)."""
    name = (event or {}).get('axName')
    if not isinstance(name, str) or normal(node.get('name')): return None
    if not normal(name) and named_by_contents_when_focused(node): name = normal(named_from_contents(snap, node))
    return name if normal(name) else None


def named_when_overridden(snap, node):
    """The name of a node NVDA's own Tab focused where the browser's did not (`tab_override`), else None: no `focusin` asked the browser for it, and a focusable paragraph is one more that Blink names from what it
    holds only while it has the focus."""
    if normal(node.get('name')) or not named_by_contents_when_focused(node, NAMED_WHILE_FOCUSED + ('paragraph',)): return None
    name = normal(named_from_contents(snap, node))
    return name or None


def named_by_contents_when_focused(node, roles=NAMED_WHILE_FOCUSED):
    """Whether Blink names `node` from what it holds while it has the focus, of the roles asked about here (`AXObject::SupportsNameFromContents`, Chromium 159.0.8154.6 and 160.0.8195.19): a focusable list item or
    section, but not one that is typed into (`IsEditable`), and not the page's `body` or root. Blink also leaves out one with `aria-activedescendant`, which the tree does not carry."""
    state = node.get('state', {})
    if node['role'] not in roles or not state.get('focusable'): return False
    return not (state.get('editable') or node.get('htmlTag') in ('body', 'html'))


def described_on_focus(node, event):
    """The description the element was given as it took the focus, as the fields of its node, where the tree read it with none: a tooltip's script adds `aria-describedby` on focus, so no tree read before the move
    has it (A11-627). The browser is asked for it with the name (cdp.py `what_is`)."""
    said = (event or {}).get('axDescription')
    if node.get('description') or not said: return {}
    return {'description': said, 'descriptionFrom': event.get('axDescriptionFrom')}


def shown_on_focus(event):
    """True where the page's `focusin` says the element was shown as it took the focus (cdp.py `LISTENER`, `shown`), else None: a `false`, an unread `null` and a recording with no such field are all left to the tree."""
    return True if (event or {}).get('shown') is True else None


def view_moved(before, after):
    """Whether a node that both trees have is off the screen in one and on it in the other: the page was scrolled between them. The tree does not say where the page is scrolled to (the document's `scrollX` and `scrollY`
    are not read), only which nodes are in the viewport."""
    off = lambda n: bool(n.get('state', {}).get('offscreen'))
    was = {n['uid']: off(n) for n in before['nodes']}
    return any(n['uid'] in was and was[n['uid']] != off(n) for n in after['nodes'])


def stays_clipped(was, now):
    """Whether one box cuts a node off in both trees and could not have shown it in between. A shut box (of no width or height) shows nothing, though the browser scrolls its content to the node all the same. A box
    with some room, as a list, may have shown the node and scrolled on: there the node must be where it was on the page."""
    if was.get('clippedBy') is None or now.get('clippedBy') != was['clippedBy']: return False
    return bool(now.get('clippedShut')) or now.get('location') == was.get('location')


SCROLL_SETTLED_MS = 100      # a tree read within this time of a move shows the page before the browser has scrolled to the element: round 3's healthcare.gov trees began 11 to 17 ms after a focus and still had the node off the screen that the next, 76 ms after, has on it


SCROLL_LIMIT_MS = 1500      # the longest a focus move waits for the page to stop scrolling toward the element, on the browser's clock (the time of the trees)


def same_view(a, b):
    """Whether two trees were read with the page scrolled to the same place (a tree recorded before A11-645 has no viewport, and says nothing of it)."""
    va, vb = a.get('viewport') or {}, b.get('viewport') or {}
    return all(va.get(key) == vb.get(key) for key in ('pageX', 'pageY'))


def trees_around(trees, t, settle=0):
    """(the tree in force at `t`, the tree that shows the page after the move): None for a side that no tree is on. A tree is in force once its read is over. With `settle`, the page after the move is the first tree read `settle` ms or more after
    `t` that the page was scrolled to the same place in as in the tree after it (or as in the tree before the move): the browser scrolls a focused element into view smoothly, and a tree read in the middle of that shows the element where the scroll had come to by the time the read
    was made, which was the host's load and not the page's (18111, A11-740). A page that is still scrolling in the last tree read `SCROLL_LIMIT_MS` after the move has that tree taken, and until then none is, and the move waits."""
    kept = trees_since(trees, t)
    before = kept[0] if kept and kept[0]['t'] + kept[0].get('ms', 0) <= t else None
    later = [snap for snap in kept if snap['t'] >= t + settle]
    if not settle or before is None or not later: return before, (later[0] if later else None)
    if same_view(before, later[0]): return before, later[0]      # the page was not scrolled
    for snap, next_one in zip(later, later[1:]):
        if same_view(snap, next_one): return before, snap      # it had come to rest by this tree
    return before, (later[-1] if later[-1]['t'] >= t + SCROLL_LIMIT_MS else None)


NEXT_MOVE = 'next move'      # what `Predictor.answer` says of a focus move that waits for the page's next one to be heard (`tree_that_shows`)
SCROLLING = 'scrolling'      # what `Predictor.answer` says of a focus move that waits for the browser to have scrolled


def waits_for_scroll(trees, node, event):
    """Whether a focus move waits for a tree that shows the page after the browser has scrolled to the element (`SCROLL_SETTLED_MS`): the element was off the screen in the tree in force when it took the focus, and no tree has been read
    since that long after. An element on the screen has nothing to wait for, and neither has one whose DOM node the event does not name (a recording of the extension): a later tree that no longer has it could not be asked
    for it by name, so it is told from the trees there are."""
    if event.get('backendNodeId') is None: return False
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    was = None if before is None else node_of(before, node['uid'])
    return after is None and was is not None and out_of_view(was)


def out_of_view(node):
    """Whether a node is off the screen, or clipped away by a box it is in: one the browser scrolls to when it takes the focus."""
    return bool(node.get('state', {}).get('offscreen') or node.get('clippedBy') is not None)


def node_of(snap, uid): return next((n for n in snap['nodes'] if n['uid'] == uid), None)


def stays_off_screen(trees, node, event):
    """Whether the browser could not bring `node` onto the screen when it took the focus. Chromium scrolls a focused element into view, so a node that was off the screen in the tree read before the move and
    still is in the first tree read `SCROLL_SETTLED_MS` after it, with no node coming into the viewport or leaving it between the two (the page was not scrolled), is one it could not scroll to: a link in a box fixed beyond the window, left of the page, in a clipped container, or on a page
    that cannot scroll (a consent notice has locked it). NVDA is told the object's state as the browser has it, and says `off screen`. Any scroll between the two trees is the browser bringing something into view, and says
    nothing of this node (`stood_still` is the one exception: both trees say the page was not scrolled, and the box did not move): it is taken as on the screen, as `focused_on` always did (A11-208 had a node the tree read after later scrolls). Where no tree is before the move, the node is taken as on the screen, and so it is where none is after it, unless a shut box clips it in the tree in force (`shut_in`: 18117's and 18145's clicked fields).

    A node that the same box clips away in both trees (`axtree.Dom.clipped_by`) and could not have shown between them (`stays_clipped`) is off the screen whatever the page scrolled (A11-627: a shut drawer or sub-menu
    that the Tab key still walks), unless a tree of the move shows it on screen and unclipped (A11-994, 18123).

    A node the tree before the move lacks is off the screen where the page's `focusin` says it was not shown (`shown`) and it is hidden in the tree after (`arrived_off_screen`), or, with no tree after yet, a shut box
    clips it in the tree the move is told from.

    A frame's document is off the screen where its frame is (`in_a_frame_left_off_screen`, 18660), and a box right of a window that did not scroll sideways stays off whatever scrolled (`right_of_the_window`, 18539).

    So is one that the page's own handlers moved out of such a box as it took the focus (`carriedAway`, cdp.py `LISTENER`; A11-931, 18633): the trees are read too late to show where it was then."""
    if event.get('carriedAway'): return True
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    if before is None: return False
    if event.get('shown') is False and node_of(before, node['uid']) is None:      # an element that arrived, and was not shown as it took the focus (A11-982, 18108)
        return shut_in(node) if after is None else arrived_off_screen(trees, after, node['uid'], event['t'])
    if after is None: return shut_in(node_of(before, node['uid']))      # no tree after the move (a click that ended the test): only a shut box is told without one (A11-791)
    was, now = node_of(before, node['uid']), node_of(after, node['uid'])
    if was is None or now is None: return False
    if in_a_frame_left_off_screen(trees, before, after, node['uid'], event['t']): return True      # asked first: the document itself is always seen on the screen
    if seen_on_screen(trees, node['uid'], event['t'], after['t'], hidden=out_of_view): return False      # clipped in one tree and not in this one: it was shown
    if stays_clipped(was, now): return True
    if scrolls_into_view_in_its_frame(after, node['uid']) or seen_on_screen(trees, node['uid'], event['t'], after['t']): return False
    if not (was.get('state', {}).get('offscreen') and now.get('state', {}).get('offscreen')): return False
    return (is_point(was) and is_point(now)) or not view_moved(before, after) or stood_still(before, after, was, now) or right_of_the_window(before, after, was, now)


def is_off(node): return node is not None and bool(node.get('state', {}).get('offscreen'))


def arrived_off_screen(trees, after, uid, since):
    """Whether a node that arrived hidden is still hidden in the tree after the move: in a shut box, or off the screen where neither its frame's document nor any tree of the move brings it on."""
    arrived = node_of(after, uid)
    if shut_in(arrived): return True
    return is_off(arrived) and not scrolls_into_view_in_its_frame(after, uid) and not seen_on_screen(trees, uid, since, after['t'])


def in_a_frame_left_off_screen(trees, before, after, uid, since):
    """Whether the node is the document of a frame that was off the screen before the move and after it, and that no tree of the move shows."""
    frame = frame_of_document(after, uid)
    if frame is None or not (is_off(node_of(before, frame['uid'])) and is_off(frame)): return False
    return not seen_on_screen(trees, frame['uid'], since, after['t'])


def frame_of_document(snap, uid):
    """The frame element that holds the node, where the node is a frame's document and the frame is in the page itself, else None. The document's own box is in the frame's coordinates, and always on the screen: where the
    stop is in the page is the frame's to say (18660). A frame inside a frame has a box in the outer one's coordinates, which the page's window says nothing of."""
    node = node_of(snap, uid)
    if node is None or node['role'] != 'rootWebArea': return None
    holder = {child: n for n in snap['nodes'] for child in n.get('childrenIx', ())}
    frame = above = holder.get(node['ix'])
    if frame is None or frame['role'] != 'iframe': return None
    while (above := holder.get(above['ix'])) is not None:
        if above['role'] == 'iframe': return None
    return frame


def scrolls_into_view_in_its_frame(snap, uid):
    """Whether the node is in a frame that is itself on the screen, at a place a scroll of the frame's document reaches: the browser scrolls that document to a focused element. A frame node's box and `offscreen` cannot say
    so, since its box is in the frame document's own coordinates, as at its top, and is set against the page's viewport (A11-909). A frame inside a frame is asked the same of its place in the outer one, and the outermost
    frame, which is in the page, is on the screen or not as the tree says. Above or left of a document no scroll reaches. The frame's document itself is not asked: it is where the frame is. A frame that cannot scroll, and a
    box fixed in one, are taken as reached."""
    holder = {child: n for n in snap['nodes'] for child in n.get('childrenIx', ())}

    def frame_of(node):
        above = holder.get(node['ix'])
        while above is not None and above['role'] != 'iframe': above = holder.get(above['ix'])
        return above

    node = node_of(snap, uid)
    if node is None or node['role'] == 'rootWebArea' or frame_of(node) is None or is_point(node): return False      # NVDA says `off screen` of a box of no size there, as a link with nothing in it has
    while (frame := frame_of(node)) is not None:
        box = node.get('location')
        if box is None or box['left'] + box['width'] <= 0 or box['top'] + box['height'] <= 0: return False
        node = frame
    return not node.get('state', {}).get('offscreen')


def seen_on_screen(trees, uid, since, until, hidden=is_off):
    """Whether a tree read after the focus move (`since`: its read ended no earlier) and dated before the tree taken as after it (`until`) has the node on the screen: one that `hidden` is false of (`is_off`; `out_of_view` where a box clipping it away counts too). The browser brought it there, and the keys the test pressed next scrolled the
    page on: where they scrolled it back to where it was before the move, the two trees look like a page that did not scroll (A11-889)."""
    between = (node_of(snap, uid) for snap in trees if snap['t'] < until and snap['t'] + snap.get('ms', 0) >= since)
    return any(node is not None and not hidden(node) for node in between)


def shut_in(node):
    """Whether a shut box (of no width or height) clips `node` away in the tree it is read from: whatever the browser scrolls, that box shows nothing of it (`stays_clipped` asks the same of two trees; A11-791 has one)."""
    return node is not None and node.get('clippedBy') is not None and bool(node.get('clippedShut'))


def came_on_screen(before, after):
    """Whether a node that both trees have is off the screen in the first and on it in the second: on a page that was not scrolled, something the page itself drew (a skip link shown as it takes the focus, a box that finished moving) and not a header that
    closed (18160, A11-781: the nodes that left the screen are not this)."""
    was = {n['uid']: bool(n.get('state', {}).get('offscreen')) for n in before['nodes']}
    return any(was.get(n['uid']) and not n.get('state', {}).get('offscreen') for n in after['nodes'])


def stood_still(before, after, was, now):
    """Whether the page was scrolled to the same place in both trees (each carries a viewport: a recording with none says nothing of it, and is not "the same view") and the node's box did not move: the page did not scroll, so whatever
    other nodes did between the trees (a header that collapsed, a notice that closed) did not bring this one onto the screen (A11-781)."""
    if not (before.get('viewport') and after.get('viewport')): return False
    return same_view(before, after) and was.get('location') is not None and was.get('location') == now.get('location') and not came_on_screen(before, after)


def right_of_the_window(before, after, was, now):
    """Whether the node's box lies past the right edge of the window in both trees, where it was, and the window was not scrolled sideways: a scroll up or down cannot have brought it in (18539: a button past the right
    edge of a page that scrolled back to its walk's start). Not so left of the window or above the page: that is where a skip link waits to be moved in by a style on focus (18160, 18663)."""
    views = before.get('viewport'), after.get('viewport')
    box, earlier = now.get('location'), was.get('location')
    if not (views[0] and views[1] and box and earlier) or views[0].get('pageX') != views[1].get('pageX') or box['left'] != earlier['left']: return False
    return box['width'] > 0 and box['left'] >= views[1].get('pageX', 0) + views[1].get('clientWidth', float('inf'))


def is_point(node):
    """Whether the node's box has neither width nor height (a visually hidden button of 0x0): no scroll brings it onto the screen, and the browser says `off screen` of it still after one (A11-740). An inline element
    that is a point round boxes of its own is not one (`axtree.Dom.screen_box`)."""
    box = node.get('location') or {}
    return box.get('width') == 0 and box.get('height') == 0 and not node.get('boxFromContents')


def focus_geometry(trees, node, event, stays):
    """What the two trees `stays_off_screen` reads hold of where `node` is, and what it decided from them: a diagnostic of agreement mode, for the table of units (A11-645). NVDA is told nothing of it. `after` is None
    where no tree had been read `SCROLL_SETTLED_MS` after the move when it was told, as for an element that was on the screen (`waits_for_scroll`); `staysOffScreen` is then True only for a node a shut box clips (`shut_in`, A11-791), told from the one tree."""
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    return {'before': geometry_in(before, node['uid']), 'after': geometry_in(after, node['uid']), 'staysOffScreen': stays}


def geometry_in(snap, uid):
    """The box of node `uid` in one tree, with the viewport the tree was converted with; None where there is no tree, or the node is not in it."""
    node = None if snap is None else node_of(snap, uid)
    if node is None: return None
    viewport = snap.get('viewport')      # a tree recorded before A11-645 has none
    return {'location': node.get('location'), 'offscreen': bool(node.get('state', {}).get('offscreen')), 'clippedBy': node.get('clippedBy'), 'clippedShut': node.get('clippedShut'),
            'viewport': {key: viewport.get(key) for key in ('pageX', 'pageY', 'clientWidth', 'clientHeight')} if viewport else None, 'treeAt': snap['t']}


def node_of_element(snap, event):
    """The node of the very DOM element the browser says took the focus (`backendNodeId`, cdp.py `Resolution`), where the tree holds it (the DevTools source: `backendId`)."""
    backend = event.get('backendNodeId')
    return None if backend is None else next((n for n in snap['nodes'] if n.get('backendId') == backend), None)


def match_focus(snap, event, last_resort=True):
    """The node of the tree the page's `focusin` is about. In the order of how exactly each says it:
    1. the DOM node the browser says took the focus (`node_of_element`);
    2. an element of that tag (and id) whose name is the one the browser computed for it (`axName`): only in a tree that holds no DOM node (the recordings the extension made have none), and its name is Chromium's too. Where the browser named the DOM node and the tree has DOM nodes but not that one, there is no match: a namesake is another element;
    3. an element of that tag (and id) whose accessible name is one of the strings the page script could make it from: a guess, so only when `last_resort`, or when the browser could say nothing of the element.
    An element the browser leaves out of the accessibility tree (`axIgnored`) is in a tree under its DOM node or not at all, so it is never matched by a name.
    The node the tree itself has focused if several fit. None if the tree does not have it (yet)."""
    exact = node_of_element(snap, event)
    if exact is not None: return exact
    if 'axIgnored' in event: return None
    backend = event.get('backendNodeId')
    if backend is not None and any('backendId' in n for n in snap['nodes']): return None      # the browser named the DOM node and this tree has DOM nodes and not that one: an element of the same name is another element (A11-659)
    fits = [n for n in snap['nodes'] if n.get('htmlTag') == event['tag'] and (not event.get('id') or n.get('htmlId') == event['id'])]
    if event.get('axName') is not None:
        named = [n for n in fits if normal(n.get('name')) == normal(event['axName']) and (not event.get('axRole') or n['role'] == event['axRole'])]
        if named: return focused_of(snap, named)
        if not last_resort: return None      # the browser has named it and this tree does not have it yet: the next tree may
    names = {normal(n) for n in event.get('names', [])}
    if not names and event.get('pictured'):      # an element of pictures only (a logo link) is named by their `alt` words; where no node has them, it is guessed as one with no name
        drawn = [n for n in fits if squashed(n.get('name')) == squashed(event['pictured'])]
        if drawn: return focused_of(snap, drawn)
    guessed = [n for n in fits if normal(n.get('name')) in names or (not names and not normal(n.get('name')))]
    if not guessed:      # the tree puts a space where Chromium broke a line between two elements (a hidden span, a block), and the element's own text has none
        squashed_names = {squashed(n) for n in names}
        guessed = [n for n in fits if squashed(n.get('name')) in squashed_names]
    if guessed: return focused_of(snap, guessed)
    return focused_of(snap, fits) if event.get('role') and fits else None      # an element with a role of its own: of that tag, whatever it is called


def trees_since(trees, t):
    """Of trees in the order they were read, the one in force at `t` (the newest that had been read by then: a tree is dated when its read began) and every one after it."""
    in_force = next((i for i in reversed(range(len(trees))) if trees[i]['t'] + trees[i].get('ms', 0) <= t), 0)
    return trees[in_force:]


def tree_in_force(trees, t):
    """The newest of the trees whose read had ended by `t`, or None."""
    return next((snap for snap in reversed(trees) if snap['t'] + snap.get('ms', 0) <= t), None)


def acts_on_the_focus(event):
    """A key the test sends to the browser's focus whatever NVDA's caret is: a printable key, Enter or Space. Tab, Escape, the arrows and a modifier alone do not."""
    key = event.get('key') or ''
    return not (event.get('ctrl') or event.get('alt') or event.get('meta')) and (len(key) == 1 or key == 'Enter')


def of_another_document(event, snap):
    """Whether the page script says the event is of one document and the tree says it is of another: it takes both to say it, and where either is silent the event is taken to be of the tree's."""
    return event.get('doc') is not None and snap.get('doc') is not None and event['doc'] != snap['doc']


def held_before(page, event):
    """The newest earlier tree of the page's document that has the very DOM node of `event`'s element, and its node; (None, None) without one. By the DOM node only: an element of the same name under another
    node is another element (the Close of the dialog before). And no further back than the tree in force when the focus moved: one before that shows a page the move never happened in. Where no tree was in force
    it looks in all of them: what it finds says the element was there and has gone, and does not answer (`answer_focus`)."""
    for snap in reversed(trees_since(page.trees, event['t'])):
        node = None if snap is page.last else node_of_element(snap, event)
        if node is not None: return snap, node
    return None, None


TYPING_KEPT = 64      # of the keys and focus moves of a page, the newest (`note_typed`): what a focus move that still waits is answered against is a few seconds old at most


def note_typed(typed, event):
    """Keep, of a page's events, the time (and document) of each printable key typed into an editable field (what `on_key` echoes) and of each focus move, in `typed` under the page: `typed_after` reads which key came right after a focus move."""
    kind = 'focus' if event.get('e') == 'focusin' else 'key' if is_typing(event) else None
    if kind is None or not is_time(event.get('t')): return
    line = typed.setdefault(event.get('page'), [])
    line.append((event['t'], kind, event.get('doc')))
    del line[:-TYPING_KEPT]


def is_typing(event):
    return event.get('e') == 'keydown' and not (event.get('ctrl') or event.get('alt') or event.get('meta')) and len(event.get('key') or '') == 1 and bool((event.get('at') or {}).get('editable'))


def typed_after(typed, event):
    """The time of the key the test typed into the field `event` moved the focus to, or None: the first thing the page's events show after the move is a printable key of the same document, and not another focus move (the element then lost the focus before any key)."""
    after = sorted((entry for entry in typed.get(event.get('page'), ()) if entry[0] > event['t']), key=lambda entry: entry[0])
    if not after or after[0][1] != 'key': return None
    doc = after[0][2]
    return after[0][0] if doc is None or event.get('doc') is None or doc == event['doc'] else None


def before_typing(trees, snap, node, event, typed_at):
    """(the tree and the node that tell a focus move that a printable key followed). `snap` is the tree that would answer. Where its read ended after the first key (`typed_at`) it shows the field with what was typed into it (the worker reads
    a field's words before it types, and a test types 7 to 79 ms after the focus, while a tree takes 130 to 300 ms to read), and what the page made of that (`invalid entry`): the answer is the newest tree whose read ended by the key
    and that has the very DOM node of the element, with the whole node from it. No further back than the tree in force at the move (`held_before`); with none, `snap` and `node` as they were (A11-791). An answer from an
    earlier tree is told without a placeholder the page removed at the focus (`without_removed_placeholder`)."""
    if typed_at is None or snap['t'] + snap.get('ms', 0) <= typed_at: return snap, node
    for earlier in reversed(trees_since(trees, event['t'])):
        if earlier['t'] + earlier.get('ms', 0) > typed_at: continue
        found = node_of_element(earlier, event)
        if found is not None: return without_removed_placeholder(earlier, found, event)
    return snap, node


def without_removed_placeholder(snap, node, event):
    """(the tree and the node that tell a focus move) without the `placeholder` that the page took away as the element got the focus (18515, A11-956): NVDA says none, and a tree read before the focus still has it. The
    evidence is the browser's part of the tree at the move (the event's `focusTree`): it holds the very DOM node, with its attributes read (`htmlTag`), an empty value (so it was read before anything was typed) and no
    placeholder. A field named by its placeholder keeps it."""
    if not node.get('placeholder') or node.get('nameFrom') == 'placeholder': return snap, node
    at_focus = node_of_element(event.get('focusTree') or {'nodes': []}, event)
    if at_focus is None or 'htmlTag' not in at_focus or at_focus.get('value') != '' or at_focus.get('placeholder'): return snap, node
    return with_node_told(snap, node, {key: value for key, value in node.items() if key != 'placeholder'})


def with_node_told(snap, node, told):
    """(a copy of `snap` with `told` in the place of `node`, `told`): the tree the predictor keeps is left as it was read."""
    return dict(snap, nodes=[told if other is node else other for other in snap['nodes']]), told


def not_yet_shut(trees, snap, node, event):
    """(the tree and the node that tell a focus move) without the `disabled` that the element took after the focus. A move to an element that was off the screen waits for a tree of the scrolled page (`waits_for_scroll`), and by
    that read the page may have shut the button the focus is on (a carousel that reached its last slide, A11-866): NVDA said what the button was when it took the focus. An element that was on the screen is told from `snap`, which
    shows what the page's own focus handler did to it."""
    if node.get('restriction') != 'disabled' or event.get('backendNodeId') is None: return snap, node
    before = tree_in_force(trees, event['t'])
    was = None if before is None else node_of(before, node['uid'])
    if was is None or was.get('restriction') == 'disabled' or not out_of_view(was): return snap, node
    return with_node_told(snap, node, {key: value for key, value in node.items() if key != 'restriction'})


def of_kind(snap, tag, role): return sum(n.get('htmlTag') == tag and n.get('role') == role for n in snap['nodes'])


def set_as_at_focus(trees, snap, node, event):
    """(the tree and the node that tell a focus move) with the position and size the element's set had as it took the focus, where the set grew after: a page that loads more as the focus scrolls it has added by the time
    of the read what was not there when NVDA spoke (A11-991). It grew after the focus where the tree in force at the move holds as many elements of the element's kind as the page counted at the focus (`ofKind`, cdp.py
    `LISTENER`) and `snap` holds more by at least what the set grew. A set the page filled before the focus, or in its own `focus` handlers, is told as `snap` has it, and so is every move of a recording without the count."""
    count = event.get('ofKind')
    before = None if count is None else tree_in_force(trees, event['t'])
    was = None if before is None else node_of(before, node['uid'])
    if was is None or not 0 < (was.get('setSize') or 0) < (node.get('setSize') or 0): return snap, node
    kind = node.get('htmlTag'), node['role']
    if of_kind(before, *kind) != count or of_kind(snap, *kind) - count < node['setSize'] - was['setSize']: return snap, node
    told = dict(node, posInSet=was.get('posInSet'), setSize=was['setSize'])
    snap, node = with_node_told(snap, node, told)
    return with_holders_sized(snap, before, node, was['setSize']), node


def with_holders_sized(snap, before, item, size):
    """`snap` with each ancestor of `item` that had `size` in `before` and has more now sized as it was: NVDA says a set's size as the focus goes into it."""
    parents = {child: n for n in snap['nodes'] for child in n.get('childrenIx', ())}
    holder = parents.get(item['ix'])
    while holder is not None:
        was = node_of(before, holder['uid'])
        if was is not None and was.get('setSize') == size < (holder.get('setSize') or 0): snap, _ = with_node_told(snap, holder, dict(holder, setSize=size))
        holder = parents.get(holder['ix'])
    return snap


def focused_within(event):
    """`event`, told of the element inside its element that the browser says has the focus. The page script is told only the host of a closed shadow root (cdp.py); NVDA is told the element by the browser itself. An element that
    can take the focus is left as it is: it is what has it, or what names the descendant that does (`aria-activedescendant`)."""
    backend = event.get('backendNodeId')
    nodes = (event.get('focusTree') or {}).get('nodes') or []
    element = None if backend is None else next((n for n in nodes if n.get('backendId') == backend), None)
    if element is None or element.get('state', {}).get('focusable'): return event
    by_ix = {n['ix']: n for n in nodes}
    below = list(element.get('childrenIx', []))
    while below:
        node = by_ix[below.pop()]
        if node.get('state', {}).get('focused') and node.get('backendId') is not None:
            return dict(event, backendNodeId=node['backendId'], tag=node.get('htmlTag') or event.get('tag'), id=node.get('htmlId'), axName=node.get('name', ''), axRole=node['role'])
        below.extend(node.get('childrenIx', []))
    return event


def grafted_focus(page, event):
    """(the tree in force at the move with the event's `focusTree` placed in it, the element's node there), or (None, None): where the event carries none, where no tree was in force (a tree read after the move never answers it: A11-597's Decisions), or where
    no ancestor of the element is in that tree."""
    before = trees_around(page.trees, event['t'])[0]
    grafted = None if before is None else focus_tree.graft(before, event)
    node = None if grafted is None else node_of_element(grafted, event)
    return (grafted, node) if node is not None else (None, None)


def focused_of(snap, fits):
    """Of several nodes that fit, the one the tree itself has focused, else the first in tree order."""
    return next((n for n in fits if n['ix'] == snap['focusIx']), fits[0])


def boot_nvda():
    """NVDA and its stand-ins, and the emulator's modules that drive it; takes seconds. One to a process: the runtime's, and its sweeper's (sweeper.py)."""
    import boot
    boot.FAKE_APP_MODULE.__dict__.setdefault('_browseModeRememberedCaretPositions', {})      # what a buffer asks the app module for when a document first has the focus
    import driver, live, livepage, sweep
    return types.SimpleNamespace(boot=boot, driver=driver, live=live, livepage=livepage, sweep=sweep)


def focus_facts(e):
    """What a `lost` record says of a focus move beyond its cause: `resolution`, how the runtime's question to the browser ended (`cdp.py` `Resolution`; `none` for an event recorded without one, such as the extension's), and `element`, `{tag, id, name}` of the element the page script named: the name is the browser's own (`axName`) where it gave one, else the page script's first, cut to 80 characters."""
    name = e.get('axName') or (e.get('names') or [''])[0] or ''
    return {'resolution': e.get('resolution') or 'none', 'element': {'tag': e.get('tag'), 'id': e.get('id') or None, 'name': name[:80]}}


class Predictor:
    def __init__(self, emit, sweeps=True, report_focus=False, sweep_with=None):
        """`sweep_with` is a `Sweeper` (sweeper.py), which sweeps in a process of its own; without one a sweep is made here, where nothing else is waiting for Python's lock (replay.py)."""
        nvda = self.nvda = boot_nvda()
        self.boot, self.driver, self.live, self.livepage, self.sweep = nvda.boot, nvda.driver, nvda.live, nvda.livepage, nvda.sweep
        self.arrived = None; self.sweeper = sweep_with; self.sweeping = {}; self.sweeper_lost = False      # `sweeping`: the walks that are with the sweeper, by the number each was sent under
        self.emit_record = emit; self.records = []; self.pages = {}; self.doc = None; self.doc_page = None; self.closed = set(); self.sweeps = sweeps; self.events = []; self.moves_heard = collections.deque(maxlen=64); self.modal_reports = {}; self.key_times = {}; self.typed = {}; self.unfound = []      # `typed`: the times of the printable keys the test typed into a field, for each page (`note_typed`); `moves_heard`: the last keys and focus moves, as they arrived (`tabbed_to`); `modal_reports`: by page, its last `ModalReport`; `key_times`: by page (None in a recording of before), when each key was pressed, a modifier alone being none (`dialog_read_from`); `unfound`: focus moves given up on, each with its cause, until they are reported
        self.heard = {}; self.refused_events = set(); self.page_time = None; self.report_focus = report_focus; self.pending_sweeps = []; self.sweep_count = 0; self.skipped_sweeps = 0
        self.stats = {'snapshots': 0, 'speechMs': 0.0, 'sweeps': [], 'keys': 0, 'focusEvents': 0, 'unresolvedFocus': 0, 'earlierTreeFocus': 0, 'lostEvents': 0, 'failedSweeps': 0, 'drawnUnread': 0, 'untoldTabs': 0}

    # ---- output
    def emit(self, record):
        self.records.append(record); self.emit_record(record)

    def spoken_since(self, start, placeholder=None):
        """The utterances NVDA made since `start`: each speech sequence, its strings joined as Guidepup logs them."""
        return [p for p in (phrase(seq, placeholder) for seq in self.driver.SPY.sequences[start:]) if p]

    def speak(self, cause, t, page, node, action, report=False, tree_at=None, diagnostics=None, stop_if_silent=False, placeholder=None):
        """Run `action` (something NVDA does) and record what it said. With `report`, and the runtime started to measure agreement, also what NVDA says when asked to repeat the focus (NVDA+Tab),
        which is the phrase the fleet's focus probe records for a Tab (screenreader-worker `reportFocusedControl`). `tree_at` is the time of the tree it was said from, where that was not the newest of its page.
        `diagnostics` are further fields of the record, which nothing that is said reads. `stop_if_silent`: a move NVDA says nothing on is still a stop of the walk where NVDA+Tab has words for it (`repeatFocus`), and is recorded with none said."""
        start = len(self.driver.SPY.sequences); t0 = time.perf_counter()
        action(); self.driver._flush()
        ms = (time.perf_counter() - t0) * 1000; self.stats['speechMs'] += ms
        utterances = self.spoken_since(start, placeholder)
        repeated = self.repeat_focus(placeholder) if report and self.report_focus else None
        if not utterances and not (stop_if_silent and repeated): return None
        text = utterances[0] if len(utterances) == 1 else ' | '.join(utterances)
        import shapes
        record = {'kind': 'speech', 'cause': cause, 't': t, 'page': page.uid, 'url': page.url, 'text': text, 'utterances': utterances,
                  'shape': list(shapes.shape_of(utterances[0])) if utterances else [], 'node': node, 'ms': round(ms, 1), **({'repeatFocus': repeated, 'repeatFocusShape': list(shapes.shape_of(repeated))} if repeated is not None else {}),
                  **({} if tree_at is None else {'treeAt': tree_at}), **(diagnostics or {})}
        self.emit(record)
        return record

    def repeat_focus(self, placeholder=None):
        """NVDA+Tab on the focus, as the worker presses it; what it said is not part of the run's speech."""
        start = len(self.driver.SPY.sequences)
        self.driver.press(self.doc.b, 'nvda+tab'); self.driver._flush()
        phrases = self.spoken_since(start, placeholder)
        del self.driver.SPY.sequences[start:]
        return phrases[-1] if phrases else ''

    # ---- documents
    def muted(self, action):
        """Run something NVDA would say and discard what it said: the state of a buffer that is being built again must be what it was, and nobody is to hear it."""
        start = len(self.driver.SPY.sequences)
        action(); self.driver._flush()
        del self.driver.SPY.sequences[start:]

    def document_for(self, page, snap, at_root=False):
        """The NVDA document for this page's snapshot: the one in use when it is the same page, else a new one, built without a sound, with the focus where the page last had it
        (the document itself for a page that has just loaded)."""
        if self.doc is not None and self.doc_page == page.uid:
            self.read_from(snap)
            return self.doc
        self.doc = self.live.LiveDoc(session=SnapshotSession(snap)); self.doc_page = page.uid
        self.doc.b._initialScrollObj = None
        f = (by_uid(snap).get(page.focus_uid) if page.focus_uid is not None else None) or focus_node(snap)
        if not at_root and f is not None and f['role'] != 'rootWebArea':
            self.muted(lambda: (self.doc.set_focus(self.doc.obj(f['ix'])), self.doc.b.event_gainFocus(self.doc.obj(f['ix']), lambda: None)))      # focus mode if the focus is in a field, as NVDA decides on the event
        return self.doc

    def read_from(self, snap):
        """Have the document in use read this tree of its page."""
        self.doc.s.snap = snap
        self.doc.b._emuUrl = address_of(snap)      # the document's address is the one it has now: a page that changes it without a load (pushState) makes other links "same page" (browseMode.py:2192-2200, gecko_ia2.py:605; Chromium: ax_platform_node_win.cc:8389-8393)

    def node_info(self, node):
        return {'role': node['role'], 'name': None if node.get('unnamedImage') else node.get('name'), 'uid': node['uid']} if node else None      # (flags.py reads a name as the page's)

    def hear(self, page, t, url, kind=None):
        """What each page has given the predictor, counted as it arrives and kept outside `self.pages` (`restart` drops those): the `keydown` and `focusin` events of a page, with the time of the first event or tree it gave (A11-807).
        A page whose script is deaf gives trees and no events, which no count of what was told can show, since nothing was told: the middleware sets these against the keys the test pressed (`silence.ts`)."""
        if not isinstance(page, int) or isinstance(page, bool): return      # a recording of before names no page
        entry = self.heard.setdefault(page, {'page': page, 't': None, 'url': None, 'keys': 0, 'focusMoves': 0})
        if is_time(t) and (entry['t'] is None or t < entry['t']): entry['t'] = t
        if url and (entry['url'] is None or entry['t'] == t): entry['url'] = url      # the address of the earliest time, and never an empty one over a good one
        if kind == 'keydown': entry['keys'] += 1
        elif kind == 'focusin': entry['focusMoves'] += 1

    def on_snapshot(self, snap, arrived=None):
        """`arrived` is when the runtime got the tree (seconds, the clock `settle_states` is given): what the page's quiet is judged by, however long after that the tree is handled (A11-959)."""
        self.arrived = arrived
        self.stats['snapshots'] += 1
        self.hear(snap.get('page'), snap.get('t'), snap.get('url'))
        known = self.pages.get(snap['page'])
        if known is not None: self.settle_before(known, arrived, snap.get('ms', 0))
        if known is not None and known.last is not None:      # both before `index_children`, whose lookups are of the node objects
            if known.root_uid == snap['nodes'][0]['uid']: keep_read_actions(known.last, snap)      # another document is another buffer
            share_nodes(known.last, snap)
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
            page.alerts = set(); page.frames = {0}; page.alerts_read_to = 0
            self.end_state(page, 'document')
            self.tell_dialogs(page)
            if self.doc_page == page.uid: self.doc = None; self.doc_page = None
            page.root_uid = root['uid']; page.spoke_load = False; page.focus_uid = None; page.focus_name = None; page.focus_sampled = None; page.observed = set(); page.last = None; page.trees = []; page.first_read_end = None; page.held = []; page.tab_target = None; page.stepped_over = None; page.nvda_focus = None; page.tab_at = page.tab_stop = None; page.reports_focus = False; page.heard_doc = None; page.focus_unknown = False; page.sweep_wanted = None; page.quiet = None; page.late_sweeps = 0; page.low = None; page.passed = None; page.at_top = None; page.scrolled_at = None
            page.keys_since = t if replaced else 0; page.modal_dialogs = set()
            if len(snap['nodes']) > 1: self.emit({'kind': 'observe', 'what': 'navigation', 't': t, 'page': page.uid, 'url': snap['url'], 'node': None, 'text': snap['url']})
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
        if loaded:
            page.trees.append(snap)
            if page.silent_tab and page.silent_tab['tree'] is None and snap['t'] >= page.silent_tab['t']: page.silent_tab['tree'] = snap
            if page.first_read_end is None: page.first_read_end = snap['t'] + snap.get('ms', 0)
        keyed = loaded and read_for_a_key(snap)      # the test pressed a key
        if keyed:
            self.sweep_at_rest(page, before)
            page.quiet = None      # a page that went quiet is not opened again by what the test does to it
        if loaded and not keyed: self.keep_scrolled_trees(page, snap)
        if loaded and not keyed and page.quiet and not left_by_a_scroll(page.quiet, snap): page.quiet = page.quiet._replace(rested=snap)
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
            elif (focus_node(snap) or {}).get('uid') == page.focus_uid: self.speak('state', t, page, self.node_info(focus_node(snap)), lambda: self.doc.settle(acted=True))
            self.alert_the_new(page, page.last, t)      # `page.last`: the tree as it names the focus (`name_the_focus`)
        self.drop_trees(page, t)

    def name_the_focus(self, page):
        """The page's newest tree as it names the node that has the focus (`named_while_focused`): the one the document is read from, and the one a later move is answered from."""
        named = None if page.focus_name is None else named_while_focused(page.last, page.focus_uid, page.focus_name)
        if named is None or named is page.last: return
        page.trees = [named if snap is page.last else snap for snap in page.trees]
        page.last = named
        self.read_from(named)

    def drop_trees(self, page, now_ms):
        """Keep of the page's trees those a focus move may still be answered from: one that waits, or one that has not been told yet."""
        waiting = [e['t'] for e in self.events if e['e'] == 'focusin' and self.page_of(e) is page]      # one of an address the page has left has had its answer from these trees
        page.trees = trees_since(page.trees, min([now_ms - LATE_FOCUS_MS, *waiting]))[-KEPT_TREES:]

    def sampled_focus(self, page, snap, t, final=False):
        f = focus_node(snap)
        if page.nvda_focus is not None:
            if f is snap['nodes'][0]: return      # the browser's focus is still on the document: NVDA's stays where its Tab put it
            page.nvda_focus = None
        if f is not None and f['uid'] != page.focus_uid:
            page.silent_tab = None      # the tree's own focus moved: the move answers for the Tab
            if not final and self.hold_first_focus(page, snap, t): return
            held, page.held = page.held, []
            told = None
            for held_snap, held_t in [*held, (snap, t)]:      # each focus the trees showed while it was held, in order, as it would have been told one by one
                node = focus_node(held_snap)
                if node is not None and node['uid'] != page.focus_uid: told = self.move_focus(page, held_snap, node, held_t)
            page.focus_sampled = 'told' if told else 'silent'
        else:
            page.held = []      # the focus is back where it was: what was held is not the focus any more
            self.speak('state', t, page, self.node_info(f), lambda: self.doc.settle(acted=True))

    def hold_first_focus(self, page, snap, t):
        """Whether the tree's focus is the document's first, and is held back for the page's own `focusin`: a tree read for a mutation can come before the page's `focusin` and its Tab, and telling the skip link at once leaves
        NVDA's override (`tab_from_the_caret`) nothing to act on (A11-797). Where no event comes it is told, with the foci of the trees after it, at the first tree SETTLE_MS after the first that held it, or at the end."""
        if page.focus_uid != page.root_uid: return False
        if not page.held or focus_node(page.held[-1][0])['uid'] != focus_node(snap)['uid']: page.held.append((snap, t))
        return t - page.held[0][1] < SETTLE_MS

    def tell_held_focus(self, page, now_ms=None):
        """The focus that was held back for an event that did not come (`hold_first_focus`), told with the newest tree: at the end of a run, or once SETTLE_MS have passed with the page quiet."""
        if not page.held or page.last is None or page.reports_focus: return
        if now_ms is None or now_ms - page.held[0][1] >= SETTLE_MS: self.sampled_focus(page, page.last, page.held[-1][1], final=True)

    def move_focus(self, page, snap, node, t, in_dialog=False, event=None, diagnostics=None, judged_at=None):
        """NVDA's own event_gainFocus for `node`, as the focus of `snap`: the newest tree of the page, or an earlier one that still has the element. `event` is the page's `focusin` that told of the move, where it did:
        what it says of the element once it had the focus (its name, and whether the browser could scroll it to) is what a tree read before the move does not."""
        self.document_for(page, page.last)      # a sweep may have used the buffer: the one made anew is of the page as it is now
        name = named_on_focus(snap, node, event) if event is not None or judged_at is None else named_when_overridden(snap, node)
        if event is not None and event.get('drawn', '') is None: self.stats['drawnUnread'] += 1      # the listener could not look: the move is told over the tree as it was read
        judged = event or judged_at      # `judged_at`: the time of the browser's own focus move, for a node NVDA's Tab focused that the browser's focus never reached: it has no `focusin` of its own, and the trees around that time say whether the browser could have scrolled to it
        offscreen = judged is not None and stays_off_screen(page.trees, node, judged)
        geometry = {'diagnostics': {'focusGeometry': focus_geometry(page.trees, node, event, offscreen)}} if self.report_focus and event is not None else {}
        if diagnostics and self.report_focus: geometry = {'diagnostics': {**geometry.get('diagnostics', {}), **diagnostics}}
        tree_at = None if snap is page.last else snap['t']
        if judged is not None: snap, node = not_yet_shut(page.trees, snap, node, judged)
        if event is not None: snap, node = set_as_at_focus(page.trees, snap, node, event)
        focused = focused_on(snap, node, name=name, offscreen=offscreen, described=described_on_focus(node, event), shown=shown_on_focus(event))
        if event is not None and tabbed_to([h for h in self.moves_heard if h.get('page') == event.get('page')], event['t']): focused = with_number_selected(focused, node['uid'])
        focused = with_tab_selected(focused, node['uid'])
        self.read_from(redrawn(focused, node_of(focused, node['uid']), drawn_on_focus(snap, node, event)))
        if name is not None: node = dict(node, name=name)
        silent_is_a_stop = event is not None and (bool(event.get('frame')) or node['role'] in PASSED_OVER_IN_BROWSE_MODE)      # a frame's document (A11-627) or a focused article (A11-960): a stop NVDA says nothing on
        told = self.speak('focus', t, page, dict(self.node_info(node), inDialog=in_dialog), lambda: (self.doc.refresh(), self.doc.gain_focus()), report=True, tree_at=tree_at, **placeholder_to_keep(node), **({'stop_if_silent': True} if silent_is_a_stop else {}), **geometry)
        self.read_from(page.last)
        page.focus_uid, page.focus_name, page.focus_unknown = node['uid'], name, False
        if told is not None: page.tab_stop = self.stop_the_page_may_drop(page, told, event)
        return told

    def alert_the_new(self, page, snap, t):
        """NVDA's own `event_alert` for each alert that is new to this tree of the page: one added, one shown, or a node that has become one, which is when Chromium raises EVENT_SYSTEM_ALERT
        (`AXEventGenerator`: `OnAtomicUpdateFinished`, `OnIgnoredChanged`, `OnRoleChanged`), and not when text is put into an alert the tree held. An alert of a frame the last tree did not hold is not new
        to the frame's own tree (a frame is read while it has the focus)."""
        found = alerts_of(snap)
        new = [node for key, node in found.items() if key not in page.alerts and node['uid'] // frame_tree.FRAME_BASE in page.frames]
        page.alerts = set(found); page.frames = frames_of(snap)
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
            else: self.speak('alert', e['t'], page, None, lambda: self.speak_live(e['text'], 'assertive'))

    def load_speech(self, doc):
        """The document has loaded and has the focus: NVDA's treeInterceptor_gainFocus for the first time (browseMode.py:1639-1700), with the fleet's autoSayAllOnPageLoad off."""
        doc.b._hadFirstGainFocus = False
        doc.b.event_treeInterceptor_gainFocus()

    def speak_live(self, text, politeness):
        import speech
        from speech.priorities import Spri
        speech.speakText(text, priority=Spri.NEXT if politeness == 'assertive' else Spri.NORMAL)      # NVDAHelper/__init__.py:268-300

    # ---- what the page itself reports: the focus and the keys (cdp.py)
    def on_page_event(self, event, arrived=None):
        """A trusted `focusin` or `keydown` from a page. It waits for the first tree at or after its time: the tree is what NVDA's answer is made from.
        `closed` is the runtime's own (cdp.py): the page is gone, and is let go at an idle moment (`release_closed`)."""
        if event.get('e') == 'closed': return self.closed.add(event.get('page'))
        if event.get('frame') and not self.report_focus: return      # the document of a frame that took the focus itself (cdp.py): NVDA says nothing as it gets there, and only the agreement measure's NVDA+Tab has words for it
        self.hear(event.get('page'), event.get('t'), event.get('pageUrl') or event.get('url'), event.get('e'))
        if not is_time(event.get('t')): return self.refuse_event(event)      # one event of a time that cannot be ordered would break every sort of `self.events` after it (A11-619): it never enters the list
        self.note_page_time(event['t'])
        if event.get('e') == 'alert': return self.note_alert(event)
        if event.get('e') == 'observe': self.note_modal(event)
        self.events.append(event); self.events.sort(key=lambda e: e['t'])
        note_typed(self.typed, event)
        if event['e'] in ('focusin', 'keydown'): self.moves_heard.append(event)
        if event['e'] == 'keydown' and event.get('key') not in MODIFIER_KEYS: self.key_times.setdefault(event.get('page'), []).append(event['t'])
        if event['e'] == 'keydown':      # the test has begun to act on the page: what it draws from here may be of the test's own making, and is not the page as it loaded (A11-609)
            page = self.page_of(event)
            if page:      # told before the key's own tree is read
                self.settle_before(page, arrived, key_at=event['t'])
                before = tree_before_the_key(page, event)
                if before is not None: self.sweep_at_rest(page, before)
                page.quiet = None

    def note_modal(self, event):
        """Noted as the report arrives, and not as it is answered: a tree read after it must already be judged by it. A frame's report has no `shared`."""
        shared = event.get('shared')
        if shared: self.modal_reports[event.get('page')] = ModalReport(any(d.get('modal') and d.get('focusInside') for d in shared.get('open') or ()), event.get('t'))

    def forget_modal(self, number, t):
        """Drops a report of a document that is replaced, one dated by its last tree's time `t`: the new document's own can come ahead of its first tree."""
        told = self.modal_reports.get(number, NO_MODAL_REPORT).t
        if told is not None and told <= t: del self.modal_reports[number]

    def note_alert(self, event):
        """An alert the page script saw appear: kept until a tree shows it (`alert_the_new`), and said from these words where none does (`say_unseen_alerts`)."""
        page = self.pages.get(event.get('page'))
        if page and event['t'] > page.alerts_read_to: page.unseen_alerts.append(event)

    def note_page_time(self, t):
        """The latest time the pages have given the predictor (a tree's, or an accepted event's), as the recording or the runtime dated it: what `refuse_event` dates its record by."""
        if is_time(t) and (self.page_time is None or t > self.page_time): self.page_time = t

    def refuse_event(self, event):
        """An event whose time is no number (cdp.py gives one a number before it comes here, so this is for a recording, or any other way in): not kept, and told once for each kind of event and address.
        The record is dated by the latest time the pages have given (`page_time`: a time the run was given, and never the replay's wall clock), so that a replay of the same recording tells the same time (A11-625); the wall clock only when nothing has been given yet."""
        key = (event.get('e'), event.get('pageUrl') or event.get('url'))
        if key in self.refused_events: return
        self.refused_events.add(key)
        t = self.page_time if self.page_time is not None else round(time.time() * 1000)
        self.emit({'kind': 'error', 't': t, 'where': 'page-event', 'message': f'a {key[0]} event of {key[1]} was dropped: its time is {type(event.get("t")).__name__} {event.get("t")!r}, and not a number'})

    def page_at(self, url, uid=None):
        pages = [p for p in self.pages.values() if p.spoke_load and p.last is not None and uid in (None, p.uid) and without_fragment(p.url) == without_fragment(url)]
        return max(pages, key=lambda p: p.last['t']) if pages else None

    def page_of(self, event):
        """The page an event happened on. cdp.py numbers it (`page`), so that the events of a page that was never read are not told to the next one at the same address, which is another test's; a recording of before says only the address."""
        return self.page_at(event.get('pageUrl'), event.get('page')) or self.page_at(event.get('url'), event.get('page'))

    def page_typed_on(self, event):
        """The page of a character typed at an address no tree of it was read at (a search box that writes each key into the address, and a test that ends before the next tree): the event's own page, where its document
        is the one that page's last key or focus move came from. Another document is another page, and an event that does not say its document is not guessed at. Asked only when the event is to wait no longer
        (`events_until`, `final`): until then a tree at the new address may still come, and what happened there is told against it."""
        page = self.pages.get(event.get('page'))
        if not page or not page.spoke_load or page.last is None or not is_typing(event) or event.get('doc') is None: return None
        return page if event['doc'] == page.heard_doc else None

    def page_left(self, event):
        """The page of a focus move that is told after the page has gone to another address (cdp.py held it while the tree there was read), where a tree the page keeps has the element's own node."""
        page = self.pages.get(event.get('page'))
        return page if page and event['e'] == 'focusin' and held_before(page, event)[1] is not None else None

    def events_until(self, t, final=False):
        """Answer the page's events that happened by `t` (all of them at the end), each against the newest tree of its page. A focus the tree does not have yet is tried again with the next tree."""
        waiting, stopped, behind = [], set(), set()      # `behind`: the pages with an event still waiting: a move is not told before what happened ahead of it
        for e in self.events:
            page = self.page_of(e) or self.page_left(e) or (self.page_typed_on(e) if final else None)
            needs_tree = e['e'] in ('focusin', 'keydown')
            unread = page is not None and needs_tree and not final and not tree_has_come(page, e, t, page.uid in behind)
            if page is None or unread or page.uid in stopped:
                if page is not None: behind.add(page.uid)
                waiting.append(e); continue      # what happens after a focus move that waits for the browser's scroll waits too: NVDA is told a page's events in the order they happened (a key typed after the Tab is typed into the field the Tab came to)
            told = self.answer(page, e, final)
            if told is SCROLLING or told is NEXT_MOVE: waiting.append(dict(e, counted=True, **({'awaited': True} if told is NEXT_MOVE else {}))); stopped.add(page.uid)
            elif not told: waiting.append(dict(e, tries=e.get('tries', 0) + 1))
        self.events = waiting

    def settle_events(self, now):
        """Answer the events that have waited SETTLE_MS for a tree, with the newest one of their page."""
        cutoff = now * 1000 - SETTLE_MS
        keep = [e for e in self.events if e['t'] >= cutoff]
        self.events = [e for e in self.events if e['t'] < cutoff]
        self.events_until(float('inf'), final=True)
        self.events += keep; self.events.sort(key=lambda e: e['t'])
        for page in self.pages.values(): self.tell_held_focus(page, now * 1000)
        for page in self.pages.values(): self.drop_trees(page, now * 1000)      # a page that has stopped changing holds on to none for ever
        self.release_closed(waiting={e.get('page') for e in keep})

    def release_closed(self, waiting):
        """Let go of each closed page that nothing more can be told of: none of its events still waits for a tree (`waiting`), and its last state has been handed to a sweep (`settle_states`)."""
        over = [number for number in self.closed - waiting if not (number in self.pages and self.pages[number].state)]
        for number in over: self.release(number)
        if over: gc.collect()      # NVDA's document objects hold each other in cycles

    def release(self, number):
        """Tell what `finish` would tell of the page, and keep nothing of it. A tree that waits for its sweep is the walk's, and goes with it."""
        page = self.pages.get(number)
        try:
            if page: self.tell_silent_tab(page); self.tell_held_focus(page); self.say_unseen_alerts(page)
            self.report_lost(number)
            if page: self.tell_dialogs(page)
        finally: self.forget_page(number)      # what could not be told is told by the caller's guard, and does not keep the page

    def forget_page(self, number):
        self.pages.pop(number, None)
        if self.doc_page == number: self.doc = None; self.doc_page = None
        self.typed.pop(number, None); self.modal_reports.pop(number, None); self.key_times.pop(number, None)
        self.moves_heard = collections.deque((e for e in self.moves_heard if e.get('page') != number), maxlen=self.moves_heard.maxlen)
        self.closed.discard(number)

    def answer_before_leaving(self, page, snap):
        """`snap` puts the page at another address, where what happened before is not looked for. What can be told against the last tree is told now (the Enter that follows a link, typically). A focus move that
        tree does not hold is never guessed at there: in the same document it goes with the page if `snap` holds its element (a router that focuses the view, then says where it is), is told now if an earlier tree has
        that element's own node (a menu that closed as its item moved the page), and else it waits."""
        same_document = snap['nodes'][0]['uid'] == page.root_uid
        waiting = []
        for e in self.events:
            if not self.left_behind(page, e, snap, same_document): waiting.append(e)
            elif e['e'] != 'focusin' or match_focus(page.last, e, last_resort=False): self.answer(page, e, final=False, may_wait=False)
            elif same_document and match_focus(snap, e, last_resort=False): waiting.append(moved_to(e, address_of(snap)))
            elif held_before(page, e)[1] is not None: self.answer(page, e, final=False, may_wait=False)
            else: waiting.append(e)
        self.events = waiting

    def answer_before_replacing(self, page, snap):
        """`snap` is a document that replaces the page's (a reload, at the same address). A focus move of the replaced document that still waits is told now against its trees, which the page still holds, when they hold its
        element, as `answer_before_leaving` does; else it is lost as `replaced`, and never guessed at in the new document. A move that does not know its document, or a tree that does not, is left as it is."""
        waiting = []
        for e in self.events:
            if e['e'] != 'focusin' or self.page_of(e) is not page or not of_another_document(e, snap): waiting.append(e); continue
            if node_of_element(page.last, e) is not None or match_focus(page.last, e, last_resort=False) or held_before(page, e)[1] is not None: self.answer(page, e, final=False, may_wait=False)
            else: self.lose_replaced(e)
        self.events = waiting

    def lose_replaced(self, e):
        """A focus move of a document that a reload replaced, and that is not told on the new one."""
        if 'tries' not in e and not e.get('counted'): self.stats['focusEvents'] += 1
        self.record_lost(e, 'replaced')

    def left_behind(self, page, event, snap, same_document):
        """Whether `event` happened on `page` before it came to the address of `snap`. In one document, that is also what happened at an address no tree was read at (a search box that writes each key into it)."""
        if without_fragment(event.get('url')) == without_fragment(address_of(snap)): return False      # its own address: `pageUrl` may still name the one before
        if self.page_of(event) is page: return True
        read_by = snap['t'] + snap.get('ms', 0)      # the tree is dated when its read began, and its address is the one the page had when it ended
        return same_document and event.get('page') == page.uid and page.last['t'] <= event['t'] <= read_by

    def awaiting_tree(self, now):
        """Whether a page may still be about to get the tree that an event of it waits for."""
        return any(abs(now * 1000 - e['t']) < AWAIT_TREE_MS and tells_something(e) and not self.page_of(e) for e in self.events)      # `abs`: a test may set the page's clock ahead (`page.clock`)

    def report_lost(self, number=None):
        """What was given up on, and what still waits and so can no longer be told (no loaded tree of its page at its address was spoken). A `lost` record for each event says what went and when, so that the test
        it happened in says so (format.ts). They are not added up here: one page can see several tests. With `number`, of that page alone."""
        of = lambda e: number is None or e.get('page') == number
        for e in [e for e in self.events if of(e) and 'tries' in e]: self.give_up(e)      # looked for in a tree of its page, which then went to another address
        waited = [(e, 'undelivered' if e.get('undelivered') else 'no-tree') for e in self.events if of(e) and 'tries' not in e]
        given_up = [lost for lost in self.unfound if of(lost[0])]
        self.events = [e for e in self.events if not of(e)]
        self.unfound = [lost for lost in self.unfound if not of(lost[0])]
        for e, cause in sorted(given_up + waited, key=lambda lost: lost[0]['t']):
            if tells_something(e): self.record_lost(e, cause)

    def record_lost(self, e, cause):
        """One `lost` record for an event that was not told, and what took it: the causes are `no-tree`, `undelivered`, `no-node`, `ignored` (`report_lost`), `replaced` (a reload took the move's document), `unanswered` (the browser never said which element took the focus) and, for a focus move that was answered and then not told as a stop, `silent` and `same-node` (`answer_focus`)."""
        self.stats['lostEvents'] += 1
        self.emit({'kind': 'lost', 't': e['t'], 'url': e.get('pageUrl') or e.get('url'), 'event': e['e'], 'cause': cause, **({'reasons': e['axIgnored']} if cause == 'ignored' else {}), **(focus_facts(e) if e['e'] == 'focusin' else {})})

    def answer(self, page, e, final, may_wait=True):
        """Tell an event of a page. False for a focus move that a later tree may yet have the element of, `SCROLLING` for one that waits for the browser's scroll (unless `may_wait` is off: the page is leaving the address, and no later tree is of it)."""
        if e['e'] in ('focusin', 'keydown') and e.get('doc') is not None: page.heard_doc = e['doc']
        if e['e'] == 'focusin': return self.answer_focus(page, e, final, may_wait)
        if e['e'] == 'live': self.speak('live', e['t'], page, None, lambda: self.speak_live(e['text'], e['politeness']))
        elif e['e'] == 'observe': self.observed(page, e)
        elif e['e'] == 'native-dialog': page.dialogs.native(e['t'], e.get('type'))
        else: self.on_key(page, e)
        return True

    def give_up(self, e, cause=None):
        """A focus move that cannot be told, for want of its element in a tree of its page unless `cause` says otherwise: counted, and reported with the rest of what was lost."""
        self.stats['unresolvedFocus'] += 1; self.unfound.append((e, cause or ('ignored' if 'axIgnored' in e else 'no-node')))

    def lose_unanswered(self, page, e):
        """A focus move the browser never explained. The focus has left the element it was on for one that is not known: what comes next is a new stop, the same element again too, and a Tab's own target is no longer waited for."""
        self.give_up(e, 'unanswered')
        page.reports_focus = True      # the page tells its focus moves: the tree's own focus, sampled, is not to speak for them
        page.focus_uid = page.focus_name = page.focus_sampled = page.tab_target = page.stepped_over = None
        page.focus_unknown = True      # NVDA is still where it was: no Tab is taken from its caret, and a key typed into a field has no echo (`on_key`)
        page.held = []

    def tell_move_or_lose_it(self, page, snap, node, e):
        """The focus move the page's `focusin` `e` told of, to `node`; one that makes no stop is lost as `silent`."""
        if self.move_focus(page, snap, node, e['t'], in_dialog=bool(e.get('inDialog')), event=e) is None: self.record_lost(e, 'silent')

    def answer_focus(self, page, e, final, may_wait=True):
        """The element's own DOM node answers first: in the newest tree, else in an earlier one, at once, for it was there and has gone, and waiting would tell the move after the ones that followed it. Only then
        is the newest tree asked by name (`match_focus`), so that a namesake is not taken for an element that has gone; at the last try by a guess.
        An earlier tree answers only where a tree was in force when the focus moved: else a tree read later would say what the focus moved on, and the move is given up (A11-597's Decisions)."""
        if 'tries' not in e and not e.get('counted'): self.stats['focusEvents'] += 1      # once for each move, however many trees it waits for
        self.moved_after_the_tab(page, e)
        e = focused_within(e)
        if of_another_document(e, page.last): self.record_lost(e, 'replaced'); return True      # held by cdp.py for the browser's answer while a reload replaced its document: no tree of the new one is where it happened
        if unanswered(e, page.last):
            self.lose_unanswered(page, e)
            return True
        if e.get('backendNodeId') is not None: page.reports_focus = True      # the browser has said an element took the focus: the tree's own focus, sampled, is not to speak for it while it waits for its node
        snap = self.tree_that_shows(page, e, may_wait=may_wait and not final)
        if snap is None: return NEXT_MOVE
        node = node_of_element(snap, e)
        if node is None:
            snap, node = held_before(page, e)
            if node is not None and e['t'] < page.first_read_end:      # it was there and has gone, and no tree shows what the focus moved on: not told, and no namesake in its place
                self.give_up(e)
                return True
        if node is None:
            last_try = final or e.get('tries', 0) >= 2
            if last_try: snap, node = grafted_focus(page, e)      # no tree has had the element by the last try (a menu shown only while it has the focus is in none): the browser's part of its tree at the move
        if node is None:
            snap, node = page.last, match_focus(page.last, e, last_resort=last_try)
            if node is None and not last_try: return False
        if node is None:
            self.give_up(e)
            return True
        snap, node = before_typing(page.trees, snap, node, e, typed_after(self.typed, e))      # the test typed into the field before this tree was read: it is told as it was when the typing began (A11-791)
        page.reports_focus = True
        if may_wait and not final and waits_for_scroll(page.trees, node, e): return SCROLLING
        if snap is not page.last: self.stats['earlierTreeFocus'] += 1
        wanted = self.tab_target_of(page, snap, node, e)
        if wanted is not None and may_wait and not final and waits_for_scroll(page.trees, wanted, {'t': e['t'], 'backendNodeId': e.get('backendNodeId')}): return SCROLLING      # NVDA's Tab focused the target, and the browser scrolls to it as it does to any focused element: what it shows of the target is told after it has
        page.stepped_over = None
        page.held = []      # the page's own event answers for the focus the trees held back: those trees may be of a later move than this one, and the page tells each move itself
        node, replaced = self.tab_override(page, snap, node, e)
        if replaced: return True      # the target is told in its place (`tab_override`)
        if node['uid'] == page.focus_uid:
            sampled, page.focus_sampled = page.focus_sampled, None
            if sampled == 'told': pass      # the tree's own focus told this element already (`sampled_focus`): the page's report of it is the same stop, not a second
            elif sampled == 'silent' and self.report_focus and node['role'] in PASSED_OVER_IN_BROWSE_MODE:      # the tree's own focus came first and has no `stop_if_silent`, having no event: the event makes the stop (A11-960)
                self.tell_move_or_lose_it(page, snap, node, e)
            else: self.record_lost(e, 'silent' if sampled == 'silent' else 'same-node')      # `silent`: the tree's own focus moved there and NVDA said nothing, so this report is the one stop and it is not told
        else:
            page.focus_sampled = None
            self.tell_move_or_lose_it(page, snap, node, e)
        return True

    def tree_that_shows(self, page, e, may_wait):
        """The tree the focus move `e` is looked for in first: the page's newest, but the one that was being read as the move was made where the tree after that one was read once the page's next move had taken the focus on,
        and so cannot show what this one did (A11-959). None to wait for that next move to be heard: its event follows the browser's answer, and can come after the tree it caused."""
        pair = read_as_it_happened(page.trees, e)
        if pair is None: return page.last
        over, after = pair
        if self.tab_target_of(page, over, node_of_element(over, e), e) is not None: return page.last      # NVDA's own Tab went elsewhere (`tab_override`): what is told is not the element that tree shows the focus on
        next_move = next_focus_move(self.moves_heard, e)
        if next_move is None: return None if may_wait and not e.get('awaited') and focus_has_left(after, e) else page.last
        return over if after['t'] >= next_move['t'] else page.last      # in one millisecond too: the move is what that tree was read for

    def tell_dialogs(self, page):
        """The dialogs the page opened and closed since its document began, as the `dialogs` record and the marks of what the fleet's watch cannot see (dialog_events.py). Once for each document, as the last `focusMovedIn` is only known then."""
        for record in page.dialogs.flush(page.uid, page.url): self.emit(record)

    def observed(self, page, e):
        """Dialogs that are open and error messages that are showing, as the page reports them when they change: the ones not reported before are new."""
        page.dialogs.report(e['t'], e.get('shared')); page.dialogs.frame(e['t'], e.get('frameDialogs'))
        for kind, items in (('dialog', e['dialogs']), ('error', e['errors'])):
            for item in items:
                key = (kind, item['tag'], item['id'], tuple(item['names']), item.get('text'))
                if key in page.observed: continue
                page.observed.add(key)
                if kind == 'dialog': page.sweep_wanted = ('dialog', e['t']); self.sweep_dialog(page)      # a dialog is a state of the page: swept when a tree shows it
                self.emit({'kind': 'observe', 'what': kind, 't': e['t'], 'page': page.uid, 'node': {'role': item['tag'], 'name': (item['names'] or [None])[0], 'uid': None}, 'text': item.get('text') or (item['names'] or [''])[0]})

    def on_key(self, page, event):
        """A trusted keydown. In focus mode on an editable field NVDA echoes a printable key; elsewhere the key is a command, and not modelled."""
        self.stats['keys'] += 1
        self.tell_silent_tab(page, before=event['t'], key=event)
        self.tell_focus_left(page, event)
        page.tab_at = None
        if event.get('key') == 'Tab': page.dialogs.tab(event['t'])      # the walk's step: the worker counts the Tab presses it sent
        page.tab_target = None
        if event.get('key') == 'Tab': page.stepped_over = None
        if event.get('key') == 'Tab' and not (event.get('ctrl') or event.get('alt') or event.get('meta')):
            page.tab_at = event['t']
            self.tab_from_the_caret(page, event)
            if self.report_focus and not of_another_document(event, page.last): page.silent_tab = {'t': event['t'], 'doc': event.get('doc'), 'tree': next((s for s in page.trees if s['t'] >= event['t']), None)}
        elif acts_on_the_focus(event): self.return_to_the_browsers_focus(page)
        if event.get('ctrl') or event.get('alt') or event.get('meta') or len(event.get('key') or '') != 1: return
        if page.focus_unknown:
            if (event.get('at') or {}).get('editable'): self.record_lost(event, 'unanswered')      # typed into a field NVDA was never brought to
            return
        self.document_for(page, page.last)      # a sweep may have used the buffer since the last event
        if not (event.get('at') or {}).get('editable') or not self.doc.b.passThrough: return
        import speech.speech
        self.speak('typed', event['t'], page, self.node_info(focus_node(page.last)), lambda: speech.speech.speakTypedCharacters(event['key']))

    def give_the_document_the_focus_unheard(self):
        """NVDA says nothing as the document gets the focus back."""
        self.muted(lambda: (self.doc.refresh(), self.doc.gain_focus()))

    # ---- a Tab that moves the focus to no new element (A11-909)
    def moved_after_the_tab(self, page, event):
        """A `focusin` answers the pending Tab. One long after the key is another move (a click), and the Tab is told before it."""
        tab = page.silent_tab
        if page.tab_at is not None and event['t'] - page.tab_at > LATE_FOCUS_MS: page.tab_stop = None      # a later move, told or not: no next key speaks of the Tab's stop
        if tab is not None and event['t'] >= tab['t']:
            if event['t'] - tab['t'] > LATE_FOCUS_MS: self.tell_silent_tab(page, before=event['t'])
            else: page.silent_tab = None
        page.nvda_focus = None      # the browser's focus moved, and NVDA's goes with it

    def tell_silent_tab(self, page, before=float('inf'), key=None):
        """The stop of a Tab that no `focusin` answered, once something bounds it at `before`: the next key, a later move, or the end of the walk. The fleet records a stop for each Tab press, so it is told with what
        NVDA+Tab says of what has the focus, and with no utterance. What has the focus is the tree's, read after the Tab and before `before`: the document, or the element that had it. Where a next key (`key`) ends the
        wait, a tree decides only if it says where the focus was by then (`says_the_focus`), and else the key answers where it says the document (`document_the_key_says`). With neither, or another element in
        the tree, nothing is told and it is counted (`untoldTabs`). Where the tree has the document and NVDA's own focus is elsewhere (`take_nvdas_focus`), the stop is NVDA's."""
        tab, page.silent_tab = page.silent_tab, None
        if tab is None: return
        tree = tab['tree']
        if key is not None and not says_the_focus(tree, before): tree = document_the_key_says(page.trees, tab, key)      # only a tree that says where the focus was before the next key decides the stop
        if tree is not None and page.focus_name is not None: tree = named_while_focused(tree, page.focus_uid, page.focus_name)      # as `name_the_focus` names the page's trees
        node = focus_node(tree) if tree is not None and tree['t'] < before else None
        if node is not None and node is tree['nodes'][0]:
            held = self.take_nvdas_focus(page, tree, tab)
            if held is not None and held['uid'] != page.focus_uid:
                page.focus_sampled = 'told'      # a `focusin` that brings the browser's focus here later is this stop, and not a lost one
                return self.move_focus(page, tree, held, tab['t'], judged_at={'t': tab['t']})
            node = held or node
        if node is None or node is not tree['nodes'][0] and node['uid'] != page.focus_uid:
            self.stats['untoldTabs'] += 1
            return
        self.document_for(page, tree)
        if node is tree['nodes'][0]: self.give_the_document_the_focus_unheard()
        self.speak('focus', tab['t'], page, dict(self.node_info(node), inDialog=False), lambda: None, report=True, tree_at=None if tree['t'] == page.last['t'] else tree['t'], stop_if_silent=True, **placeholder_to_keep(node))
        self.read_from(page.last)
        if node['uid'] != page.focus_uid: page.focus_uid, page.focus_name = node['uid'], None      # so that the Tab that comes back to the element is a new stop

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
        repeated = self.repeat_focus()
        self.read_from(page.last)
        page.focus_uid, page.focus_name = tree['nodes'][0]['uid'], None      # so that the Tab that comes back to the element is a new stop
        import shapes
        self.emit({'kind': 'focus-left', 't': key['t'], 'page': page.uid, 'url': page.url, 'stopAt': stop['t'], 'repeatFocus': repeated, 'repeatFocusShape': list(shapes.shape_of(repeated))})

    # ---- Tab from NVDA's caret (A11-797)
    def tab_from_the_caret(self, page, event):
        """NVDA in browse mode does not send Tab on to the browser where its caret is away from the focus: `_tabOverride` (browseMode.py:1844-1893, called by `script_tab` and `script_shiftTab`, 1895-1900) focuses the next (Shift: previous)
        focusable node from the caret itself. Asked here of the buffer, over the tree in force at the key, with the focus request caught and what it says discarded: the node it asks for is what the browser's own focus move for this Tab is
        compared with (`tab_override`). Nothing where NVDA does not override: focus mode (its browse-mode scripts are off), no tree in force, nothing focusable that way, or the caret moved by the focus (browseMode.py:1855)."""
        snap = tree_in_force(page.trees, event['t'])
        if snap is None or page.nvda_focus is not None or page.focus_unknown: return      # `nvda_focus`: the caret is in NVDA's focus, so the key goes on to the page
        asked = []
        try:
            self.document_for(page, snap)
            if self.doc.b.passThrough: return
            self.doc.refresh()
            self.doc.world.focus_cb = asked.append
            self.muted(lambda: self.doc.b._tabOverride('previous' if event.get('shift') else 'next'))
        except Exception as error: return self.emit({'kind': 'error', 't': event['t'], 'where': 'tab-override', 'message': f'{type(error).__name__}: {error}'})      # NVDA's own code on a tree it was not made for: the Tab is told as the browser's
        finally: self.read_from(page.last)
        node = snap['_pos'].get(asked[0]) if asked else None
        if node is not None: page.tab_target = {'uid': node['uid'], 't': event['t']}

    def tab_target_of(self, page, snap, node, e):
        """The node NVDA's override of the Tab that `e` answers focused, in `snap`, where it is another node than the browser's `node`: None where no override is pending, where the move came long after the key (a Tab that moved no focus), or where `snap` has no such node."""
        target = page.tab_target
        if target is None or not 0 <= e['t'] - target['t'] <= LATE_FOCUS_MS or target['uid'] == node['uid']: return None
        return by_uid(snap).get(target['uid'])

    def tab_override(self, page, snap, node, e):
        """(the node whose stop `e`, the browser's focus move for a Tab, is told as, and whether that is already told). A Tab NVDA overrode (`tab_from_the_caret`) puts the focus on its target, wherever the browser's own focus went: on the target itself nothing changes; before the target
        in the tree (the skip link) the target is told in its place, and the browser's later arrival at it is not a second stop (`focus_sampled`); after the target (a focusable paragraph that holds the first link) the target is told first, then the browser's stop.
        What is stepped over is kept for a key the test sends to the browser's focus (`return_to_the_browsers_focus`), and is not `lost`: nothing failed to be told."""
        wanted, page.tab_target = self.tab_target_of(page, snap, node, e), None
        if wanted is None: return node, False
        order = [n['uid'] for n in snap['nodes']]
        before = order.index(node['uid']) < order.index(wanted['uid'])
        if self.move_focus(page, snap, wanted, e['t'], in_dialog=bool(e.get('inDialog')), diagnostics={'tabOverride': {'steppedOver': self.node_info(node)}}, judged_at={'t': e['t']}) is None: return node, False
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

    # ---- sweeps
    def begin_state(self, page, snap, t, trigger):
        """A new state of the page (a document, a route): the one before it is over, and this one is swept when it is, or when it has been quiet."""
        self.end_state(page, 'route' if trigger == 'route' else 'document')
        page.quiet = None      # a later tree is of this state's page, and not of the load's
        page.state = {'trigger': trigger, 'snap': snap, 't': t, 'seen': self.seen_now(), 'trees': 0, 'fullest': snap, 'last': snap}

    def keep_scrolled_trees(self, page, snap):
        """Keep, of the trees of the page's `load` read scrolled before the test's first key, the one furthest down (`Page.low`) and one of another depth (`Page.passed`) (A11-909)."""
        state = page.state
        loading = state and state['trigger'] == 'load' and not state.get('acted') and not keys_pressed(self.moves_heard, page.uid, state['t'], snap['t'])
        depth = scrolled_to(snap)
        if not ((loading or page.quiet) and depth > 0) or behind_a_modal_dialog(snap): return
        if page.low is None or depth >= scrolled_to(page.low):      # of two at one place the later: it has what the page drew on getting there
            if page.low is not None and depth != scrolled_to(page.low): page.passed = page.low
            page.low = snap
        elif page.passed is None: page.passed = snap

    def dialog_read_from(self, page, snap):
        """The uid of the dialog that a `load` is read from in `snap`, else None for the page. It is the one that holds the focus (`dialog_with_the_focus`), but for two:
        one the test's keys may have put the focus in, after NVDA's reads: a key heard on the page before the tree. A tree's `why` does not tell it: a `keyup` is read where no key was pressed (18515).
        one that is `aria-modal` over a page the tree still holds (18662). This is the fleet's Escape and not NVDA by itself: the worker presses Escape before it reads (`anchorToTop`), which closes such a notice, and the boxes'
        records then hold the page. A dialog without `aria-modal` stays open after it (18515). A dialog once seen to be modal stays so after the page reports it closed, for the trees that still show it."""
        dialog = dialog_with_the_focus(snap)
        if dialog is None or self.key_heard_before(page, snap['t']): return None
        if not behind_a_modal_dialog(snap):
            if self.modal_reports.get(page.uid, NO_MODAL_REPORT).holds_focus: page.modal_dialogs.add(dialog['uid'])
            if dialog['uid'] in page.modal_dialogs: return None
        return dialog['uid']

    def key_heard_before(self, page, t):
        """Whether a key was pressed on the page's document before `t`; one of a recording of before, which numbers no page, is of any page."""
        return any(page.keys_since <= pressed < t for number in (None, page.uid) for pressed in self.key_times.get(number, ()))

    def walked_for(self, page, snap, trigger):
        """The tree that is walked, and that `Page.swept` knows a sweep by, where `snap` is asked for by `trigger`: a `load` with what the tree read furthest down shows beside it (`with_what_scrolling_shows`), so that
        a state that lists something only once that is added is not one that was swept without it, and with a button the scroll swaps for another as that other one (`with_swapped_buttons`). A tree that is a modal dialog alone is read from the dialog, and nothing is added to it."""
        if trigger != 'load' or behind_a_modal_dialog(snap): return snap
        dialog = self.dialog_read_from(page, snap)
        if dialog is not None: return dict(snap, rootedAt=dialog)
        low = page.low
        if low is None or low['nodes'][0]['uid'] != snap['nodes'][0]['uid'] or scrolled_to(low) <= scrolled_to(snap): return snap
        walked = with_what_scrolling_shows(with_swapped_buttons(snap, low), low, page.passed)
        drawn_again = page.at_top is not None and snap['t'] > page.scrolled_at
        unmet = unmet_walking_up(snap, low, page.at_top) if drawn_again else {}
        return dict(walked, unmetWalkingUp=unmet) if unmet else walked

    def opened_by_the_keys(self, page, snap):
        """Whether a tree read for a key shows what the test's own keys opened, and not the page as it loaded: two keys had been pressed when its read began, and it shows something at the focus that the state's last
        tree did not. The first key's own read is still the page as it loaded (A11-740), and so is a page that only draws late, but a slow read after several Tabs shows the menu they walked into (A11-889). A state with no
        tree since its first (the count holds that one) is taken as it comes: that read may be all there is of what it loaded."""
        state = page.state
        return state['trees'] > 1 and two_keys_pressed(self.moves_heard, page.uid, state['t'], snap['t']) and opened_at_the_focus(snap, state['last'])

    def keep_in_state(self, page, snap):
        """A loaded tree of the page's state. The state is swept from the last of them, what a page has loaded by the time the test has moved on, unless that is a page behind a modal dialog and the one it would
        replace is not and the notice opened more than NOTICE_BEFORE_THE_READ_MS after the state began: the page is then still the tree before (A11-606: a notice that opens at the end of the test, as amtrak's and
        nationwide's do, is not what the fleet's NVDA reads). A notice that opens within that time is open when it reads, and replaces the page as any tree does (A11-686). The fullest tree is kept too, for a sweep that finds next to nothing (`retried`)."""
        state = page.state
        state['seen'] = self.seen_now(); state['read_in_flight'] = False; state['trees'] += 1; state['last'] = snap
        if not KEY_READS.isdisjoint(snap.get('why') or ()): state['key_read'] = True
        if len(swept_nodes(snap)) >= len(swept_nodes(state['fullest'])): state['fullest'] = snap
        began = state['t'] if state['trigger'] == 'load' else float('-inf')      # the fleet's clock is of the page's load: a route's notice is held as A11-606 held it
        if state['trigger'] == 'load' and not_the_dialog_s_reading(snap, self.dialog_read_from(page, state['snap']), focused_dialog_uid(state['snap']), began): return
        if hides_the_page(snap, state['snap'], began): return
        taken = taken_by_the_scroll(state['snap'], snap) if state['trigger'] == 'load' else frozenset()
        if taken: state['gone'] = state.get('gone', frozenset()) | taken
        else: state['snap'] = snap

    def end_state(self, page, ended_by, key_at=math.inf):
        """The state is over: swept, and the record says what ended it (`document`, `route`, `quiet`, `restart` or `finish`). A `load` that ends quiet with no key heard on its document is one a later tree may open again
        (`late_tree`, `sweep_at_rest`). One that ends quiet after a key is not: the walk kept the browser busy past the test's first key, and what the page shows by then may be what the test opened (A11-968).
        `key_at` is the time of a key whose arrival ends the state (`settle_before`): that key is not one that was pressed while the state was open."""
        state, page.state = page.state, None
        if not state: return
        late = state.get('late')
        made_before = late and sweep_key(self.walked_for(page, state['snap'], state['trigger'])) in page.swept      # a page that changed and changed back lists what it did, and is not swept again: it keeps its one late sweep
        self.schedule_sweep(page, state['snap'], state['t'], state['trigger'], state, ended_by)
        if late and not made_before: page.late_sweeps += 1
        open_to_later_trees = page.quiet if late else not self.key_heard_before(page, key_at)      # a late state's `quiet` was cleared by any key since it opened
        if state['trigger'] == 'load' and ended_by == 'quiet' and self.sweeps and open_to_later_trees and not (late and made_before):
            page.quiet = quiet_of(state, self.dialog_read_from(page, state['snap']), page.quiet if late else None)      # a late sweep is the tree a later one is told apart from; a page the test has begun to act on (`page.quiet` cleared) is not swept again (A11-713)

    def late_tree(self, page, snap):
        """A tree of a page whose `load` went quiet and was swept: the page has changed since (A11-609). What the fleet's NVDA reads is the page some time after it loaded, and a widget that a page draws more than
        STATE_QUIET after its last change (a feedback form, a consent manager's panel, a late hydration) was in no sweep. A tree that lists something else than the swept one does, and is not a modal dialog that hides
        the page (one that opened more than NOTICE_BEFORE_THE_READ_MS after the `load`: within it the notice is the page the fleet reads, and opens the state again as any tree does, A11-686), opens the state again, once (LATE_SWEEPS), and then once more for each tree that lists something no sweep of the load listed, up to LATE_GROWTH_SWEEPS (A11-713): when it goes quiet in its turn, or the page is left, it is swept as the page's `load` again and says it is `late`. The first record has been told by then, and stays."""
        listed = listed_signature(snap)
        if scrolled_on(page.quiet, snap):
            page.quiet = page.quiet._replace(below=page.quiet.below | listed, gone=page.quiet.gone | (page.quiet.listed - listed)); return
        quiet = page.quiet
        if not_yet_back(quiet, snap): return
        found = listed | quiet.below
        if page.late_sweeps >= LATE_SWEEPS + LATE_GROWTH_SWEEPS or (listed == quiet.listed and found <= quiet.ever): return
        if page.late_sweeps >= LATE_SWEEPS and found <= quiet.ever: return      # after the first, only a page that has grown is swept again: one that lists what a sweep of its load has listed has turned over what it shows, or changed back (A11-713)
        if not_what_nvda_reads(snap, quiet): return      # (A11-606, A11-686, A11-935)
        page.state = self.late_state(snap, quiet)

    def late_state(self, snap, quiet):
        """The state of a `load` that is opened again by `snap`, to be swept as `late`."""
        return {'trigger': 'load', 'snap': snap, 't': quiet.t, 'seen': self.seen_now(), 'trees': 1, 'fullest': snap, 'last': snap, 'late': {'quietNodes': quiet.nodes}}

    def sweep_at_rest(self, page, snap):
        """The test's first key has come to a page whose `load` went quiet, and `snap` is the tree before it: what the page rests on, and what NVDA had read by then. It is swept as a late `load` where it lists something
        other than the last sweep did, the late sweeps used up or not (A11-935: a slider that stops on its second slide after a round was reported on its fourth). Once a document: `quiet` is cleared by the key, and a load
        that ends after a key sets none (`end_state`, A11-968)."""
        quiet = page.quiet
        if quiet and left_by_a_scroll(quiet, snap): snap = quiet.rested      # the page as it last was at rest where it was swept
        if not quiet or snap is None or listed_signature(snap) == quiet.listed or not_what_nvda_reads(snap, quiet): return      # a late state still open then ends as it would have
        page.state = None      # a late state still open: this tree is what it came to
        self.schedule_sweep(page, snap, quiet.t, 'load', self.late_state(snap, quiet), 'key', at_rest=True)

    def seen_now(self):
        """When the tree in hand came; the clock's time for one that no one dated."""
        return time.time() if self.arrived is None else self.arrived

    def settle_before(self, page, arrived, read_ms=0, key_at=math.inf):
        """Before a tree or a key of the page that came at `arrived` is handled: the state that had gone quiet before it is over, as it is when nothing waits to be handled (`main.idle`). Quiet is more than STATE_QUIET from
        the last tree's arrival to the start of this one's read; a read that was in flight by then, as this tree's own times or an idle moment (`settle_states`) show, holds the state for BUSY_HOLD at most. A predictor that
        is behind would otherwise find no page quiet, and sweep no load again (A11-959)."""
        if arrived is None or not page.state: return
        hold = BUSY_HOLD if page.state.get('read_in_flight') else min(read_ms / 1000, BUSY_HOLD)
        if arrived - page.state['seen'] - STATE_QUIET > hold: self.end_state(page, 'quiet', key_at)

    def settle_states(self, now, reading=False):
        """Sweep the states whose page has not changed for STATE_QUIET seconds. While the browser is `reading`, a tree may yet show that a page had not stopped: its state is held, for BUSY_HOLD at most (A11-875)."""
        for page in self.pages.values():
            if not page.state: continue
            quiet = now - page.state['seen']
            if quiet > STATE_QUIET + (BUSY_HOLD if reading else 0): self.end_state(page, 'quiet')
            elif reading and quiet > STATE_QUIET: page.state['read_in_flight'] = True

    def sweep_dialog(self, page):
        """The first tree at or after the page's report of a dialog that has a dialog in it."""
        if not page.sweep_wanted or page.last is None or page.last['t'] < page.sweep_wanted[1]: return
        if any(n['role'] in ('dialog', 'alertDialog') for n in page.last['nodes']):
            self.schedule_sweep(page, page.last, page.last['t'], page.sweep_wanted[0]); page.sweep_wanted = None

    def schedule_sweep(self, page, snap, t, trigger, state=None, ended_by=None, about=None, fallback=None, at_rest=False):
        """`state` is the state of the page that ended, for a `load` or a route, and `ended_by` what ended it; `about` and `fallback` are given where a request is made again over another tree (`retried`). `at_rest`: the
        sweep is to be the last of the load's in the report (`sweep_at_rest`), so a tree that was walked already is told again."""
        if not self.sweeps: return
        walked = self.walked_for(page, snap, trigger)
        key = sweep_key(walked)
        if about is None: about = about_state(state, snap, ended_by) if state else {}
        request = Request(trigger, t, snap['t'], about)
        if key in page.swept:
            walk = page.swept[key]      # None: the limit refused this tree, which was told then. A load is never refused
            if walk is None:
                if trigger != 'load': return
            elif at_rest:
                if walk.digest == tree_digest(walked):
                    self.pending_sweeps.append(Retell(walk, request)); return
            elif not walk.owes(trigger): return
            elif walk.digest == tree_digest(walked): self.share_walk(walk, request); return
        if trigger != 'load':
            if page.later_sweeps >= PAGE_SWEEP_LIMIT:
                self.refuse_sweep(page, key, snap, request); return
            page.later_sweeps += 1
        fuller = state['fullest'] if state and trigger == 'load' and state['fullest'] is not snap else None
        page.swept[key] = walk = Walk(page, walked, request, key, fuller, fallback)
        self.pending_sweeps.append(walk)

    def refuse_sweep(self, page, key, snap, request):
        """The bound keeps this state of the page from being swept: told now, and not again for the same tree (`schedule_sweep`)."""
        page.swept[key] = None; self.skipped_sweeps += 1
        self.record_not_made(page.uid, snap['url'], request, f"this page already had {PAGE_SWEEP_LIMIT} sweeps of later states (the limit protects the run's time)")

    def share_walk(self, walk, request):
        """Record a walk for one more request."""
        walk.requests.append(request)
        if walk.not_made: self.record_not_made(walk.page_uid, walk.url, request, walk.not_made)
        elif walk.found: self.record_sweep(walk.found, request, ms=0)      # no time was spent on it: the walk was the dialog's

    def run_sweep(self):
        """One pending sweep, over the snapshot it was scheduled with: made here, or sent to the sweeper, which takes one at a time (`on_swept`)."""
        if self.sweeper_lost: self.lose_sweeper()
        if self.sweeping or not self.pending_sweeps: return False
        walk = self.pending_sweeps.pop(0)
        if isinstance(walk, Retell):      # not where that walk found next to nothing and a fuller tree's took its place (`retried`): its record comes later
            if walk.walk.page.swept.get(walk.walk.key) is walk.walk: self.share_walk(walk.walk, walk.requests[0])
            return True
        snap, walk.snap = walk.snap, None      # the tree is not held for the life of the page
        self.sweep_count += 1
        if self.sweeper:
            self.sweeping[self.sweep_count] = walk
            try: sent = self.sweeper.send(self.sweep_count, snap)
            except Exception as e:      # a walk that was never sent has no result to wait for: it is told, and the caller's guard tells the exception (A11-688)
                del self.sweeping[self.sweep_count]; self.stats['failedSweeps'] += 1
                self.fail_walk(walk, f'the tree could not be sent to the sweeper: {type(e).__name__}: {e}'); raise
            if not sent: self.lose_sweeper()
            return True
        self.doc = None; self.doc_page = None      # the buffer in use is replaced; the next event builds its own
        self.record_walk(walk, sweep_snapshot(snap, self.nvda))
        return True

    def collect_sweeps(self, wait=False):
        """Records what the sweeper has sent back; with `wait`, until no sweep is out."""
        while self.sweeping:
            result = self.sweeper.next_result(wait)
            if result is None:
                if wait: self.sweeps_late()      # a wait that came back with nothing is one that ran out (`Sweeper.next_result`)
                return
            self.on_swept(result)

    def sweeps_late(self):
        """The walks that are out gave no result in SWEEP_WAIT seconds (A11-688): they are told as not made, and `finish` goes on. A sweeper that was sent a sweep and has not answered is stuck in it, and is ended and lost, since
        what is sent after it waits behind it. Walks the sweeper was never sent, which `run_sweep` no longer leaves out, are told alone and the sweeper goes on."""
        if self.sweeper.sent:
            message = f'no sweep result came within {sweeper_module.SWEEP_WAIT} s: the sweeper is ended, and the sweeps that waited for it are not made'
            self.sweeper.close(timeout=0)
            return self.lose_sweeper(f'the sweeper gave no result within {sweeper_module.SWEEP_WAIT} s', message)
        lost = list(self.sweeping.values()); self.sweeping.clear(); self.stats['failedSweeps'] += len(lost)
        self.sweeper_failed(f'{len(lost)} sweeps were out that the sweeper was never sent: they are not made')
        for walk in lost: self.fail_walk(walk, 'the sweep was never sent to the sweeper')

    def on_swept(self, result):
        """One result of the sweeper's: what a walk found, or why it has none; or that the sweeper has gone."""
        if result.get('gone'): return self.lose_sweeper()
        walk = self.sweeping.pop(result['id'], None)
        if walk is None: return      # the answer to a sweep that was given up on (`sweeps_late`)
        if 'found' in result: return self.record_walk(walk, result['found'])
        self.stats['failedSweeps'] += 1
        self.sweeper_failed(f'a sweep failed: {result["error"]}')
        self.fail_walk(walk, f'the sweep failed: {result["error"]}')

    def lose_sweeper(self, reason='the sweeper process ended before this state was swept', said=None):
        """The sweeper takes and gives nothing more: the sweeps that are with it, and those that wait, are not made. Said once, as `said` or as the sweeper's end."""
        lost = [walk for walk in [*self.sweeping.values(), *self.pending_sweeps] if walk.found is None]
        self.stats['failedSweeps'] += len(lost); self.sweeping.clear(); self.pending_sweeps.clear()
        if not self.sweeper_lost: self.sweeper_failed(said or f'the sweeper has ended: {len(lost)} sweeps that waited for it are not made, nor is any after them')
        self.sweeper_lost = True
        for walk in lost: self.fail_walk(walk, reason)

    def sweeper_failed(self, message):
        self.emit({'kind': 'error', 't': round(time.time() * 1000), 'where': 'sweeper', 'message': message})

    def fail_walk(self, walk, reason):
        """A walk that will not be made: each request of it is told so, and so is each that comes to it later (`share_walk`)."""
        walk.not_made = reason; walk.snap = None; walk.fullest = None
        if walk.fallback:      # the sweep of the fuller tree was asked for after one that was made: what that found is told
            found, request = walk.fallback; self.record_sweep(found, request, ms=0); return
        for request in walk.requests: self.record_not_made(walk.page_uid, walk.url, request, reason)

    def record_not_made(self, page_uid, url, request, reason):
        """A state of a page that has no sweep. Its own kind, and not a `sweep` without lists: a reader of the records takes any `sweep` for one that was made (agreement/measure.py)."""
        self.emit({'kind': 'sweep-skipped', 't': request.t, 'treeAt': request.tree_at, 'page': page_uid, 'url': url, 'trigger': request.trigger, 'reason': reason})

    def record_walk(self, walk, found):
        """What a sweep found, recorded for every request of its walk; the time it took is the first one's."""
        found = dict(found); ms = found.pop('ms')
        self.stats['sweeps'].append(ms)
        walk.found = {'page': walk.page_uid, 'url': walk.url, **found, 'tree': walk.tree}
        fullest, walk.fullest = walk.fullest, None      # not held for the life of the page
        if self.retried(walk, fullest): return
        for n, request in enumerate(walk.requests): self.record_sweep(walk.found, request, ms=ms if n == 0 else 0)

    def retried(self, walk, fullest):
        """A `load` that found next to nothing of a page that had a fuller tree (A11-606): that tree is swept in its place, once, and the result is the page's `load`. The first sweep is told by the second's `retried`,
        and is no record of its own. A walk that more than one request waits for (a dialog's, which the load shares) is told as it is, `nearlyEmpty` if it is: the dialog's record is of the tree it asked for."""
        page, request = walk.page, walk.requests[0]
        if fullest is None or len(walk.requests) != 1 or request.trigger != 'load': return False
        if not nearly_empty(walk.found, request.about) or tree_digest(fullest) == walk.digest: return False
        taken = page.swept.get(sweep_key(self.walked_for(page, fullest, 'load')))
        if taken is not None and not taken.owes('load'): return False      # the fuller tree has been swept for a state, and a request of a `load` is not told over it (`schedule_sweep`)
        if page.swept.get(walk.key) is walk: del page.swept[walk.key]      # the tree it was for is no longer swept
        swept = {'sweptNodes': walk.tree['content'], 'treeNodes': content_nodes(fullest)}
        self.schedule_sweep(page, fullest, request.t, 'load', about={**request.about, 'retried': swept}, fallback=(walk.found, request))
        return True

    def record_sweep(self, found, request, ms):
        nearly = nearly_empty(found, request.about) if request.trigger == 'load' else None
        self.emit({'kind': 'sweep', 't': request.t, 'treeAt': request.tree_at, 'trigger': request.trigger, **found, **request.about, **({'nearlyEmpty': nearly} if nearly else {}), 'ms': ms})

    def restart(self):
        """The browser was reached again (it was launched again, as it is when Playwright replaces a worker after a timeout): its numbers for nodes and pages begin again, so what was known
        of the pages is not about the ones that will come. Their states are swept first."""
        try:
            self.events_until(float('inf'), final=True)
            for page in self.pages.values(): self.tell_silent_tab(page); self.tell_held_focus(page); self.say_unseen_alerts(page)
            self.report_lost()
            for page in self.pages.values(): self.end_state(page, 'restart'); self.tell_dialogs(page)
        finally:      # what is known of the old browser's pages is of no use to the new one's, whatever failed above (A11-619); nor are the keys heard from them, under numbers that the new one's pages take (A11-968)
            self.pages = {}; self.doc = None; self.doc_page = None; self.closed = set()
            self.key_times = {}

    # ---- the end
    def finish(self):
        self.events_until(float('inf'), final=True)
        for page in self.pages.values(): self.tell_silent_tab(page); self.tell_held_focus(page); self.say_unseen_alerts(page)
        self.report_lost()
        for page in self.pages.values(): self.end_state(page, 'finish'); self.tell_dialogs(page)
        while self.run_sweep() or self.sweeping: self.collect_sweeps(wait=True)      # the flags are derived from a run's records, every sweep's among them
        for f in flags.derive_flags(self.records): self.emit(f)
        return self.totals()

    def abandon(self, error):
        """`finish` failed with `error`: every state of a page that is not swept, and every walk that is waiting or is out with the sweeper, is told as `sweep-skipped`, so that a run that failed says which sweeps it did not
        make (A11-611), and counted in `failedSweeps`, as the sweeper's loss counts them (`lose_sweeper`). A run without sweeps has none to tell. What was counted so far is the totals."""
        if not self.sweeps: return self.totals()
        reason = f'the runtime failed before this state was swept: {error}'
        for page in self.pages.values():
            state, page.state = page.state, None
            if state and sweep_key(self.walked_for(page, state['snap'], state['trigger'])) not in page.swept: self.guarded(self.skip_state, page, state, reason)      # a tree that has a walk is told by it
        for walk in [*self.sweeping.values(), *self.pending_sweeps]:
            if walk.found is None and walk.not_made is None: self.stats['failedSweeps'] += 1; self.guarded(self.fail_walk, walk, reason)
        self.sweeping.clear(); self.pending_sweeps.clear()
        return self.totals()

    def skip_state(self, page, state, reason):
        """A state of a page that was never scheduled for a sweep, told as one that has none."""
        request = Request(state['trigger'], state['t'], state['snap']['t'], about_state(state, state['snap'], 'finish'))
        self.record_not_made(page.uid, state['snap']['url'], request, reason)
        self.stats['failedSweeps'] += 1

    def guarded(self, tell, *args):
        """One record of an `abandon` that cannot be made does not keep the others from being: said, and gone on from."""
        try: tell(*args)
        except Exception as e: self.emit({'kind': 'error', 't': round(time.time() * 1000), 'where': 'finish', 'message': f'{type(e).__name__}: {e}'})

    def totals(self):
        """What the run counted, as `finish` answers it and as `abandon` does when `finish` failed."""
        return {'snapshots': self.stats['snapshots'], 'speechMs': round(self.stats['speechMs']), 'sweepMs': self.stats['sweeps'], 'keys': self.stats['keys'], 'focusEvents': self.stats['focusEvents'],
                'unresolvedFocus': self.stats['unresolvedFocus'], 'earlierTreeFocus': self.stats['earlierTreeFocus'], 'skippedSweeps': self.skipped_sweeps, 'lostEvents': self.stats['lostEvents'],
                'failedSweeps': self.stats['failedSweeps'], 'drawnUnread': self.stats['drawnUnread'], **({'untoldTabs': self.stats['untoldTabs']} if self.stats['untoldTabs'] else {}),      # no key where there is none: a recording of before has the totals without it (test_replay_clock.py)
                'heard': sorted(self.heard.values(), key=lambda h: (h['t'] is None, h['t'] or 0, h['page']))}
