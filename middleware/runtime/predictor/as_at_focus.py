"""The predictor (predictor.py): the tree put back as it was at the focus."""
import re
from .trees import node_of, node_of_element, trees_since, tree_in_force
from .off_screen import out_of_view

NUMBER = re.compile(r'[-+]?(\d+(\.\d*)?|\.\d+)([eE][-+]?\d+)?')      # what a number field's value can be, as the browser keeps it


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
    """`snap` with the tab `uid` selected, where the browser selects it for having the focus (tree_sets.py `tabs_selected_by_focus`)."""
    n = node_of(snap, uid)
    if not n.get('selectsOnFocus'): return snap
    return dict(snap, nodes=[dict(m, selected=True) if m is n else m for m in snap['nodes']])


def shown_on_focus(event):
    """True where the page's `focusin` says the element was shown as it took the focus (page_script.py `LISTENER`, `shown`), else None: a `false`, an unread `null` and a recording with no such field are all left to the tree."""
    return True if (event or {}).get('shown') is True else None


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
    of the read what was not there when NVDA spoke (A11-991). It grew after the focus where the tree in force at the move holds as many elements of the element's kind as the page counted at the focus (`ofKind`, page_script.py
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
