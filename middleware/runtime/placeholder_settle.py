"""A placeholder the page clears a moment after the focus (A11-778, the Towson shape: `onfocus="setTimeout(() => this.placeholder = '', 80)"`).

The fleet's NVDA reads a field after the page's timer has run, so it says `edit, focused, blank`; a stop told from the tree read at the focus says the placeholder first. A stop on a node that has a placeholder
therefore waits for the first tree read `PLACEHOLDER_SETTLED_MS` after the move, the way a move to an element off the screen waits for the browser's scroll (`predict.SCROLLING`), and takes **only the placeholder**
from that tree (A11-660's broader later state was dropped by the keep rule).

`predict` imports this module, so this module imports `predict` inside the functions that need it (as sweeper.py does), and loads on its own."""

PLACEHOLDER_SETTLED_MS = 320      # a tree read this long or longer after a move shows what a page's timer did to the placeholder: the fleet's NVDA read a field cleared this late as blank (results/dev-loop/pass-a11-778.md); under predict.SETTLE_MS


def wants_placeholder(node, event):
    """Whether a move is one a later placeholder is laid over: the node has a placeholder that is not its name (a field named by its placeholder says nothing of it, and its name is not laid over), and the event names the
    DOM node (a later tree that no longer has it could not be asked for it by name, as in `waits_for_scroll`)."""
    return bool(node.get('placeholder')) and node.get('nameFrom') != 'placeholder' and event is not None and event.get('backendNodeId') is not None


def waits_for_placeholder(trees, node, event):
    """Whether a focus move waits for a tree that shows the page `PLACEHOLDER_SETTLED_MS` after it: the node has a placeholder, and no tree has been read that long after the move (`wants_placeholder`). A node with no placeholder has nothing to wait for."""
    if not wants_placeholder(node, event): return False
    import predict
    return predict.trees_around(trees, event['t'], PLACEHOLDER_SETTLED_MS)[1] is None


def placeholder_on_focus(trees, node, event):
    """The fields to lay over the focused node: `{}` where the first tree read `PLACEHOLDER_SETTLED_MS` after the move has the same placeholder as `node` (or no tree has been, or it does not have the node),
    else that tree's placeholder, and `placeholder: None` where the node has none there (the fields of `focused_on`'s `described`; a node with no placeholder is told as it is). Nothing else of the later tree is taken."""
    if not wants_placeholder(node, event): return {}
    import predict
    later = predict.trees_around(trees, event['t'], PLACEHOLDER_SETTLED_MS)[1]
    now = None if later is None else predict.node_of(later, node['uid'])
    if now is None or now.get('placeholder') == node.get('placeholder'): return {}
    return {'placeholder': now.get('placeholder')} if now.get('placeholder') else {'placeholder': None}
