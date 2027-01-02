"""The predictor (predictor.py): what the predictor holds of one page, and the constants several parts of it read."""
from dialog_events import DialogLog
from .trees import trees_since

SETTLE_MS = 400      # an event of the page that no later tree has come to answer, after this long, is answered with the tree there is
LATE_FOCUS_MS = 1500      # how long after a focus move it may be told: cdp.py holds it that long at most for the browser's answer (`Resolution.WAIT`), and trees read meanwhile can come first
KEPT_TREES = 16      # the most trees of a document a page keeps for a focus move or for a key, however fast the page changes
TREES_OF_A_FOCUS = 6      # those kept beside them of a move held for a reading that is due later: the one in force at the focus and the next, in which the page is first still


def kept_for_a_key(trees, snap):
    """`trees` with `snap` added, as far back as a key that is still to be told may need one: the one in force LATE_FOCUS_MS before `snap` and every one after it, KEPT_TREES at most."""
    return trees_since((*trees, snap), snap['t'] - LATE_FOCUS_MS)[-KEPT_TREES:]


class Page:
    def __init__(self, uid):
        self.uid = uid; self.last = None; self.root_uid = None; self.url = None; self.spoke_load = False; self.focus_uid = None; self.focus_name = None; self.focus_stale_before = None; self.focus_sampled = None      # `focus_name`: what the browser named the focused node once it had the focus, where that stands for the tree's (`named_on_focus`), and `focus_stale_before` the time of the move where the tree had another (`named_while_focused`); `focus_sampled`: the focus last moved by the tree's own focus (`sampled_focus`), `'told'` or `'silent'`, and the page's `focusin` for that element is still to come
        self.alerts = set(); self.frames = {0}; self.alerts_read_to = 0      # the alerts of the last loaded tree and the frames it held, and the time up to which trees answer for an alert that appeared (`alert_the_new`)
        self.unseen_alerts = []      # alerts the page script saw appear, and no tree read since has shown (`say_unseen_alerts`)
        self.said_alerts = []      # those of them that were said from their words, until a tree read after they appeared has come (`alert_the_new`)
        self.observed = set(); self.swept = {}; self.reports_focus = False; self.sweep_wanted = None; self.state = None
        self.load_told = False      # whether a tree of the loaded document has come with the note of its load (`before_the_load_handlers`, snapshots.py)
        self.remembered = None      # the language NVDA last said for this page (`in_the_language_of`); None before it has said anything, which is NVDA's own
        self.dialogs = DialogLog()      # the dialogs the page opened and closed while it was walked, as the fleet's capture records them (dialog_events.py); told when the document or the run ends
        self.later_sweeps = 0      # the walks scheduled for states other than a load, against PAGE_SWEEP_LIMIT
        self.passed = None      # a tree of the same load read scrolled to another depth than `low`: what both have at one place in the window is fixed in it (`stays_in_the_window`)
        self.low = None      # the loaded tree of the document's `load` read furthest down the page before the test's first key: the sweep of the `load` adds what it shows (`with_what_scrolling_shows`)
        self.keys_since = 0; self.modal_dialogs = set()      # the time from which a key is of this document (0 for the page's first: a test can be faster than the first tree), and the dialogs seen to be `aria-modal` (`dialog_read_from`)
        self.moved_during_read = {}; self.focused_dialogs = {}      # by a tree's `t`, the focus move made while it was read (`focus_moved_during`); by a dialog's uid, when the first tree with the focus in it had been read (`rooted_record`)
        self.quiet = None      # the tree the document's `load` was swept from when it went quiet, as `Quiet`: a tree after it that lists differently is swept again (`late_tree`)
        self.window = None      # the reading of the last stop told that says where the page's window stood (off_screen.py `window_read`)
        self.asked = None      # the call of `readListsAsNvda` that is not over (asked.py)
        self.quiet_at_keyed_tree = None      # `quiet` as a tree read for a key left it, and when that read ended: (`Quiet`, ms). The key's own report may come after its tree, and takes it (`rest_at_the_key`)
        self.at_top = None; self.scrolled_at = None      # the last tree of the document read before the page was first scrolled, a loading one too, and the time of the first tree read scrolled (`unmet_walking_up`)
        self.late_sweeps = 0      # the times the load has been swept again, against LATE_SWEEPS and LATE_GROWTH_SWEEPS
        self.trees = []      # the loaded trees of the current document that a focus move may still be answered from, in the order they were read
        self.first_read_end = None      # when the read of the current document's first tree ended: from then on a tree of it was in force, whether or not it is still kept
        self.held = []      # the trees whose focus is the document's first, held back (`sampled_focus`) until the page's own event answers it: (tree, time), one for each focus they show
        self.tab_target = None      # the node NVDA's Tab sends the focus to from its caret (`tab_from_the_caret`), `{'uid', 't', 'nth', 'doc'}` (the last three the key's), until the browser's focus move for that Tab arrives
        self.heard_doc = None      # the document (`doc`, cdp.py) of the last key or focus move that was answered on this page (`page_typed_on`)
        self.focus_unknown = False      # the focus moved to an element the browser never named (`lose_unanswered`), and NVDA has not followed it
        self.left_by_escape = None      # the node whose focus mode an `Escape` left (`note_escape`), until the next focus move
        self.stepped_over = None      # the browser's stop that NVDA's override replaced, `(tree, node, event)`, until the test acts on it or the focus moves again
        self.nvda_focus = None      # the node NVDA's Tab focused while the browser's focus stayed on the document, as the page cancels the test's own Tab (`take_nvdas_focus`), until a `focusin` moves the focus
        self.caret_top = None      # the Control+Home (the `keydown` event) that put NVDA's caret at the top (`note_caret_to_top`), until the focus moves or an override goes from there
        self.top_said = None      # what NVDA's Control+Home said, `{'t', 'tree'}`: a document built anew is told it too, until a stop is told (`say_the_top_again`)
        self.tab_at = None      # the time of the last key, where it was a plain Tab: a `focusin` soon after it is that Tab's move (`move_focus`)
        self.tab_stop = None      # the last stop, where the Tab before the next key moved the focus to it and the page may yet take it away (`tell_focus_left`), `{'t', 'doc'}`
        self.silent_tab = None      # a Tab whose `focusin` has not come (`tell_silent_tab`), `{'t', 'nth', 'doc', 'shift', 'tree'}`: `tree` is the first one whose read began at the key's millisecond or later
        self.first_stop = None      # the stop of a Tab past the last one that waits for the next Tab's `focusin`, `{'tree', 'node', 't'}` (`arrive_or_tell_the_first_stop`)


NEXT_MOVE = 'next move'      # what `Predictor.answer` says of a focus move that waits for the page's next one to be heard (`tree_that_shows`)
SCROLLING = 'scrolling'      # what `Predictor.answer` says of a focus move that waits for the browser to have scrolled
