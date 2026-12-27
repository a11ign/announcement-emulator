"""The predictor (predictor.py): the rule of `off screen`, what decides it (A11-1048; docs/rules.md `off-screen`). The boxes it asks of are `page_dom.Dom`'s, which runs this module on the capture side too.

*When* NVDA reads it: a Tab stop's words are NVDA+Tab's, so the state is the one the browser has when NVDA+Tab is pressed, after it has scrolled to the element and the page's handlers have run. No other reason
says it (NVDA `source/controlTypes/processAndLabelStates.py:62`; `source/IAccessibleHandler/__init__.py:227` takes it from MSAA's STATE_SYSTEM_OFFSCREEN).

*What* Chromium calls off screen: `ax_platform_node_win.cc:8134` sets that state from `BrowserAccessibility::IsOffscreen` (`browser_accessibility.cc:936`), which is `AXTree::RelativeToTreeBounds` with clipping
(`ax_tree.cc:995-1143`, the same in 159 and 160): each box the element is measured from that clips cuts it down to what they share, the window last; where they share nothing the box is put as a strip of 1 pixel
at the edge it is past and is off screen; a box of no size takes its children's, else it is off screen. A frame's boxes are composed out of the frame (`browser_accessibility.cc:869-903`).

The first half below is *what*, over one DOMSnapshot's boxes (`page_dom.Dom`): an approximation of that walk, which the generated pages of `test_a11_1030_off_screen.py` hold against Chromium, with each place
they differ named there. The second is *when*: Foresay's trees are read at other times than NVDA+Tab, and each case says which source line it stands for.
"""
from .trees import same_view, trees_around, node_of

# ------------------------------------------------------------------------------------------------ what: one tree

UNCLIPPING_DISPLAYS = ('inline', 'contents', 'table-row', 'table-row-group', 'table-header-group', 'table-footer-group')      # `overflow` does not apply to such a box

def is_point_box(bounds):
    """Whether a box has neither width nor height."""
    return bounds[2] <= 0 and bounds[3] <= 0


def is_offscreen(bounds, viewport, focusable=False, pinned=False):
    """Whether a box (DOMSnapshot's, in page coordinates) lies wholly outside the viewport the page is scrolled to, or, for a node that can take the focus, is a point: a box of neither width nor height (a visually hidden button of 0x0 is off screen wherever it stands; the fleet does not say it of a box that has one side, and nothing is known of a node the focus cannot reach, A11-740).
    Above and left of the viewport is judged by the page's start: a box there is off the screen. A `pinned` box, which no scroll moves (`Dom.is_pinned`), is judged by the window the page is scrolled to on all four sides (A11-902).

    Stands for `ax_tree.cc:1066-1100` against the window alone; above and left of it, `element.cc:9048/9232` scrolls a focused element into view."""
    if not (bounds and viewport): return False
    if focusable and is_point_box(bounds): return True
    page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
    left, top = (page_x, page_y) if pinned else (0, 0)
    return bounds[1] + bounds[3] < top or bounds[1] > page_y + viewport.get('clientHeight', 1e9) or bounds[0] + bounds[2] < left or bounds[0] > page_x + viewport.get('clientWidth', 1e9)


def shown_by_children(node, element, children, viewport, pinned=False):
    """Whether a box of no width or no height is on the screen through what it holds: Blink places a node with an empty box where its children are (`AXTree::RelativeToTreeBoundsInternal`, the union of their boxes, Chromium
    159 and 160), so a link of 0x0 around an image is where the image is, and is not off screen. A node whose children have no box either is left as `is_offscreen` says of it, and so is one whose own element
    (`element`, of DOMSnapshot) cuts off what it holds: the visually hidden button of 0x0 with its overflow hidden (A11-740). A `pinned` node's children are judged as it is (`is_offscreen`).

    Stands for `ax_tree.cc:1006-1022`."""
    box = node.get('location')
    if not box or (box['width'] > 0 and box['height'] > 0) or clips(element): return False
    boxes = [b for b in (child.get('location') for child in children) if b and b['width'] > 0 and b['height'] > 0]
    if not boxes: return False
    left, top = min(b['left'] for b in boxes), min(b['top'] for b in boxes)
    return not is_offscreen([left, top, max(b['left'] + b['width'] for b in boxes) - left, max(b['top'] + b['height'] for b in boxes) - top], viewport, pinned=pinned)


def clips(element):
    """Whether an element's box cuts off what it holds: its `overflow` is not visible, and `overflow` applies to it (it does to an <svg>, which is replaced, though its box be an inline one)."""
    style = element.get('style', {})
    applies = element.get('tag') == 'svg' or style.get('display') not in UNCLIPPING_DISPLAYS
    return applies and any(overflows(style))


def overflows(style):
    """For `overflow-x` and `overflow-y`, whether the value cuts off what overflows that way."""
    return [style.get(axis) not in (None, 'visible') for axis in ('overflow-x', 'overflow-y')]


def clips_both_ways(element): return all(overflows(element.get('style', {})))


def common_area(boxes):
    """(left, top, right, bottom) of what every box (left, top, width, height) covers: empty where right <= left or bottom <= top."""
    return (max(x for x, _, _, _ in boxes), max(y for _, y, _, _ in boxes), min(x + w for x, _, w, _ in boxes), min(y + h for _, y, _, h in boxes))


def element_off_screen(dom, backend, viewport, focusable):
    """Whether the element of a node is off the screen (`is_offscreen`, of the box and the pinning it has). A point that a box above it gives a side to (`widened_by_clipper`) is judged by where it stands.
    So is a node the focus can reach whose clipping boxes leave nothing of it in the window (`left_outside`), and one whose box has one side and stands at an edge of a box that clips it (`cut_at_edge`).

    Stands for `ax_tree.cc:995-1143`."""
    if focusable and (left_outside(dom, backend, viewport) or cut_at_edge(dom, backend)): return True
    box = dom.screen_box(backend, focusable)
    if focusable and box and is_point_box(box) and widened_by_clipper(dom, backend): focusable = False
    return is_offscreen(box, viewport, focusable, dom.is_pinned(backend))

def widened_by_clipper(dom, backend):
    """Whether Chromium gives a side to the box of an element that has neither width nor height, so that it does not call it off screen for having no size (`sides_given`): a box with one side is not a point
    (18116's links at the top of a carousel, 18659's radios past the height of their section). With both sides given, the box lies outside the clipping box and is off screen.

    Stands for the strip of `ax_tree.cc:1066-1083`."""
    across, down = sides_given(dom, backend)
    return across != down

def cut_at_edge(dom, backend):
    """Whether Chromium gives an element's box the one side it lacks (`sides_given`): it is then not empty and still meets no part of the box that clips it, so it is off screen wherever the page is scrolled
    (19090's links of 1080x0, flush with the top of their slide's track)."""
    box = dom.get(backend).get('bounds')
    if not box or (box[2] > 0) == (box[3] > 0): return False
    across, down = sides_given(dom, backend)
    return down if box[2] > 0 else across

def sides_given(dom, backend):
    """For the width and the height, whether Chromium would give the side to an empty box of this element (`AXTree::RelativeToTreeBoundsInternal`, Chromium 159 and 160): for each box above that clips what it
    holds, a position at or past one of its edges is given 1 pixel there. The position is compared as Chromium compares it: measured from where that box is measured from, against the box's own size. The
    document's own edges are left out: its width holds a scroll bar that the snapshot does not give (18608)."""
    x, y = dom.get(backend)['bounds'][:2]
    across = down = False
    number = dom.offset_container(backend)
    while number is not None:
        holder, outer = dom.get(number), dom.offset_container(number)
        if clips(holder):
            left, top = dom.get(outer)['bounds'][:2] if outer is not None else (0, 0)
            width, height = holder['bounds'][2:]
            across = across or not 0 < x - left < width
            down = down or not 0 < y - top < height
        number = outer
    return across, down

def node_shown_by_children(dom, node, backend, children, viewport):
    """Whether the children of a node whose box has no size put it on the screen (`shown_by_children`), which they do not where the boxes that clip it leave nothing in the window."""
    if node['state'].get('focusable') and left_outside(dom, backend, viewport): return False
    return shown_by_children(node, dom.get(backend), children, viewport, dom.is_pinned(backend))

def left_outside(dom, backend, viewport):
    """Whether the boxes that clip the element leave nothing of it in the window: the part of its box inside them, or, where there is no such part, the part of the page they show, lies outside the window or only
    touches its edge (18145: links behind a box of 1x1 at (-1, -1)). False for an element nothing clips, and for one with no width or height, which `is_offscreen` judges by its own box. False too where a box above it
    has no width or height (`clippedBy` says of it) or clips one way only.

    Stands for `ax_tree.cc:1029-1100`: the clipping boxes, the window last."""
    box = dom.clipped_extent(backend)
    found = list(dom.clippers(backend)) if box and viewport else []
    if not found or not all(width and height and clips_both_ways(dom.get(number)) for number, (_, _, width, height) in found): return False
    shown = common_area([bounds for _, bounds in found])
    part = max(shown[0], box[0]), max(shown[1], box[1]), min(shown[2], box[2]), min(shown[3], box[3])
    left, top, right, bottom = part if part[2] > part[0] and part[3] > part[1] else shown
    page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
    start_x, start_y = (page_x, page_y) if dom.is_pinned(backend) else (0, 0)
    return right <= start_x or bottom <= start_y or left >= page_x + viewport.get('clientWidth', 1e9) or top >= page_y + viewport.get('clientHeight', 1e9)


# ------------------------------------------------------------------------------------------------ when: which tree NVDA+Tab saw

def off_screen_at_stop(trees, node, event):
    """Whether NVDA says `off screen` of the stop `node`, moved to by `event`: the one question the predictor asks of this rule about a stop. A box of one side that a box above it cuts off is so for its shape
    (`cut_off`), and every other is told by where it stood when NVDA+Tab was pressed (`stays_off_screen`)."""
    return cut_off(trees, node, event) or stays_off_screen(trees, node, event)


def cut_off(trees, node, event):
    """Whether `node` is off the screen for a box that cuts it off, whatever the page scrolled (`ax_tree.cc:1058-1100`).

    A box of one side at the edge of a box that clips it (`cutAtEdge`, `cut_at_edge`) that the tree still has `offscreen` (none of its children shows it) is one for its shape: no scroll changes it,
    and a tree before the move is not needed.

    An element that the page saw cut off whole by a box above it at the frame after the focus (`cutOff`, page_script.py `LISTENER`; A11-1039) is off the screen where the tree after the move has it off the screen or clipped
    too. The trees alone cannot say: one read later looks the same for an element the box had let through."""
    if node.get('cutAtEdge') and is_off(node): return True
    if not event.get('cutOff'): return False
    _, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    now = None if after is None else node_of(after, node['uid'])
    return now is not None and out_of_view(now)


def view_moved(before, after):
    """Whether a node that both trees have is off the screen in one and on it in the other: the page was scrolled between them. The tree does not say where the page is scrolled to (the document's `scrollX` and `scrollY`
    are not read), only which nodes are in the viewport.

    Stands for Blink's scroll on focus (`element.cc:9048/9232`, 159/160): a scroll between the trees is the browser bringing something into view."""
    off = lambda n: bool(n.get('state', {}).get('offscreen'))
    was = {n['uid']: off(n) for n in before['nodes']}
    return any(n['uid'] in was and was[n['uid']] != off(n) for n in after['nodes'])


def stays_clipped(was, now):
    """Whether one box cuts a node off in both trees and could not have shown it in between. A shut box (of no width or height) shows nothing, though the browser scrolls its content to the node all the same. A box
    with some room, as a list, may have shown the node and scrolled on: there the node must be where it was on the page.

    Stands for `ax_tree.cc:1066-1083`: what shares nothing with a box that clips it is off screen, and a scroll of the page does not move it into that box."""
    if was.get('clippedBy') is None or now.get('clippedBy') != was['clippedBy']: return False
    return bool(now.get('clippedShut')) or now.get('location') == was.get('location')


SCROLL_SETTLED_MS = 100      # a tree read within this time of a move shows the page before the browser has scrolled to the element: round 3's healthcare.gov trees began 11 to 17 ms after a focus and still had the node off the screen that the next, 76 ms after, has on it


def waits_for_scroll(trees, node, event):
    """Whether a focus move waits for a tree that shows the page after the browser has scrolled to the element (`SCROLL_SETTLED_MS`): the element was off the screen in the tree in force when it took the focus, and no tree has been read
    since that long after. An element on the screen has nothing to wait for, and neither has one whose DOM node the event does not name (a recording of the extension): a later tree that no longer has it could not be asked
    for it by name, so it is told from the trees there are. An element that arrives with the focus is in no tree before the move: it waits where the page's `focusin` says it was not shown as it took the focus (`shown` False, and no
    other value), for the tree after is what says whether it came on (`arrived_off_screen`).

    Stands for the order of `element.cc:9048/9232` and NVDA+Tab (`source/globalCommands.py:2966`): NVDA is told the state after the scroll on focus."""
    if event.get('backendNodeId') is None: return False
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    if before is None or after is not None: return False
    was = node_of(before, node['uid'])
    return event.get('shown') is False if was is None else out_of_view(was)


def out_of_view(node):
    """Whether a node is off the screen, or clipped away by a box it is in: one the browser scrolls to when it takes the focus.

    The two halves of `ax_tree.cc:995-1143` a tree holds: `offscreen`, and the box that cut the element off (`ax_tree.cc:1058-1100`)."""
    return bool(node.get('state', {}).get('offscreen') or node.get('clippedBy') is not None)


def stays_off_screen(trees, node, event):
    """Whether the browser could not bring `node` onto the screen when it took the focus. Chromium scrolls a focused element into view, so a node that was off the screen in the tree read before the move and
    still is in the first tree read `SCROLL_SETTLED_MS` after it, with no node coming into the viewport or leaving it between the two (the page was not scrolled), is one it could not scroll to: a link in a box fixed beyond the window, left of the page, in a clipped container, or on a page
    that cannot scroll (a consent notice has locked it). NVDA is told the object's state as the browser has it, and says `off screen`. Any scroll between the two trees is the browser bringing something into view, and says
    nothing of this node (`stood_still` is the one exception: both trees say the page was not scrolled, and the box did not move): it is taken as on the screen, as `focused_on` always did (A11-208 had a node the tree read after later scrolls). Where no tree is before the move, the node is taken as on the screen, and so it is where none is after it, unless a shut box clips it in the tree in force (`shut_in`: 18117's and 18145's clicked fields).

    A node that the same box clips away in both trees (`page_dom.Dom.clipped_by`) and could not have shown between them (`stays_clipped`) is off the screen whatever the page scrolled (A11-627: a shut drawer or sub-menu
    that the Tab key still walks), unless a tree of the move shows it on screen and unclipped (A11-994, 18123).

    A node the tree before the move lacks is off the screen where the page's `focusin` says it was not shown (`shown`) and it is hidden in the tree after (`arrived_off_screen`), or, with no tree after yet, a shut box
    clips it in the tree the move is told from.

    A frame's document is off the screen where its frame is (`in_a_frame_left_off_screen`, 18660), and a box right of a window that did not scroll sideways stays off whatever scrolled (`right_of_the_window`, 18539).

    So is one that the page's own handlers moved out of such a box as it took the focus (`carriedAway`, page_script.py `LISTENER`; A11-931, 18633): the trees are read too late to show where it was then.

    One that the page saw the window scroll in for the Tab (`scrolledTo`, page_script.py `LISTENER`; A11-1045, 19093) is on the screen: the next Tab may scroll back before any tree is read, and then both trees are of the
    page as it was. Not one that a shut box clips (`shut_in`): the page's own check misses one that straddles such a box, or is slotted into one.

    A node that the page saw wholly outside the window at the frame after the focus (`outsideWindow`, page_script.py `LISTENER`; A11-1027) is off the screen where the tree before the move has it so, and the tree after it
    where there is one, whatever else moved between them: a block that slid on beside it (18146), or a page that was scrolled as a tree was read (18705). Without the note the trees say as before.

    A node NVDA's Tab focused that the page saw wholly outside the window before the browser reached it, with no scroll or style for the focus to bring it in (`targetOutside`: `seen_as_next` of the page's `nextOutside`; A11-1030), is off the screen
    unless the tree after the move, or a tree of the move, shows it on the screen. The tree before the move is not asked: it may be of another scroll place (18117)."""
    # Each note of the page's below is the rule (`ax_tree.cc:995-1143`) looked at by the page where no tree is of the moment NVDA+Tab asks (`source/globalCommands.py:2966`).
    if event.get('carriedAway'): return True
    if event.get('scrolledTo') and not shut_in(node): return False      # the window scrolls to what a shut box holds too, and shows nothing of it
    before, after = trees_around(trees, event['t'], SCROLL_SETTLED_MS)
    if event.get('targetOutside'):
        if after is not None and not is_off(node_of(after, node['uid'])): return False
        return not seen_on_screen(trees, node['uid'], event['t'], float('inf') if after is None else after['t'])
    if before is None: return False
    if event.get('outsideWindow') and is_off(node_of(before, node['uid'])) and (after is None or is_off(node_of(after, node['uid']))): return True      # the page saw it outside (A11-1027), whatever else moved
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
    """Whether a node that arrived hidden is still hidden in the tree after the move: in a shut box, or off the screen where neither its frame's document nor any tree of the move brings it on.

    Stands for `ax_tree.cc:995-1143` asked of an element no tree had before the move, so there is nothing to compare: the tree after is what Chromium said."""
    arrived = node_of(after, uid)
    if shut_in(arrived): return True
    return is_off(arrived) and not scrolls_into_view_in_its_frame(after, uid) and not seen_on_screen(trees, uid, since, after['t'])


def in_a_frame_left_off_screen(trees, before, after, uid, since):
    """Whether the node is the document of a frame that was off the screen before the move and after it, and that no tree of the move shows.

    Stands for `browser_accessibility.cc:869-903/871-905`: a frame's element is clipped by its frame's document and then by every box above the frame."""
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
    box fixed in one, are taken as reached.

    Stands for the same composing of frames (`browser_accessibility.cc:869-903/871-905`), and for the scroll on focus of the frame's document (`element.cc:9048/9232`)."""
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
    page on: where they scrolled it back to where it was before the move, the two trees look like a page that did not scroll (A11-889).

    Stands for `source/globalCommands.py:2966`: the state is the one at NVDA+Tab, which may be that of a tree between the two."""
    between = (node_of(snap, uid) for snap in trees if snap['t'] < until and snap['t'] + snap.get('ms', 0) >= since)
    return any(node is not None and not hidden(node) for node in between)


def shut_in(node):
    """Whether a shut box (of no width or height) clips `node` away in the tree it is read from: whatever the browser scrolls, that box shows nothing of it (`stays_clipped` asks the same of two trees; A11-791 has one).

    Stands for `ax_tree.cc:1058-1100` with a box of no size: nothing shares any of it, whatever is scrolled."""
    return node is not None and node.get('clippedBy') is not None and bool(node.get('clippedShut'))


def came_on_screen(before, after):
    """Whether a node that both trees have is off the screen in the first and on it in the second: on a page that was not scrolled, something the page itself drew (a skip link shown as it takes the focus, a box that finished moving) and not a header that
    closed (18160, A11-781: the nodes that left the screen are not this).

    Stands for `source/globalCommands.py:2966`: what the page's own handlers drew before NVDA+Tab is on the screen when it is asked."""
    was = {n['uid']: bool(n.get('state', {}).get('offscreen')) for n in before['nodes']}
    return any(was.get(n['uid']) and not n.get('state', {}).get('offscreen') for n in after['nodes'])


def stood_still(before, after, was, now):
    """Whether the page was scrolled to the same place in both trees (each carries a viewport: a recording with none says nothing of it, and is not "the same view") and the node's box did not move: the page did not scroll, so whatever
    other nodes did between the trees (a header that collapsed, a notice that closed) did not bring this one onto the screen (A11-781).

    Stands for `element.cc:9048/9232` having nothing to scroll: the tree's `offscreen` is still Chromium's at NVDA+Tab."""
    if not (before.get('viewport') and after.get('viewport')): return False
    return same_view(before, after) and was.get('location') is not None and was.get('location') == now.get('location') and not came_on_screen(before, after)


def right_of_the_window(before, after, was, now):
    """Whether the node's box lies past the right edge of the window in both trees, where it was, and the window was not scrolled sideways: a scroll up or down cannot have brought it in (18539: a button past the right
    edge of a page that scrolled back to its walk's start). Not so left of the window or above the page: that is where a skip link waits to be moved in by a style on focus (18160, 18663).

    Stands for `element.cc:9048/9232` not scrolling sideways here: `ax_tree.cc:1058-1100` against the window still says off screen."""
    views = before.get('viewport'), after.get('viewport')
    box, earlier = now.get('location'), was.get('location')
    if not (views[0] and views[1] and box and earlier) or views[0].get('pageX') != views[1].get('pageX') or box['left'] != earlier['left']: return False
    return box['width'] > 0 and box['left'] >= views[1].get('pageX', 0) + views[1].get('clientWidth', float('inf'))


def is_point(node):
    """Whether the node's box has neither width nor height (a visually hidden button of 0x0): no scroll brings it onto the screen, and the browser says `off screen` of it still after one (A11-740). An inline element
    that is a point round boxes of its own is not one (`page_dom.Dom.screen_box`).

    Stands for `ax_tree.cc:1110-1138`: a box with neither width nor height is off screen wherever it is."""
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
