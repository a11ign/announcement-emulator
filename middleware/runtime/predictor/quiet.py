"""The predictor (predictor.py): what a quiet page held."""
import collections
from .trees import scrolled_to, listed_signature
from .modals import behind_a_modal_dialog, focused_dialog_uid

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
