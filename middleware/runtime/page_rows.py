"""A11-1047: the rows of one page, cut from a recording of the runtime's own inputs (`main.py Recording`), so that a page can be replayed without the pages before it.

A cut is a recording: its `meta` row, the last `ready` before the page, the browser's `attached` for it, the page's own rows (from its first up to the next page's first, with the `tick` and `swept` rows between them), and a drain.
Pages that were open at once stay together, as one cut: without the other's trees a page's rows have gaps in `seq`, and `Ordered` would wait for snapshots that never come. What a closed page still sends once the next has
begun is its own, so a cut is given when the page after the next begins.

Rows are read as bytes and no tree is parsed: a row that names a page does so once, as `"page":<n>`, and a quote inside a string is escaped."""
import collections, json, re, urllib.parse

Cut = collections.namedtuple('Cut', 'pages ports lines')      # `pages`: the runtime's numbers for them, `ports`: those their addresses name, `lines`: the rows, as bytes without their newlines

PAGE = re.compile(rb'"page":(\d+)')
KIND = re.compile(rb'\{"k":"([a-z]+)"')
SEQ = re.compile(rb'"seq":(\d+)')      # of a tree: its own comes before any of its nodes
CLOSED = b'"e":"closed"'
DRAIN = b'{"k":"drained","id":0}'      # the drain of a cut that does not end in the run's own: with no times, the replay goes on from the last one given


def port_of(line):
    """The port the address of a row's page names, or None. A frame's event has the frame's own address in `url`, and the page's in `pageUrl`."""
    body = json.loads(line).get('body') or {}
    for name in ('pageUrl', 'url'):
        url = body.get(name)
        if isinstance(url, str):
            try: port = urllib.parse.urlsplit(url).port
            except ValueError: continue
            if port: return port
    return None


class Group:
    """The pages being read: those that are open, or were since the last moment with none open."""
    def __init__(self, ready, lines=()):
        self.ready = ready      # the `ready` this group's browser was reached by, where it is not among `lines`
        self.lines = list(lines); self.pages = {}; self.open = set()      # `pages`: {number: port or None}
        self.first_seq = self.low_seq = None      # of the trees: the first that came, and the lowest

    def add_tree(self, line):
        seq = SEQ.search(line)
        if not seq: return
        if self.first_seq is None: self.first_seq = self.low_seq = int(seq.group(1))
        self.low_seq = min(self.low_seq, int(seq.group(1)))

    def cut(self, meta):
        if self.first_seq != self.low_seq: meta = meta[:-1] + b',"firstSeq":%d}' % self.low_seq      # two reads arrived the other way round: the whole recording expects the lower from the page before (`Ordered`)
        head = [meta] if self.ready is None else [meta, self.ready]
        drain = [] if self.lines and self.lines[-1].startswith(b'{"k":"drained"') else [DRAIN]
        return Cut(tuple(sorted(self.pages)), tuple(sorted({port for port in self.pages.values() if port})), [*head, *self.lines, *drain])


def cuts(lines):
    """A `Cut` for each page of a recording's `lines` (pages open at once in one), in the order they began. No more than two groups' rows are held. A page still open where an undrained recording ends was not read to its
    end, and has no cut."""
    lines = iter(lines)
    meta = next(lines, b'')
    if not meta.startswith(b'{"k":"meta"'): raise ValueError('the recording does not begin with `meta`: it did not keep the runtime\'s own inputs, and cannot be cut by page')
    group, over, closed, ready, attached, drained = Group(None), None, set(), None, None, False      # `over`: the group before this one, kept for what its pages still send
    for line in lines:
        row = KIND.match(line)
        if not row: raise ValueError('a row of the recording does not begin as the runtime writes one')
        kind = row.group(1)
        if kind == b'ready':      # the browser was reached again: its pages' numbers begin again, and the old ones' end is told as the runtime takes this row
            ready = line
            if not group.pages: group.lines.append(line)
            else:
                if group.open: group.lines.append(line)
                if over: yield over.cut(meta)
                yield group.cut(meta)
                group, over, closed = Group(line), None, set()
            continue
        if kind == b'attached': attached = line
        found = PAGE.search(line) if kind in (b'snap', b'page', b'facts') else None
        if found:
            number = int(found.group(1))
            if number not in group.pages:
                if number in closed:      # a late row of a page that is over: its own, not this one's
                    if over and number in over.pages: over.lines.append(line)
                    continue
                if group.pages and not group.open:      # the page before is over, and all up to here was its own: what it sends once the next has attached too
                    if over: yield over.cut(meta)
                    over, group = group, Group(ready, [attached] if attached else [])
                group.pages[number] = None; group.open.add(number)
            if group.pages[number] is None: group.pages[number] = port_of(line)
            if kind == b'page' and CLOSED in line: group.open.discard(number); closed.add(number)
        drained = drained or kind == b'drained'
        if kind == b'snap': group.add_tree(line)
        group.lines.append(line)
    if over: yield over.cut(meta)
    if group.pages and (drained or not group.open): yield group.cut(meta)
