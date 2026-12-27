"""Tables and sets, as Chromium works them out: where each cell is and its header cells, and each item's position in the ordered set that holds it. A part of `axtree.Converter`."""
import re

from node_facts import CELL_ROLES, ITEM_LIKE, MAX_COLSPAN, SELECTING_CONTAINERS, SET_LIKE, SET_TRANSPARENT, item_matches


class TreeSets:
    """The methods of `Converter` for tables and sets."""
    @staticmethod
    def number(attrs, name, minimum=1):
        """An integer attribute of the page, or None when it is absent, not a number or less than `minimum`."""
        try: v = int(str(attrs.get(name)).strip())
        except ValueError: return None
        return v if v >= minimum else None

    @staticmethod
    def span(attrs, name, zero):
        """HTML's number of rows or columns a cell spans: the digits the attribute starts with (so `2px` is 2), `zero` where it is 0, None where there are none."""
        found = re.match(r'\s*\+?(\d+)', attrs.get(name) or '')
        return None if not found else int(found.group(1)) or zero

    def table(self, t, nodes, kids, roles):
        """AXTableInfo: where each cell of a table is and which header cells go with it."""
        cells = self.table_grid(t, nodes, kids, roles)
        by_column, by_row = {}, {}
        for c in cells:
            nd = nodes[c]
            for dc in range(nd['tableCellColumnSpan']):
                if roles[c] == 'columnHeader': by_column.setdefault(nd['tableCellColumnIndex'] + dc, []).append(c)
            for dr in range(nd['tableCellRowSpan']):
                if roles[c] == 'rowHeader': by_row.setdefault(nd['tableCellRowIndex'] + dr, []).append(c)
        for c in cells:      # the column headers of the first column a cell covers and the row headers of its first row, in the order they appear (a header cell lists itself)
            nd = nodes[c]
            if by_column.get(nd['tableCellColumnIndex']): nd['tableCellColumnHeadersIx'] = list(by_column[nd['tableCellColumnIndex']])
            if by_row.get(nd['tableCellRowIndex']): nd['tableCellRowHeadersIx'] = list(by_row[nd['tableCellRowIndex']])

    def table_grid(self, t, nodes, kids, roles):
        """The rows of a table (through generic containers) and the grid its cells fill: a cell spanning rows or columns keeps the slots below and beside it. Sets each cell's row, column, spans and `aria-rowindex` /
        `aria-colindex` (a cell without one follows the one before it), and the table's counts. Returns the cells."""
        rows = []; stack = list(reversed(kids.get(t, [])))
        while stack:
            c = stack.pop()
            if roles[c] == 'row': rows.append(c)
            elif roles[c] == 'genericContainer': stack.extend(reversed(kids.get(c, [])))
        last_row = {}      # the last row of each row group; of a row in none, of the table
        for r, row in enumerate(rows): last_row[nodes[row]['_dom'].get('group')] = r
        if None in last_row: last_row[None] = len(rows) - 1
        taken = set(); cells = []; columns = 0; aria_row = 0
        for r, row in enumerate(rows):
            aria_row = self.number(nodes[row]['_dom']['attrs'], 'aria-rowindex') or aria_row + 1
            col = 0; aria_col = 1
            for c in kids.get(row, []):
                if roles[c] not in CELL_ROLES: continue
                attrs = nodes[c]['_dom']['attrs']
                end = last_row[nodes[row]['_dom'].get('group')]
                rs = self.span(attrs, 'rowspan', end - r + 1) or self.number(attrs, 'aria-rowspan') or 1; cs = self.span(attrs, 'colspan', 1) or self.number(attrs, 'aria-colspan') or 1
                rs = min(rs, end - r + 1); cs = min(cs, MAX_COLSPAN)      # a span ends at the row group's last row (HTML clamps it there; rowspan 0 means "to there"), and a column span is at most 1000
                while (r, col) in taken: col += 1
                aria_col = self.number(attrs, 'aria-colindex') or aria_col
                nodes[c].update(tableCellRowIndex=r, tableCellColumnIndex=col, tableCellRowSpan=rs, tableCellColumnSpan=cs, tableCellAriaRowIndex=aria_row, tableCellAriaColumnIndex=aria_col)
                for dr in range(rs):
                    for dc in range(cs): taken.add((r + dr, col + dc))
                cells.append(c); col += cs; aria_col += cs
            columns = max(columns, col)
        nodes[t]['tableRowCount'] = len(rows); nodes[t]['tableColumnCount'] = columns
        return cells

    def sets(self, nodes, kids, roles):
        """AXTree::ComputeSetSizePosInSet: an item's position in the ordered set that holds it, and a set's size. The set is the nearest ancestor that is not an ignored container (`AXNode::GetOrderedSet`), its items are the
        descendants of the role it takes (`SetRoleMatchesItemRole`) seen through ignored containers, and `aria-posinset` / `aria-setsize` on an item or on the set say what the page means: the size is the largest of
        the items counted, the numbers the page gave and the last position."""
        parent = {c: p for p, cs in kids.items() for c in cs}
        def ordered_set(i):
            p = parent.get(i)
            while p is not None and roles[p] in SET_TRANSPARENT: p = parent.get(p)
            return p
        def level(i): return nodes[i].get('hierarchicalLevel')
        def runs_of(s):
            """The items of `s` as Chromium keeps them apart (AXTree::PopulateOrderedSetItemsMap): a run for each level, one level's run ending where a sibling of a higher level follows. An item with no level has the
            set's lowest when it is its own child, else none: a summary in a list item is not counted with the items."""
            lowest = min((level(k) for k in (s, *kids.get(s, ())) if level(k)), default=None)
            runs, running = [], {}
            def visit(at, before):
                for c in kids.get(at, ()):
                    own = level(c)
                    if item_matches(roles[s], roles[c]):
                        own = own or (lowest if at == s else None)
                        if own not in running: running[own] = []; runs.append((own, running[own]))
                        running[own].append(c)
                    if roles[c] in SET_TRANSPARENT: visit(c, own)
                    if item_matches(roles[s], roles[c]) and (own or 0) < (before or 0): running.pop(before, None)
                    before = own
            visit(s, None)
            return lowest, runs
        measured = {}
        def measure(s):
            if s not in measured:
                lowest, runs = runs_of(s); said = self.number(nodes[s]['_dom']['attrs'], 'aria-setsize', 0) or 0; size_of_set = said; items = {}
                for own, run in runs:
                    size = said if own == lowest else 0; last = 0; positions = {}
                    for c in run:
                        attrs = nodes[c]['_dom']['attrs']
                        last = self.number(attrs, 'aria-posinset') or last + 1; positions[c] = last
                        size = max(size, self.number(attrs, 'aria-setsize', 0) or 0, last)
                    size = max(size, len(run))
                    if own == lowest: size_of_set = size
                    items.update((c, (positions[c], size)) for c in run)
                measured[s] = (size_of_set, items)
            return measured[s]
        for i, nd in enumerate(nodes):
            if roles[i] in SET_LIKE and roles[i] != 'comboBoxSelect':
                size = measure(i)[0]
                if size: nd['setSize'] = size
            if roles[i] == 'comboBoxSelect': self.select_position(i, nodes, kids, roles)
            if roles[i] in ITEM_LIKE:
                s = ordered_set(i)
                if s is None or not item_matches(roles[s], roles[i]): continue
                items = measure(s)[1]
                if i in items: nd['posInSet'], nd['setSize'] = items[i]
        self.radio_groups(nodes, roles, parent)
        self.details_groups(nodes, roles, parent)

    @staticmethod
    def tabs_selected_by_focus(nodes, roles, parent):
        """Marks (`selectsOnFocus`) each `tab` that Chromium calls selected only while it has the focus (`AXNodeObject::IsSelected` and `MaybeDisallowImplicitSelectionWithCleanLayout`, read at 160.0.8195.19; A11-971, 18139): its nearest container of
        selectable items is not multiselectable, and no tab of that container has `aria-selected` or `aria-expanded`. A tree read after the focus moved on calls it not selected, so predictor/as_at_focus.py selects it at the focus."""
        def container(i):
            i = parent.get(i)
            while i is not None and roles[i] not in SELECTING_CONTAINERS: i = parent.get(i)
            return i
        tabs_of = {}
        for i, role in enumerate(roles):
            if role == 'tab': tabs_of.setdefault(container(i), []).append(i)
        for holder, tabs in tabs_of.items():
            if holder is None or nodes[holder]['state'].get('multiselectable'): continue
            if any(said in nodes[i]['_dom'].get('attrs', {}) for i in tabs for said in ('aria-selected', 'aria-expanded')): continue
            for i in tabs: nodes[i]['selectsOnFocus'] = True

    @staticmethod
    def details_groups(nodes, roles, parent):
        """The summaries of the <details name=...> of one document that share a name are one exclusive group, and give their position in it and its size, whatever list holds them (the fleet says `1 of 4` for four such menu buttons in a list of six items, A11-740)."""
        def document(i):
            while i is not None and roles[i] != 'rootWebArea': i = parent.get(i)
            return i
        groups = {}
        for i, role in enumerate(roles):
            details = parent.get(i)
            name = nodes[details]['_dom']['attrs'].get('name') if role == 'disclosureTriangleGrouped' and details is not None and nodes[details]['_dom'].get('tag') == 'details' else None
            if name: groups.setdefault((document(i), name), []).append(i)
        for group in groups.values():
            for k, i in enumerate(group): nodes[i]['posInSet'] = k + 1; nodes[i]['setSize'] = len(group)

    @staticmethod
    def radio_groups(nodes, roles, parent):
        """A native radio button's group is the native radios of its document, tree scope and form (or of no form) with its name, in the order of the tree; it gives the numbers whatever set holds the button. No name is a
        name like any other: Chromium compares form, tree scope, type and name (`RadioInputType::NextRadioButtonInGroup`, radio_input_type.cc, read at 160.0.8195.19), so nameless radios of one form are one group (A11-1040)."""
        def document(i):
            while i is not None and roles[i] != 'rootWebArea': i = parent.get(i)
            return i
        groups = {}
        for i, nd in enumerate(nodes):
            dom = nd['_dom']
            if roles[i] != 'radioButton' or dom['tag'] != 'input' or (dom['attrs'].get('type') or '').lower() != 'radio': continue
            groups.setdefault((document(i), dom.get('scope'), dom['form'], dom['attrs'].get('name') or ''), []).append(i)
        for group in groups.values():
            for k, i in enumerate(group): nodes[i]['posInSet'] = k + 1; nodes[i]['setSize'] = len(group)

    @staticmethod
    def select_position(i, nodes, kids, roles):
        """A native select holds its options below a popup node, and gives the size of the set they make and, for itself, the position of the selected option (measured against the extension's tree)."""
        options = []; stack = list(reversed(kids.get(i, [])))
        while stack:
            c = stack.pop()
            if roles[c] == 'menuListOption': options.append(c)
            else: stack.extend(reversed(kids.get(c, [])))
        if options: nodes[i]['setSize'] = len(options); nodes[i]['posInSet'] = next((k + 1 for k, c in enumerate(options) if nodes[c].get('selected')), 1)
