"""The predictor: `off screen` of a focused element that a box cuts off (A11-1039, 19090)."""
from .off_screen import SCROLL_SETTLED_MS, is_off, out_of_view
from .trees import trees_around, node_of


def cut_off(trees, node, event):
    """Whether `node` is off the screen for a box that cuts it off, whatever the page scrolled.

    A box of one side at the edge of a box that clips it (`cutAtEdge`, `page_dom.Dom.cut_at_edge`) that the tree still has `offscreen` (none of its children shows it) is one for its shape: no scroll changes it,
    and a tree before the move is not needed.

    An element that the page saw cut off whole by a box above it at the frame after the focus (`cutOff`, page_script.py `LISTENER`) is off the screen where the tree after the move has it off the screen or clipped
    too. The trees alone cannot say: one read later looks the same for an element the box had let through."""
    if node.get('cutAtEdge') and is_off(node): return True
    if not event.get('cutOff'): return False
    _, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    now = None if after is None else node_of(after, node['uid'])
    return now is not None and out_of_view(now)
