"""The predictor (predictor.py): `off screen`, the whole rule (A11-1048; docs/rules.md `off-screen`).

*When* NVDA reads it: a Tab stop's words are NVDA+Tab's, so the state is the one the browser has when NVDA+Tab is pressed, after it has scrolled to the element and the page's handlers have run. No other reason
says it (NVDA `source/controlTypes/processAndLabelStates.py:62`; `source/IAccessibleHandler/__init__.py:227` takes it from MSAA's STATE_SYSTEM_OFFSCREEN).

*What* Chromium calls off screen: `ax_platform_node_win.cc:8134` sets that state from `BrowserAccessibility::IsOffscreen` (`browser_accessibility.cc:936`), which is `AXTree::RelativeToTreeBounds` with clipping
(`ax_tree.cc:995-1143`, the same in 159 and 160). `box_off_screen` is that function over the DOM's boxes, for one tree. The rest of the module answers for *when*: Foresay's trees are read at other times than
NVDA+Tab, and each case there says which part of the rule it stands for.
"""
from .trees import same_view, trees_around, node_of


SVG_SHAPES = ('circle', 'defs', 'ellipse', 'g', 'line', 'path', 'polygon', 'polyline', 'rect', 'symbol', 'use')      # an <svg> draws with these, and Chromium's tree does not hold them: not children of it


def box_off_screen(dom, backend, viewport):
    """(whether Chromium calls the element off screen, whether it does so for a box of one side cut off by a box above it) of one DOMSnapshot (`page_dom.Dom`) as the page is scrolled.

    * A box with an empty side is where its children are (`ax_tree.cc:1006-1022`): where they give it both sides, it is on the screen.
    * Each box it is measured from (`Dom.offset_container`) that clips what it holds cuts the box down to what they share; where they share nothing, the box is put as a strip of 1 pixel at the edge it is past,
      and is off screen if that leaves it any size (`ax_tree.cc:1058-1100`). The window is the last of those boxes.
    * A box that still has neither width nor height is off screen (`ax_tree.cc:1110-1138`).
    * A frame's document is one such window, and the box is then put where the frame element is and clipped by what that is in (`browser_accessibility.cc:869-903`, 160: `871-905`).

    One thing is not the tree's own: what is above or left of the window, and is not pinned to it, counts as inside, because the browser scrolls a focused element into view before NVDA+Tab (Blink
    `Element::UpdateSelectionOnFocus`, element.cc) and the tree was read before or after that scroll."""
    if not viewport: return False, False
    box = dom.screen_box(backend, True)      # Blink's box of an inline element covers what it holds, where the snapshot's is a point (`Dom.screen_box`)
    if not box: return False, False
    window, frame = window_of(dom, backend, viewport)
    held = None if sized(box) else box_of_children(dom, backend, window, frame is None)
    if held:
        if frame is None: return False, False      # where the children give it both sides it is returned before anything is asked of it (`ax_tree.cc:1018-1021`)
        box = held      # in a frame, the box its children give is still composed out of it
    offscreen = by_a_box = False
    one_side = (box[2] > 0) != (box[3] > 0)
    at = backend
    while True:
        ends, off, by = clipped_up(dom, at, box, window, frame is None)
        offscreen, by_a_box = offscreen or off, by_a_box or by
        if ends[2] <= 0 and ends[3] <= 0: return True, False
        if frame is None: return offscreen, by_a_box and one_side
        # out of the frame's document: the box is where the frame element is, and is clipped by what that is in (`browser_accessibility.cc:869-903`, 160: `871-905`)
        owner, scroll_x, scroll_y = frame
        holder = dom.get(owner).get('bounds')
        if not holder: return offscreen, False
        ends, at = (holder[0] + ends[0] - scroll_x, holder[1] + ends[1] - scroll_y, ends[2], ends[3]), owner
        box, (window, frame) = ends, window_of(dom, owner, viewport)


def box_of_children(dom, backend, window, top):
    """The box round what the element's children leave after clipping, of those left with both sides (`ax_tree.cc:1006-1022`), or None."""
    held = [clipped_up(dom, child, dom.get(child)['bounds'], window, top)[0] for child in held_children(dom, backend)]
    held = [each for each in held if sized(each)]
    return united(held) if held else None


def held_children(dom, backend):
    """The elements and texts with a box that Chromium's tree holds as the element's children, read from the DOM: a wrapper with no box, or an inline one of no size (`display: contents`, `<picture>`), is passed
    through, and what the tree leaves out (hidden, `aria-hidden`, an <svg>'s shapes) is not counted."""
    for child in dom.get(backend).get('children', ()):
        element = dom.get(child)
        style, box = element.get('style', {}), element.get('bounds')
        if element.get('tag') in SVG_SHAPES or style.get('visibility') in ('hidden', 'collapse') or element.get('attrs', {}).get('aria-hidden') == 'true': continue
        if not box or (style.get('display') == 'inline' and box[2] <= 0 and box[3] <= 0): yield from held_children(dom, child)
        if box: yield child


def window_of(dom, backend, viewport):
    """(the box (left, top, width, height) of the document the element is in, as far as a scroll to a focused element reaches, and the frame it is in (`page_dom.Dom`'s `frame`) or None)."""
    frame = dom.get(backend).get('frame')
    if frame is None:
        page_x, page_y = viewport.get('pageX', 0), viewport.get('pageY', 0)
        left, top = (page_x, page_y) if dom.is_pinned(backend) else (0, 0)
        return (left, top, page_x + viewport.get('clientWidth', 1e9) - left, page_y + viewport.get('clientHeight', 1e9) - top), None
    owner, scroll_x, scroll_y = frame
    holder = dom.get(owner).get('bounds') or (0, 0, 0, 0)
    return (0, 0, scroll_x + holder[2], scroll_y + holder[3]), frame


def united(boxes):
    left, top = min(box[0] for box in boxes), min(box[1] for box in boxes)
    return (left, top, max(box[0] + box[2] for box in boxes) - left, max(box[1] + box[3] for box in boxes) - top)


def sized(box): return box[2] > 0 and box[3] > 0


def clipped_up(dom, backend, box, window, top):
    """The box (left, top, width, height) after each box it is measured from has clipped it, whether that made it off screen, and whether a box other than the window did (`ax_tree.cc:1029-1103`). `top`: `window` is the browser's window, not a frame's document."""
    offscreen = by_a_box = False
    number = dom.offset_container(backend)
    while True:
        if number is None: holder, outer, clipping = window, None, True
        else:
            element, outer = dom.get(number), dom.offset_container(number)
            holder, clipping = element['bounds'], dom.clips_contents(number)
        if clipping:
            origin = window if outer is None else dom.get(outer)['bounds']      # Chromium compares the place as measured from what the clipping box is measured from, against that box's size
            shared = shared_area(box, holder)
            if shared: box = shared
            else:
                box = stripped(box, origin, holder, number is None and top)
                if sized(box): offscreen, by_a_box = True, by_a_box or number is not None
        if number is None: return box, offscreen, by_a_box
        number = outer


def stripped(box, origin, holder, of_the_window):
    x, width = strip(box[0], box[2], origin[0], holder[0], holder[2], of_the_window)
    y, height = strip(box[1], box[3], origin[1], holder[1], holder[3], of_the_window)
    return x, y, width, height


def strip(at, size, origin, holder_at, holder_size, of_the_window):
    """One axis of a box that shares nothing with a box that clips it: a strip of 1 pixel at the edge it is past, else as it was. A side of no size that stands at the window's very edge is given none: the window's
    width holds its scroll bar, which the snapshot does not give (18608)."""
    if at - origin >= holder_size and not (of_the_window and size <= 0 and at - origin == holder_size): return holder_at + holder_size - 1, 1
    if at - origin + size <= 0: return holder_at, 1
    return at, size


def shared_area(box, other):
    """The box two boxes share, or None where either is empty or they only touch (`gfx::RectF::Intersect`)."""
    left, top = max(box[0], other[0]), max(box[1], other[1])
    width, height = min(box[0] + box[2], other[0] + other[2]) - left, min(box[1] + box[3], other[1] + other[3]) - top
    return (left, top, width, height) if sized(box) and sized(other) and width > 0 and height > 0 else None


def off_screen_at_stop(trees, node, event):
    """Whether NVDA says `off screen` of the stop `node`, moved to by `event`: the one question the predictor asks of this rule about a stop. A box of one side that a box above it cuts off is so for its shape
    (`cut_off`), and every other is told by where it stood when NVDA+Tab was pressed (`stays_off_screen`)."""
    return cut_off(trees, node, event) or stays_off_screen(trees, node, event)


def cut_off(trees, node, event):
    """Whether `node` is off the screen for a box that cuts it off, whatever the page scrolled (`ax_tree.cc:1058-1100`).

    A box of one side at the edge of a box that clips it (`cutAtEdge`, `box_off_screen`) that the tree still has `offscreen` (none of its children shows it) is one for its shape: no scroll changes it,
    and a tree before the move is not needed.

    An element that the page saw cut off whole by a box above it at the frame after the focus (`cutOff`, page_script.py `LISTENER`; A11-1039) is off the screen where the tree after the move has it off the screen or
    clipped too. The trees alone cannot say: one read later looks the same for an element the box had let through."""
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
