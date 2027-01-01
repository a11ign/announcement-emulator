"""The predictor (predictor.py): the keys a test presses and types."""
from .clock import is_time
from .trees import focus_node, is_invisible, holding, read_by

KEY_READS = frozenset(('keydown', 'keyup'))      # why a tree was read (cdp.py `why`): the test pressed a key
LOAD_READS = frozenset(('installed', 'loadComplete', 'pageshow', 'readystatechange'))      # why a tree was read: the document loaded, which a quick test's first key can be merged with in one read


def read_for_a_key(snap):
    """Whether a tree was read because the test pressed a key, and for no load of the document. What the page draws from there is of the test's own making and is not the page as it loaded (A11-609): no tree from the first
    such one is part of a state, and the load of a page that never goes quiet before the first key (a carousel, a clock, a widget that keeps drawing) is swept from the last tree before it, and not, as it was, from the tree
    after the test's last key, which the readings' timing decided (A11-740)."""
    why = snap.get('why') or ()
    return not KEY_READS.isdisjoint(why) and LOAD_READS.isdisjoint(why)


MODIFIER_KEYS = frozenset(('Shift', 'Control', 'Alt', 'Meta'))


def is_press(event):
    """Whether an event is a key the test pressed (a modifier alone is none)."""
    return event['e'] == 'keydown' and event.get('key') not in MODIFIER_KEYS


def came_after(event, earlier):
    """Whether the page's `event` came after its key or focus move `earlier` (A11-1224). The time decides where it differs. In one millisecond the order they were heard in decides (`nth`, `on_page_event`), which is the order
    the page made them in (cdp.py `_deliver`). A frame's events (no `doc`) are stamped by another clock reading than the top's, and `event` is then taken for the later one, as it is where neither was numbered.
    So `not came_after(event, other)` asks the strict question, whether `other` came after `event`: a tie that no order decides is then no."""
    if event['t'] != earlier['t'] or event.get('doc') is None or earlier.get('doc') is None: return event['t'] >= earlier['t']
    return event.get('nth', 0) >= earlier.get('nth', 0)


def heard_order(event):
    """What sorts a page's keys and focus moves into the order the page made them in (`came_after`)."""
    return event['t'], event.get('nth', 0)


def keys_pressed(heard, page_uid, since, t):
    """The keys the test pressed on the page (a modifier alone is none) between the start of its state (`since`) and the start of a tree's read (`t`)."""
    return [e for e in heard if is_press(e) and e.get('page') == page_uid and since <= e['t'] < t]


def turn_ended(heard, event):
    """The time of the first key (a modifier alone is none) or focus move that the page of the focus move `event` tells after it, or None: until then the element the move went to still had its turn."""
    after = (h['t'] for h in heard if h.get('page') == event.get('page') and not came_after(event, h) and (h['e'] == 'focusin' or is_press(h)))
    return min(after, default=None)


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


def read_over_the_move(snap, event):
    """Whether `snap` was being read when the page told the focus move `event`, and has the focus on the very element that took it: it shows the page after the move, though it is dated before it. Waiting for a tree
    dated after the move would tell it from one read after the test's next key, by which the page may have taken back what it showed on focus (A11-889)."""
    if event['e'] != 'focusin' or event.get('backendNodeId') is None or not snap['t'] <= event['t'] <= snap['t'] + snap.get('ms', 0): return False
    focused = focus_node(snap)
    return focused is not None and focused.get('backendId') == event['backendNodeId']


def move_shown(heard, page_uid, snap):
    """The time of the page's last focus move that `snap` shows though it is dated before it (`read_over_the_move`), else None."""
    return max((e['t'] for e in heard if e.get('page') in (None, page_uid) and read_over_the_move(snap, e)), default=None)


def tree_has_come(page, event, t, behind):
    """Whether the tree that answers `event` is there, by the trees read up to `t`: the first dated at or after it, or for a focus move with none of the page's events waiting ahead of it (`behind`) the one being read
    as it happened (`read_over_the_move`)."""
    if event['t'] <= t and event['t'] <= page.last['t']: return True
    return not behind and read_over_the_move(page.last, event)


def read_as_it_happened(trees, event):
    """(the tree that was being read as the focus move `event` was made and shows it (`read_over_the_move`), the tree read after it), or None. `trees` in the order they were read."""
    return next(((over, after) for over, after in zip(trees, trees[1:]) if read_over_the_move(over, event)), None)


def next_focus_move(heard, event):
    """The page's first focus move after `event`, of those heard so far, or None."""
    return next((h for h in heard if h['e'] == 'focusin' and h.get('page') == event.get('page') and not came_after(event, h)), None)


def focus_has_left(snap, event):
    focused = focus_node(snap)
    return focused is None or focused.get('backendId') != event.get('backendNodeId')


def tree_before_the_key(page, key):
    """The last tree the page was at rest in as the test pressed `key`, or None: one whose read had ended by then, and not for a key. A read the key came during may show what the key did (A11-1079: 18514, a Tab's scroll)."""
    return next((tree for tree in reversed(page.trees) if read_by(tree, key['t']) and not read_for_a_key(tree)), None)


TAB_FOCUS_MS = 200      # a focus this soon after a Tab is the Tab's (the page tells it within some 20 ms)
CHANGES_A_NUMBER = ('ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Backspace', 'Delete')      # keys that change a field's value and are not typed characters


def tabbed_to(heard, move):
    """Whether the focus move `move` was a Tab's, and the value it selected is still the field's. `heard` is the page's keys and focus moves as they arrived: the last key before `move` is a Tab (with no Ctrl, Alt or Meta) no more than
    TAB_FOCUS_MS before, no other focus move came between them (a click, a handler that sends the focus on), and no key since has changed a number without typing it."""
    keys = [e for e in heard if e['e'] == 'keydown']
    last = max((e for e in keys if came_after(move, e)), key=heard_order, default=None)
    if last is None or not is_tab(last) or move['t'] - last['t'] > TAB_FOCUS_MS: return False
    if any(e['e'] == 'focusin' and came_after(e, last) and not came_after(e, move) for e in heard): return False
    return not any(not came_after(move, e) and e.get('key') in CHANGES_A_NUMBER for e in keys)


TYPING_KEPT = 64      # of the keys and focus moves of a page, the newest (`note_typed`): what a focus move that still waits is answered against is a few seconds old at most


def note_typed(typed, event):
    """Keep, of a page's events, the time (and document) of each printable key typed into an editable field (what `on_key` echoes) and of each focus move, in `typed` under the page: `typed_after` reads which key came right after a focus move. A reading that such a key ended (`typedNext`) stands for the key, which is heard after it."""
    kind = 'focus' if event.get('e') == 'focusin' else 'key' if is_typing(event) or event.get('typedNext') else None
    if kind is None or not is_time(event.get('t')): return
    line = typed.setdefault(event.get('page'), [])
    line.append((event['t'], kind, event.get('doc'), event.get('nth', 0)))
    del line[:-TYPING_KEPT]


def is_typing(event):
    return event.get('e') == 'keydown' and not (event.get('ctrl') or event.get('alt') or event.get('meta')) and len(event.get('key') or '') == 1 and bool((event.get('at') or {}).get('editable'))


def typed_after(typed, event):
    """The time of the key the test typed into the field `event` moved the focus to, or None: the first thing the page's events show after the move is a printable key of the same document, and not another focus move (the element then lost the focus before any key)."""
    after = sorted((entry for entry in typed.get(event.get('page'), ()) if not came_after(event, {'t': entry[0], 'doc': entry[2], 'nth': entry[3]})), key=lambda entry: (entry[0], entry[3]))
    if not after or after[0][1] != 'key': return None
    doc = after[0][2]
    return after[0][0] if doc is None or event.get('doc') is None or doc == event['doc'] else None


def is_tab(key):
    return key.get('key') == 'Tab' and not (key.get('ctrl') or key.get('alt') or key.get('meta'))


ASKED_AFTER_MS = 100      # the soonest the fleet presses NVDA+Tab after a Tab: its walk first waits for the scroll and the focused box to hold still that long (screenreader-worker `SCROLL_STABLE_MS`, clean-capture.ts; `pressTabAndObserve`, capture-probes.ts). No record holds when NVDA+Tab was pressed


def passed_focus_moves(heard, event):
    """The focus moves that the focus move `event` shows to be no stop of a walk, each with the move the focus went on to. One Tab press is one stop (A11-1054), a rule of the agreement measure and not of what
    NVDA says: Tab moves the focus once (`FocusController::AdvanceFocus`, focus_controller.cc:2109 at 159, :2124 at 160), and the fleet records what NVDA+Tab says after it, which names where the focus rests,
    so a focus passed on before the fleet can have asked (`ASKED_AFTER_MS`) is no stop.
    `heard`: the page's keys and focus moves, `event` among them, in any order. Only the moves of one press in the top document count: a frame's say no document, and its keys and focus moves are stamped by
    another clock reading than the top's, so that the next press's move can be dated before its key."""
    keys = sorted((e for e in heard if e['e'] == 'keydown' and e.get('key') not in MODIFIER_KEYS), key=heard_order)
    before = [key for key in keys if came_after(event, key)]
    if not before or not is_tab(before[-1]): return []
    press, following = before[-1], keys[len(before):]
    doc = press.get('doc')
    of_the_press = lambda move: came_after(move, press) and move['t'] <= press['t'] + ASKED_AFTER_MS and not (following and came_after(move, following[0]))
    pressed = sorted((e for e in heard if e['e'] == 'focusin' and doc is not None and e.get('doc') == doc and of_the_press(e)), key=heard_order)
    at = next((n for n, move in enumerate(pressed) if move is event), None)
    if at is None or len(pressed) < 2: return []
    passed = at if at + 1 < len(pressed) else at - 1      # `event` was passed on, or else it shows that the one before it was
    return [(pressed[passed], pressed[passed + 1])]
