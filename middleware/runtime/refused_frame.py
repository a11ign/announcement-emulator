"""What the fleet's Edge puts into a frame that was refused, put into the tree of a browser that leaves it empty.

A frame whose address does not answer, or may not be framed, holds the browser's own error page. Chromium's headless shell gives that page an empty document. Edge gives it a block, `div#content`, whose footer says `Microsoft Edge`,
and hides the footer in a small frame. Edge's page is not public, so the sizes are measured: Edge 156 on the fleet, 98 frames from 60 to 1440 pixels a side (28 of them read on two boxes, the same on both), and a frame of 1440 by 810 and one of 500 by 300 for each
of `frame-ancestors`, a closed port and a host with no address, which give what `X-Frame-Options` gives. The structure is the one NVDA's buffer held for 18712 (A11-1139's recording).

Not reached: what Edge's page holds and never says there, and a frame whose size the browser does not tell, which keeps the empty document."""

ERROR_PAGE = 'chrome-error://'
WORDS = 'Microsoft Edge'
LOW, NARROW = 650, 700      # a frame this low or lower never says the words; one this narrow or narrower says them only where it is wider than it is high
BLOCK, TEXT, LINE = 88, 158, 101      # Chromium's numbers of `genericContainer`, `staticText` and `inlineTextBox` (roles.json)


def says_the_words(width, height):
    """Whether Edge's error page shows its footer in a frame of this size."""
    return height > LOW and (width > NARROW or width > height)


def is_error_page(root):
    return any(p['name'] == 'url' and str(p['value'].get('value')).startswith(ERROR_PAGE) for p in root.get('properties', []))


def is_empty(root, ax):
    """Whether a document holds nothing that is in the tree."""
    children = [ax[c] for c in root.get('childIds', []) if c in ax]
    return all(child.get('ignored') and is_empty(child, ax) for child in children)


def made(root, name, chrome_role, parent, children, words=''):
    return {'nodeId': f'{root["nodeId"]}:{name}', 'parentId': parent, 'ignored': False, 'chromeRole': {'value': chrome_role}, 'name': {'value': words}, 'childIds': [f'{root["nodeId"]}:{c}' for c in children], 'properties': []}


def edge_page(root, size):
    """The nodes of Edge's page below the document `root`, the block that holds them all first."""
    below = lambda name: f'{root["nodeId"]}:{name}'
    if not says_the_words(*size): return [made(root, 'content', BLOCK, root['nodeId'], [])]
    return [made(root, 'content', BLOCK, root['nodeId'], ['words']), made(root, 'words', BLOCK, below('content'), ['text']),
            made(root, 'text', TEXT, below('words'), ['line'], WORDS), made(root, 'line', LINE, below('text'), [], WORDS)]


def fill(ax, frame_root, dom):
    """Gives each empty error page of `frame_root` (a frame's id -> the root of its tree) Edge's content, in `ax` and `frame_root`. No node it was given is changed. Returns the ids of the blocks it made."""
    blocks = set()
    for frame, root in frame_root.items():
        box = dom.get(root.get('backendDOMNodeId')).get('bounds')
        if not box or not is_error_page(root) or not is_empty(root, ax): continue
        page = edge_page(root, box[2:4])
        ax.update({n['nodeId']: n for n in page})
        frame_root[frame] = ax[root['nodeId']] = dict(root, childIds=[page[0]['nodeId']])
        blocks |= {n['nodeId'] for n in page if n['chromeRole']['value'] == BLOCK}
    return blocks
