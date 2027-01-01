"""The predictor (predictor.py): what NVDA's buffer keeps or reads again.

The passes over two trees ask the same things of them (A11-1204): where each node is, what an event names, and what is rendered again. Each is worked out once while they run, kept on its tree under `FACTS` beside the very
node list it is of, and used for that list alone. None of it holds a node, which the passes replace, and none reads a mark the passes write. With `AE_CHECK_KEPT=<file>` each is also worked out from nothing, and the file gets one line a
tree: its nodes and the names of the facts that differ, never a page's words."""
import json, os

from .trees import scrolled_to, by_uid, index_children
from node_facts import GRAPHIC_ROLES, NAMED_WHILE_EMPTY, REMADE, RENDERED_ALONE, RENDERED_WITHOUT_TEXT

# What makes NVDA's buffer render a node again, and so read its action again (NVDA 2026.3.2, `nvdaHelper/vbufBackends/gecko_ia2/gecko_ia2.cpp`; `keep_read_actions`):
ALWAYS_RENDERED_AGAIN = ('link', 'button', 'toggleButton', 'popUpButton', 'menuItem', 'menuItemCheckBox', 'menuItemRadio', 'image', 'heading', 'tab', 'checkBox', 'radioButton')      # `nameIsContent` (786-796, 1031-1033): never reused, nor is what they hold
UPDATES_ITS_PARENT = ('rowGroup', 'caption')      # `requiresParentUpdate` (891-907): what is in a table, above its rows. The table itself is not marked (`paccTable2` is null when it is rendered, 938-960)
RENDERS_ITS_CHILDREN_AGAIN = (*UPDATES_ITS_PARENT, 'row', 'layoutTableRow')      # `alwaysRerenderChildren` (908-912)
NOT_REUSED_AFTER_A_CHANGE_BEFORE_IT = (*RENDERS_ITS_CHILDREN_AGAIN, 'cell', 'layoutTableCell', 'gridCell', 'columnHeader', 'rowHeader')      # `denyReuseIfPreviousSiblingsChanged` (893-896)
SELECTS_ITS_ITEMS = ('listBox', 'tree')      # NVDA renders the selected item alone, and its parent with it (`renderSelectedItemOnly`, 1215-1226)
WRITTEN_EVEN_WHEN_EMPTY = ('splitter', 'cell', 'layoutTableCell', 'gridCell', 'columnHeader', 'rowHeader', 'unknown')      # a separator, a table cell and an unknown get a space with nothing in them (`gecko_ia2.cpp:1302-1324`)
# What a node changes in for Chromium to send one of the events NVDA renders it again on (1406-1422), and what it changes in for none: `browser_accessibility_manager_win.cc` `FireGeneratedEvent`, 159.0.8154.6 and
# 160.0.8195.19, over `ax_event_generator.cc` (A11-1055). Silent there is a change that raises a UI Automation event alone, which NVDA's buffer does not hear, or nothing. `aria-busy` raises a state change.
# A description is not silent: Chromium raises a UI Automation event alone for it, and Windows gives NVDA `EVENT_OBJECT_DESCRIPTIONCHANGE` for that one (Chromium's expected events,
# `content/test/data/accessibility/event/description-change-no-relation-expected-win.txt`; A11-1158).
RAISES_AN_EVENT = ('role', 'name', 'value', 'description', 'checked', 'selected', 'restriction', 'hasPopup', 'ariaCurrentState', 'sortDirection', 'liveBusy')      # `role`: NVDA does not hear `IA2_EVENT_ROLE_CHANGED`, but an old role kept breaks 18503 and 18689 (A11-920)
KEPT_WORDS = ('placeholder', 'invalidState', 'hierarchicalLevel', 'roleDescription', 'autoComplete')      # the silent ones NVDA speaks from its buffer; `liveStatus`, `liveAtomic` and `liveRelevant` are silent too, and no list says them
BUFFERED = 'buffered'      # on a node whose words in NVDA's buffer are not the browser's: {property: the buffer's value, None where it has none}
BROUGHT_BY_THE_SCROLL = 'broughtByTheScroll'      # on a node whose listener a scroll of the loading page brought, so that a later tree of the loading page does not forget it (`keep_read_actions`)
SILENT_STATES = ('offscreen', 'focused')      # the states that change with no such event, or one that renders nothing again (focus: 1446-1453)
EXPANSION_STATES = ('expanded', 'collapsed')      # the two states a load takes from before the test's first key (`with_expansion_as_before`; A11-954)
FACTS = '_facts'      # on a tree while the passes run: (the node list they are of, {name: what was worked out of it}). A key that begins with `_` is sent to no sweeper and counted in no digest
OF_A_PAIR = ('changed', 'fresh')      # the facts of a tree and the one read before it, each kept as (that tree's node list, the fact)
CHECK_FILE = os.environ.get('AE_CHECK_KEPT')


def facts_of(snap):
    """{name: fact} kept of the node list `snap` holds now; empty where what was kept is of another list."""
    held = snap.get(FACTS)
    if not held or held[0] is not snap['nodes']: held = snap[FACTS] = (snap['nodes'], {})
    return held[1]


def once(snap, name, work_out):
    facts = facts_of(snap)
    if name not in facts: facts[name] = work_out()
    return facts[name]


def once_for(before, snap, name, work_out):
    """`once`, for a fact of `snap` and `before`: kept for the very node list of `before` it was worked out against."""
    facts = facts_of(snap)
    if name not in facts or facts[name][0] is not before['nodes']: facts[name] = (before['nodes'], work_out())
    return facts[name][1]


def put_in_place(snap, nodes):
    """Have `snap` hold `nodes`, its own list with a pass's marks on it. A mark changes no fact, so what was kept of the list goes with it."""
    held = snap.get(FACTS)
    if held and held[0] is snap['nodes']: snap[FACTS] = (nodes, held[1])
    snap['nodes'] = nodes


def done_with(before, snap):
    """The passes over the two trees are over, and nothing of them is kept until the next read: facts held from a read to the next raised the peak memory of a replay past what it saves (results/performance/a11-1204)."""
    if CHECK_FILE: check_kept(before, snap)
    before.pop(FACTS, None)
    snap.pop(FACTS, None)


def check_kept(before, snap):
    """One line in `CHECK_FILE`: which of the facts kept of `snap` are not what the same trees give with nothing kept."""
    kept = facts_of(snap)
    bare = lambda tree: {key: value for key, value in tree.items() if key != FACTS}
    was, now = bare(before), bare(snap)
    again = {'places': lambda: platform_places(now), 'changed': lambda: changed_nodes(was, now), 'fresh': lambda: rendered_again(was, now)}
    differ = sorted(name for name, fact in kept.items() if (fact[1] if name in OF_A_PAIR else fact) != again[name]())
    with open(CHECK_FILE, 'a', encoding='utf-8') as f: f.write(json.dumps({'nodes': len(snap['nodes']), 'checked': sorted(kept), 'differ': differ}) + '\n')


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
    A `before` read while the document was still loading says nothing: NVDA renders its buffer when the document has loaded, after the page's scripts have added their listeners (A11-909), on the box that holds most of
    the page too (18710, 18141: captured again with the buffer rebuilt, A11-1027). Not so of a node that was below the window there and gains its listener once the page is scrolled down to it: the page adds it as the node
    comes into view (a carousel, 18663), and NVDA's buffer was built before any scroll (A11-998). Unless a node below the scrolled window gains one too: no scroll had been there, so the load added them all, and NVDA hears
    it (18538, A11-1027)."""
    loading = is_loading(before)
    old = by_identity(before)
    by_the_load = added_below_the_window(old, snap)
    brought = lambda was: was.get(BROUGHT_BY_THE_SCROLL) or (not by_the_load and reached_by_the_scroll(before, was, snap))
    stale = [place for place, node in enumerate(snap['nodes'])
             if identity(node) in old and is_click(node) != is_click(old[identity(node)])
             and (not loading or (is_click(node) and brought(old[identity(node)])))]
    read = lambda was: {'defaultActionVerb': was['defaultActionVerb'], **({BROUGHT_BY_THE_SCROLL: True} if brought(was) else {})}
    keep_unless_rendered_again(before, snap, {place: read(old[identity(snap['nodes'][place])]) for place in stale})


def keep_unless_rendered_again(before, snap, kept):
    """Give each node of `snap` that `kept`, {place in the list: fields}, names those fields, unless NVDA's buffer of `before` renders it again. The list of nodes is left as it was, and another put in its place."""
    if not kept: return
    fresh = rendered_again(before, snap)
    nodes = list(snap['nodes'])
    for place, fields in kept.items():
        if identity(nodes[place]) not in fresh: nodes[place] = {**nodes[place], **fields}
    put_in_place(snap, nodes)


def keep_read_words(before, snap):
    """Have each node of `snap`, the tree read after `before` of the same document, hold beside its own words those NVDA's buffer still has, where no event told it of the change (`KEPT_WORDS`; A11-1055). The buffer reads
    a node's properties when it renders the node (`gecko_ia2.cpp` `fillVBuf`), so a list says each as it was then, until something has NVDA render the node again (`rendered_again`). A focus reads the object, and says it
    as it is: the node's own values are left as they are. A `before` read while the document was loading is no buffer: NVDA renders it when the document has loaded."""
    keep_rendered_alone(before, snap)
    keep_named_while_empty(before, snap)
    keep_rendered_without_text(before, snap)
    if not is_loading(before):
        old = by_identity(before)
        stale = {place: words for place, node in enumerate(snap['nodes']) if identity(node) in old and (words := unread_words(old[identity(node)], node))}
        keep_unless_rendered_again(before, snap, {place: {BUFFERED: words} for place, words in stale.items()})
    done_with(before, snap)


def is_loading(snap): return not snap['nodes'][0].get('docLoaded', True)


def keep_rendered_alone(before, snap):
    """Mark each node of `snap` that NVDA's buffer holds as rendered alone (`RENDERED_ALONE`, rules.md `rendered-alone`). `before` is the tree read before it of the same document; None, or one read while the
    document was loading, where `snap` is the first of the loaded page.
    NVDA renders a node an event names on its own (`gecko_ia2.cpp` `renderThread_winEventProcHook`, `VBufBackend_t::update`, `render` with `fillVBuf`'s defaults), so what its ancestors told it, to leave out
    the unlabelled graphics (1043-1046), is not told: an image with no name under it has a space (1310-1326). It stays so until something above it is rendered again.
    With no buffer before it, the tree says it by what the page noted at the load (`REMADE`). Only a node that holds a graphic with no name is marked: nothing else is rendered differently."""
    if not snap['nodes'] or is_loading(snap): return
    if before is None or not before['nodes'] or is_loading(before): alone = {identity(node) for node in snap['nodes'] if node.get(REMADE)}
    else: alone = rendered_alone(before, snap)
    holding = holding_unnamed_graphics(snap) if alone else set()
    nodes = [with_mark(node, identity(node) in alone & holding) for node in snap['nodes']]
    if any(node is not was for node, was in zip(nodes, snap['nodes'])): put_in_place(snap, nodes)


def holding_unnamed_graphics(snap):
    """By `identity`, the nodes that are a graphic with no name or have one below them."""
    found = set()
    for node, kids in reversed(list(platform_children(snap))):      # a node before the one that holds it
        if (node['role'] in GRAPHIC_ROLES and not node.get('name')) or any(identity(kid) in found for kid in kids): found.add(identity(node))
    return found


def with_mark(node, marked, mark=RENDERED_ALONE):
    if marked == bool(node.get(mark)): return node
    return {**node, mark: True} if marked else {key: value for key, value in node.items() if key != mark}


def keep_named_while_empty(before, snap):
    """Mark each named node of `snap`, the tree read after `before` of the same document, that NVDA's buffer holds with its name written before its content (`NAMED_WHILE_EMPTY`, rules.md `named-while-empty`).
    A section with no useful content has its name written in it (`gecko_ia2.cpp:1291`), and as NVDA renders a node again, a child it reuses is a reference with no text yet (`addReferenceNodeToBuffer`,
    `nodeHasUsefulContent`). So a section of which all that has text is reused is named, and the reused content follows. It stays so until the node is rendered again with something in it that is not reused."""
    if is_loading(before) or is_loading(snap): return
    named = {identity(node) for node, kids in platform_children(snap) if node.get('name') and kids}
    if not named: return
    old, fresh = by_identity(before), rendered_again(before, snap)
    written, marked = set(), set()      # `written`: the nodes with text NVDA wrote in this render
    for node, kids in reversed(list(platform_children(snap))):      # a node before the one that holds it
        which = identity(node)
        if any(says_text(kid) or (identity(kid) in fresh and identity(kid) in written) for kid in kids) or (not kids and says_text(node)): written.add(which)
        elif which in named and which in old and which in fresh: marked.add(which); written.add(which)
    marked |= {which for which in named - fresh if old.get(which, {}).get(NAMED_WHILE_EMPTY)}
    nodes = [with_mark(node, identity(node) in marked, NAMED_WHILE_EMPTY) for node in snap['nodes']]
    if any(node is not was for node, was in zip(nodes, snap['nodes'])): put_in_place(snap, nodes)


def keep_rendered_without_text(before, snap):
    """Mark each node of `snap`, the tree read after `before` of the same document, that NVDA rendered again and wrote no text in (`RENDERED_WITHOUT_TEXT`, rules.md `blank-after-reused`).
    A child it reuses is a reference with no text yet (`gecko_ia2.cpp:585`, `addReferenceNodeToBuffer`), so such a node has a length of 0 as its render ends, and one that is interactive, a separator, or has a name or a
    description gets a space after its last child (1315-1324; which of them it is, is asked where it is written, `emu/standin.py` `Builder.fill`). The reused children are put back round that space (`storage.cpp`
    `replaceSubtrees`), which is a line of its own until the node is rendered again with text that is not reused."""
    if is_loading(before) or is_loading(snap): return
    old, fresh = by_identity(before), rendered_again(before, snap)
    holding_text, marked = set(), set()
    for node, kids in reversed(list(platform_children(snap))):      # a node before the one that holds it
        which = identity(node)
        if any(has_text_in_this_render(kid, fresh, holding_text) for kid in kids): holding_text.add(which)
        elif kids and which in old and which in fresh: marked.add(which)
    marked |= {which for which, node in old.items() if node.get(RENDERED_WITHOUT_TEXT) and which not in fresh}
    nodes = [with_mark(node, identity(node) in marked, RENDERED_WITHOUT_TEXT) for node in snap['nodes']]
    if any(node is not was for node, was in zip(nodes, snap['nodes'])): put_in_place(snap, nodes)


def has_text_in_this_render(node, fresh, holding_text):
    """Whether `node` gives the one that holds it any text, white space too (`getLength`), as NVDA renders that one again. A text is the holder's own and is always written; a reused node has none yet."""
    if node['role'] == 'staticText': return bool(node.get('name'))
    return identity(node) in fresh and (identity(node) in holding_text or writes_when_empty(node))


def writes_when_empty(node):
    """Whether NVDA writes something for a node it renders that holds no text: a name, a value, or the space of one that is interactive, described, a separator or a cell."""
    interactive = is_click(node) or any(node.get('state', {}).get(state) for state in ('focusable', 'linked', 'editable', 'disabled'))
    return interactive or node['role'] in WRITTEN_EVEN_WHEN_EMPTY or any(node.get(key) for key in ('name', 'description', 'value'))


def says_text(node):
    """Whether what NVDA writes of a node on its own, without what it holds, is more than space: its text, or the name of one it says by its name."""
    return (node['role'] == 'staticText' or node['role'] in ALWAYS_RENDERED_AGAIN) and bool((node.get('name') or '').strip())


def rendered_alone(before, snap):
    """By `identity`, the nodes of `snap` that NVDA rendered alone, now or before: those an event names with nothing above them rendered again, and those of `before` so marked that nothing has rendered since."""
    old, now, places = by_identity(before), by_identity(snap), platform_places(snap)
    fresh = rendered_again(before, snap)
    named = with_invalid_parents(changed_nodes(before, snap), old, now, places)
    roots, under = set(), set()      # `under`: the nodes between a render's root and what was named in it, which are rendered again with it (`markNodeAsNonreusableIfInAncestor`, backend.cpp)
    for which in named & fresh:
        chain = [which]
        while chain[-1] in places: chain.append(places[chain[-1]][0])
        top = max((at for at, node in enumerate(chain) if node in fresh), default=0)
        under.update(chain[:top])
        if top == 0: roots.add(which)
    carried = {which for which, node in old.items() if node.get(RENDERED_ALONE) and which in now} - fresh - under
    return carried | roots


def unread_words(was, node):
    """{property: the buffer's value} where the buffer that read `was` has other words than `node`, the same node read now."""
    held = as_buffered(was)
    return {key: held.get(key) for key in KEPT_WORDS if held.get(key) != node.get(key)}


def as_buffered(node):
    """`node` as NVDA's buffer has it; `node` itself where that is as the browser has it."""
    if BUFFERED not in node: return node
    told = {key: value for key, value in node.items() if key != BUFFERED and key not in node[BUFFERED]}
    return {**told, **{key: value for key, value in node[BUFFERED].items() if value is not None}}


def window_bottom(snap): return scrolled_to(snap) + (snap.get('viewport') or {}).get('clientHeight', 0)


def added_below_the_window(old, snap):
    """Whether a node of the page's own document that is below its window says `click` and did not in `old`, the tree before by `identity`: a listener that no scroll of the page brought. Not one found before to be the
    scroll's, which says `click` anew at each read."""
    bottom = window_bottom(snap)
    was_without = lambda node: identity(node) in old and not is_click(old[identity(node)]) and not old[identity(node)].get(BROUGHT_BY_THE_SCROLL)
    return any(is_click(node) and node.get('location', {}).get('top', 0) >= bottom and was_without(node) for node in of_the_page(snap['nodes']))


def of_the_page(nodes):
    """Those of the tree's nodes, listed depth first, that no frame holds: a frame's are placed in its own document's coordinates, which the page's window says nothing of."""
    frame_depth = None
    for node in nodes:
        if frame_depth is not None and node['depth'] > frame_depth: continue
        frame_depth = node['depth'] if node['role'] == 'iframe' else None
        yield node


def reached_by_the_scroll(before, was, snap):
    """Whether the node that `was` in `before` was below the window there and `snap` is of the page scrolled down to it."""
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


def is_click(node): return node.get('defaultActionVerb') == 'click'      # the one action NVDA speaks of (`virtualBuffers/gecko_ia2.py:148-149`)


def identity(node):
    """What makes a node of two trees one object to NVDA. A frame's nodes are numbered anew at each read (frame_listening.py `_read_frame`), so a `uid` alone can pass to another element. A node with no element is
    told from the one that replaced it by Chromium's id (`axId`): its `uid` is its place."""
    return node['uid'], node.get('backendId') or node.get('axId')


def by_identity(snap): return {identity(node): node for node in snap['nodes']}


def rendered_again(before, snap):
    """The nodes of `snap`, by `identity`, that NVDA's buffer of `before` renders again, or for the first time: those an event names, those new to it, and those it does not reuse when it renders their parent."""
    return once_for(before, snap, 'fresh', lambda: work_out_rendered_again(before, snap))


def work_out_rendered_again(before, snap):
    old, now, was_in, is_in = by_identity(before), by_identity(snap), platform_places(before), platform_places(snap)
    new = now.keys() - old.keys() | {which for which, node in now.items() if which in old and old[which].get('ariaHidden') and not node.get('ariaHidden')}      # what `aria-hidden` kept out of the buffer is new to it (`without_aria_hidden`)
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
    return once_for(before, snap, 'changed', lambda: work_out_changed_nodes(before, snap))


def work_out_changed_nodes(before, snap):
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
    return once(snap, 'places', lambda: {identity(kid): (identity(node), identity(kids[at - 1]) if at else None) for node, kids in platform_children(snap) for at, kid in enumerate(kids)})
