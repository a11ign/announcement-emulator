"""The DevTools tree source (axtree.py, A11-208): what it makes of recorded `Accessibility.getFullAXTree` + `DOMSnapshot` answers of three pages (fixtures/devtools, read from Chrome for Testing 155 on Linux).
The assertions are the node list `emu/ext2/tree.js` makes of the same pages (measured on 2026-10-24 by comparing the two, field by field), for the fields the emulator reads."""
import gzip, json, os, re, unittest

import axtree, page_raw, page_dom, node_words, node_facts, incremental
import page_script

HERE = os.path.dirname(os.path.abspath(__file__))


def converted(*fixture):
    with gzip.open(os.path.join(HERE, 'fixtures', *fixture), 'rt') as f: return axtree.Converter().convert(json.load(f))


def convert(name): return converted('devtools', f'{name}.json.gz')


def find(result, role, name=None):
    return next(n for n in result['nodes'] if n['role'] == role and (name is None or n.get('name') == name))


class SignUp(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.tree = convert('signup')

    def test_the_roles_and_names_are_those_of_the_extensions_tree(self):
        rows = [(n['depth'], n['role'], n.get('name')) for n in self.tree['nodes'] if n['role'] not in ('inlineTextBox', 'staticText')]
        self.assertEqual(rows[:6], [(0, 'rootWebArea', 'Create an account - Example shop'), (1, 'header', None), (2, 'navigation', 'Main'), (3, 'link', 'Home'), (3, 'link', 'Basket'), (1, 'main', None)])
        self.assertEqual([n.get('name') for n in self.tree['nodes'] if n['role'] == 'textField'], ['Full name', 'Email address'])
        self.assertEqual(len(self.tree['nodes']), 30)

    def test_a_node_names_the_dom_node_the_browser_holds_for_it_and_a_node_with_no_element_names_none(self):
        """The page's focus is matched to a node by this number (predictor/matching.py `match_focus`): the AX node's own `backendDOMNodeId`."""
        with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
        backend = {n['name']['value']: n['backendDOMNodeId'] for n in raw['ax'] if n.get('role', {}).get('value') == 'link' and 'backendDOMNodeId' in n}
        self.assertEqual(find(self.tree, 'link', 'Home')['backendId'], backend['Home'])
        self.assertNotEqual(backend['Home'], backend['Basket']); self.assertEqual(find(self.tree, 'link', 'Basket')['backendId'], backend['Basket'])
        box = next(n for n in self.tree['nodes'] if n['role'] == 'inlineTextBox')
        self.assertNotIn('backendId', box)

    def test_the_document_has_the_focus_until_something_takes_it(self):
        self.assertEqual(self.tree['focusIx'], 0)
        self.assertTrue(self.tree['nodes'][0]['state']['focused'])

    def test_a_link_and_its_text_are_linked_and_nothing_else_below_it(self):
        self.assertTrue(find(self.tree, 'link', 'Home')['state']['linked'])
        text = next(n for n in self.tree['nodes'] if n['role'] == 'staticText' and n.get('name') == 'Home')
        box = next(n for n in self.tree['nodes'] if n['role'] == 'inlineTextBox' and n.get('name') == 'Home')
        self.assertTrue(text['state']['linked'])
        self.assertNotIn('linked', box['state'])

    def test_a_field_is_editable_and_focusable_with_its_label_as_a_relation(self):
        field = find(self.tree, 'textField', 'Full name')
        self.assertEqual({k: v for k, v in field['state'].items()}, {'editable': True, 'focusable': True})
        self.assertEqual(field['htmlTag'], 'input'); self.assertEqual(field['inputType'], 'text')
        label = self.tree['nodes'][field['labelledByIx'][0]]
        self.assertEqual(label['role'], 'labelText'); self.assertIn(field['ix'], label['labelForIx'])

    def test_the_first_submit_button_of_a_form_is_its_default(self):
        self.assertTrue(find(self.tree, 'button', 'Create account')['state']['default'])

    def test_a_checkbox_says_whether_it_is_checked(self):
        self.assertEqual(find(self.tree, 'checkBox', 'Send me news')['checked'], 'false')

    def test_words_break_at_punctuation_as_the_extensions_do(self):
        self.assertEqual(node_words.word_bounds('Pick a section.'), ([0, 5, 7, 14], [4, 6, 14, 15]))

    def test_every_node_is_listed_by_its_parent_in_order_and_has_a_stable_uid(self):
        nodes = self.tree['nodes']
        for n in nodes:
            for k, c in enumerate(n.get('childrenIx', [])): self.assertEqual(nodes[c]['depth'], n['depth'] + 1); self.assertEqual(nodes[c]['indexInParent'], k)
        self.assertEqual(len({n['uid'] for n in nodes}), len(nodes))
        again = convert('signup')
        self.assertEqual([n['uid'] for n in again['nodes']], [n['uid'] for n in nodes])

    def test_the_uids_of_a_converter_hold_from_one_tree_to_the_next(self):
        with gzip.open(os.path.join(HERE, 'fixtures', 'devtools', 'signup.json.gz'), 'rt') as f: raw = json.load(f)
        converter = axtree.Converter()
        first, second = converter.convert(raw), converter.convert(raw)
        self.assertEqual([n['uid'] for n in first['nodes']], [n['uid'] for n in second['nodes']])


class Invalid(unittest.TestCase):
    def test_an_invalid_field_says_so_and_the_error_message_is_not_a_relation_the_extension_gives(self):
        tree = convert('validation-invalid')
        field = find(tree, 'textField', 'Email address')
        self.assertEqual(field['invalidState'], 'true')
        self.assertTrue(field['state']['focused']); self.assertEqual(tree['focusIx'], field['ix'])
        self.assertNotIn('errorMessageIx', field)


class Frames(unittest.TestCase):
    def test_an_iframe_holds_the_document_of_its_frame(self):
        tree = convert('frames')
        rows = [(n['depth'], n['role'], n.get('name')) for n in tree['nodes'] if n['role'] not in ('inlineTextBox', 'staticText')]
        self.assertEqual(rows, [(0, 'rootWebArea', 'Frames'), (1, 'main', None), (2, 'heading', 'Frames'), (2, 'iframe', 'Tabs example'), (3, 'rootWebArea', 'inner'), (4, 'button', 'Inner button'), (4, 'paragraph', None),
                                (2, 'iframe', 'Other'), (3, 'rootWebArea', 'Inner file'), (4, 'genericContainer', None), (5, 'link', 'Inner link')])
        inner = next(n for n in tree['nodes'] if n['role'] == 'rootWebArea' and n.get('name') == 'Inner file')
        self.assertTrue(inner['docUrl'].endswith('/inner.html'))
        self.assertEqual(tree['nodes'][0]['docUrl'].rsplit('/', 1)[1], 'frames.html')


# ------------------------------------------------------------------------------------------------ the fields the extension's tree holds (A11-229, step 1)
# fixtures/structure holds three small pages (middleware/sample-suite/pages/fields) twice: what the companion extension told the runtime while the sample suite's `fields` project walked them (`<page>.jsonl.gz`, AE_RECORD),
# and the answers of the DevTools port for the same page (`devtools-<page>.json.gz`, AE_RAW), both read in Playwright 1.64.1's Chromium (156.0.8078.4) on Linux. The extension's node list is the expected value.

def extension_tree(page):
    last = None
    with gzip.open(os.path.join(HERE, 'fixtures', 'structure', f'{page}.jsonl.gz'), 'rt') as f:
        for line in f:
            row = json.loads(line)
            if row['k'] == 'snap' and len(row['body']['nodes']) > 1: last = row['body']
    return last


def devtools_tree(page):
    with gzip.open(os.path.join(HERE, 'fixtures', 'structure', f'devtools-{page}.json.gz'), 'rt') as f: return axtree.Converter().convert(json.load(f))


def value_of(tree, node, field):
    """A node's field, with the nodes it names (`...Ix`) as what they are called, so that two trees are compared by what they say and not by the numbers they give the nodes."""
    value = node.get(field)
    if field.endswith('Ix') and isinstance(value, list): return [(tree['nodes'][i]['role'], tree['nodes'][i].get('name', '')) for i in value if i >= 0]
    return value


def comparable(field, value):
    """What of a field is compared: Chromium says `none` where there is no description source, and a node under the pointer is `hovered` and one beyond the window `offscreen` (the pointer and the window are the run's, not the page's)."""
    if field == 'descriptionFrom' and value == 'none': return None
    if field == 'state': return {k: v for k, v in value.items() if k not in ('hovered', 'offscreen')}
    return value


def parent_of(tree, node):
    i = node['ix']
    while i > 0:
        i -= 1
        if tree['nodes'][i]['depth'] == node['depth'] - 1: return tree['nodes'][i]


def differences(page, fields, only=lambda node: True):
    """[(role, name, field, extension's value, DevTools's value)] for each field of each node in which the two trees differ."""
    ext, dev = extension_tree(page), devtools_tree(page)
    out = []
    for e, d in zip(ext['nodes'], dev['nodes']):
        if not only(e): continue
        for field in fields:
            a, b = comparable(field, value_of(ext, e, field)), comparable(field, value_of(dev, d, field))
            if (a or None) != (b or None): out.append((e['role'], e.get('name', '')[:30], field, a, b))
    return out


PAGES = ('tables', 'lists', 'clickable')
IS_CELL = lambda node: node['role'] in node_facts.CELL_ROLES
IS_TABLE = lambda node: node['role'] in node_facts.TABLE_ROLES


class StructureTrees(unittest.TestCase):
    def test_the_two_trees_of_a_page_have_the_same_nodes_in_the_same_order(self):
        for page in PAGES:
            ext, dev = extension_tree(page), devtools_tree(page)
            self.assertEqual([(n['depth'], n['role'], n.get('name', '')) for n in dev['nodes']], [(n['depth'], n['role'], n.get('name', '')) for n in ext['nodes']], page)

    def test_a_native_select_and_a_grid_cell_are_the_roles_chromium_156_numbers_them(self):
        """roles.json is Chromium 155's enum: 209 and 212 are in neither, and a node with a role of no name made the emulator speak a select as a list and read a grid cell as unknown."""
        for page in PAGES: self.assertEqual([n['role'] for n in devtools_tree(page)['nodes'] if n['role'] == 'unknown'], [], page)
        self.assertEqual(find(devtools_tree('tables'), 'gridCell', 'Ada')['role'], 'gridCell')
        self.assertEqual(find(devtools_tree('lists'), 'comboBoxSelect', 'Fruit')['role'], 'comboBoxSelect')

    def test_a_row_group_is_not_a_node_of_the_extensions_tree_and_its_rows_belong_to_the_table(self):
        tree = devtools_tree('tables')
        self.assertNotIn('rowGroup', [n['role'] for n in tree['nodes']])
        table = find(tree, 'table', 'Prices by size')
        self.assertEqual([tree['nodes'][c]['role'] for c in table['childrenIx']], ['caption', 'row', 'row', 'row'])


class Tables(unittest.TestCase):
    def test_each_cell_says_where_it_is_and_how_far_it_spans_as_the_extension_does(self):
        for fields in (('tableCellRowIndex', 'tableCellColumnIndex'), ('tableCellRowSpan', 'tableCellColumnSpan')):
            self.assertEqual(differences('tables', fields, IS_CELL), [], fields)

    def test_a_cell_beside_a_cell_that_spans_rows_takes_the_next_free_column(self):
        """'Choir' is the second cell of its row and sits in column 1: column 0 holds 'Room 1', whose rowspan is 2."""
        tree = devtools_tree('tables')
        room = find(tree, 'rowHeader', 'Room 1'); choir = find(tree, 'cell', 'Choir'); rehearsal = find(tree, 'cell', 'Rehearsal')
        self.assertEqual((room['tableCellRowSpan'], choir['tableCellRowIndex'], choir['tableCellColumnIndex']), (2, 3, 1))
        self.assertEqual((rehearsal['tableCellColumnIndex'], rehearsal['tableCellColumnSpan']), (2, 2))

    def test_the_rows_and_columns_of_a_table_are_counted_without_those_of_a_table_in_one_of_its_cells(self):
        self.assertEqual(differences('tables', ('tableRowCount', 'tableColumnCount'), IS_TABLE), [])
        tree = devtools_tree('tables')
        prices = find(tree, 'table', 'Prices by size'); grouped = next(n for n in tree['nodes'] if n['role'] == 'table' and n.get('htmlId') == 'grouped'); inner = next(n for n in tree['nodes'] if n['role'] == 'table' and n.get('htmlId') == 'inner')
        self.assertEqual([(t['tableRowCount'], t['tableColumnCount']) for t in (prices, grouped, inner)], [(3, 3), (4, 2), (3, 2)])

    def test_the_index_the_page_gives_a_row_or_a_cell_is_kept_and_the_next_cell_follows_it(self):
        self.assertEqual(differences('tables', ('tableCellAriaRowIndex', 'tableCellAriaColumnIndex'), IS_CELL), [])
        tree = devtools_tree('tables')
        amount = find(tree, 'cell', '$20')
        self.assertEqual((amount['tableCellRowIndex'], amount['tableCellAriaRowIndex'], amount['tableCellColumnIndex'], amount['tableCellAriaColumnIndex']), (1, 41, 1, 5))
        compiler = find(tree, 'gridCell', 'Compiler')      # no aria-colindex of its own: it follows 'Grace', which has 1
        self.assertEqual(compiler['tableCellAriaColumnIndex'], 2)

    def test_a_cell_lists_the_header_words_of_its_column_and_of_its_row(self):
        """What NVDA speaks after `row N` and `column N`: every column header that covers the cell's first column and every row header that covers its first row, in the order they come, a header cell among its own."""
        self.assertEqual(differences('tables', ('tableCellColumnHeadersIx', 'tableCellRowHeadersIx'), IS_CELL), [])
        tree = devtools_tree('tables')
        names = lambda cell, field: [tree['nodes'][i]['name'] for i in cell.get(field, [])]
        yoga = find(tree, 'cell', 'Yoga')
        self.assertEqual((names(yoga, 'tableCellColumnHeadersIx'), names(yoga, 'tableCellRowHeadersIx')), (['Monday', 'AM'], ['Room 1']))
        self.assertEqual(names(find(tree, 'cell', 'Choir'), 'tableCellRowHeadersIx'), ['Room 1'])      # the row header spans two rows
        self.assertEqual(names(find(tree, 'cell', '$4'), 'tableCellColumnHeadersIx'), ['Price'])
        self.assertEqual(names(find(tree, 'columnHeader', 'Size'), 'tableCellColumnHeadersIx'), ['Size'])

    def test_a_span_is_clamped_to_the_table_so_that_a_page_cannot_make_the_grid_huge(self):
        """HTML allows rowspan 65534 and colspan 1000: one cell of both would have filled 65 million slots."""
        cell = {'role': 'cell', '_dom': {'attrs': {'rowspan': '65534', 'colspan': '5000'}}}
        nodes = [{'role': 'table', '_dom': {'attrs': {}}}, {'role': 'row', '_dom': {'attrs': {}}}, cell]
        axtree.Converter().table(0, nodes, {0: [1], 1: [2]}, ['table', 'row', 'cell'])
        self.assertEqual((cell['tableCellRowSpan'], cell['tableCellColumnSpan'], nodes[0]['tableRowCount'], nodes[0]['tableColumnCount']), (1, 1000, 1, 1000))

    def test_a_row_span_ends_at_its_row_group_and_rowspan_0_reaches_it(self):
        """HTML clamps a span to the row group (<thead>, <tbody>) its row is in: a header cell with rowspan 2 over a one-row <thead> does not take a slot in the <tbody>, and rowspan 0 means "to the end of the group"."""
        def cell(**attrs): return {'role': 'cell', '_dom': {'attrs': attrs}}
        def row(group=None): return {'role': 'row', '_dom': {'attrs': {}, **({'group': group} if group else {})}}
        a, b, c = cell(rowspan='2', colspan='2px'), cell(), cell(rowspan='0')
        nodes = [{'role': 'table', '_dom': {'attrs': {}}}, row('head'), a, row('body'), b, row('body'), c]
        axtree.Converter().table(0, nodes, {0: [1, 3, 5], 1: [2], 3: [4], 5: [6]}, ['table', 'row', 'cell', 'row', 'cell', 'row', 'cell'])
        self.assertEqual((a['tableCellRowSpan'], a['tableCellColumnSpan'], b['tableCellColumnIndex'], c['tableCellRowSpan']), (1, 2, 0, 1))
        d = cell(rowspan='0')
        nodes = [{'role': 'table', '_dom': {'attrs': {}}}, row('body'), d, row('body'), cell(), row('body'), cell()]
        axtree.Converter().table(0, nodes, {0: [1, 3, 5], 1: [2], 3: [4], 5: [6]}, ['table', 'row', 'cell', 'row', 'cell', 'row', 'cell'])
        self.assertEqual(d['tableCellRowSpan'], 3)
        self.assertEqual(nodes[4]['tableCellColumnIndex'], 1)

    def test_a_table_is_named_from_its_caption(self):
        self.assertEqual(find(devtools_tree('tables'), 'table', 'Prices by size')['nameFrom'], 'caption')


class Sets(unittest.TestCase):
    def test_the_position_in_a_set_and_its_size_are_the_extensions_for_every_node(self):
        for page in PAGES: self.assertEqual(differences(page, ('posInSet', 'setSize')), [], page)

    def test_the_numbers_the_page_gives_are_used_and_a_marker_is_not_an_item(self):
        tree = devtools_tree('lists')
        first, second = [n for n in tree['nodes'] if n['role'] == 'listItem' and n.get('posInSet') in (31, 32)]
        self.assertEqual((first['posInSet'], first['setSize'], second['posInSet'], second['setSize']), (31, 90, 32, 90))
        self.assertTrue(all('posInSet' not in n for n in tree['nodes'] if n['role'] == 'listMarker'))
        self.assertEqual(find(tree, 'tree', 'Files')['setSize'], 2)

    def test_a_list_nested_in_an_item_is_a_set_of_its_own(self):
        tree = devtools_tree('lists')
        pear = parent_of(tree, next(n for n in tree['nodes'] if n['role'] == 'staticText' and n.get('name') == 'Pear'))
        self.assertEqual((pear['role'], pear['posInSet'], pear['setSize']), ('listItem', 2, 3))

    def test_native_radio_buttons_are_a_group_by_their_name_within_their_form(self):
        tree = devtools_tree('lists')
        radios = [(n['posInSet'], n['setSize']) for n in tree['nodes'] if n['role'] == 'radioButton' and n['htmlTag'] == 'input']
        self.assertIn((1, 2), radios); self.assertIn((2, 2), radios)      # 'Card' and 'Cash' in the form
        self.assertIn((1, 1), radios)      # the radio of that name outside the form is a group of its own

    def test_a_select_gives_the_position_of_its_selected_option_in_its_options(self):
        tree = devtools_tree('lists')
        large = find(tree, 'comboBoxSelect', 'Size of drink')
        self.assertEqual((large['posInSet'], large['setSize']), (3, 3))


def numbered(part):
    """(role, posInSet, setSize) of each item of a made-up tree `(role, level, *kids)`, in its order."""
    nodes, kids = [], {}
    def add(part):
        role, level, *below = part
        ix = len(nodes); nodes.append({'role': role, '_dom': {'attrs': {}}, **({'hierarchicalLevel': level} if level else {})})
        kids[ix] = [add(kid) for kid in below]
        return ix
    add(part)
    axtree.Converter().sets(nodes, kids, [n['role'] for n in nodes])
    return [(n['role'], n['posInSet'], n['setSize']) for n in nodes if 'posInSet' in n]


def summary(): return ('details', None, ('disclosureTriangle', None))
def entry(*kids, level=1): return ('listItem', level, *kids)


class SummariesInAList(unittest.TestCase):
    """AXTree::PopulateOrderedSetItemsMap keeps the items of each level apart: a list item has one and a summary below it has none."""
    def test_a_lone_one_is_the_first_of_one(self):
        found = numbered(('list', None, entry(), entry(summary()), entry()))
        self.assertEqual(found, [('listItem', 1, 3), ('listItem', 2, 3), ('disclosureTriangle', 1, 1), ('listItem', 3, 3)])

    def test_one_in_each_item_are_counted_among_themselves_and_so_are_the_items(self):
        found = numbered(('list', None, entry(summary()), entry(summary())))
        self.assertEqual(found, [('listItem', 1, 2), ('disclosureTriangle', 1, 2), ('listItem', 2, 2), ('disclosureTriangle', 2, 2)])

    def test_ones_side_by_side_outside_a_list_are_one_set(self):
        found = numbered(('rootWebArea', None, ('genericContainer', None, summary(), summary(), summary())))
        self.assertEqual(found, [('disclosureTriangle', 1, 3), ('disclosureTriangle', 2, 3), ('disclosureTriangle', 3, 3)])

    def test_the_list_s_size_is_that_of_its_items(self):
        nodes = [{'role': r, '_dom': {'attrs': {}}} for r in ('list', 'listItem', 'details', 'disclosureTriangle', 'listItem')]
        for i in (1, 4): nodes[i]['hierarchicalLevel'] = 1
        axtree.Converter().sets(nodes, {0: [1, 4], 1: [2], 2: [3]}, [n['role'] for n in nodes])
        self.assertEqual(nodes[0]['setSize'], 2)

    def test_the_items_of_a_deeper_level_start_again_after_a_higher_one(self):
        item = lambda level: ('treeItem', level)
        self.assertEqual([(p, size) for _, p, size in numbered(('tree', None, item(1), item(2), item(2), item(1), item(2)))], [(1, 2), (1, 2), (2, 2), (2, 2), (1, 1)])


class Edges(unittest.TestCase):
    """Cases the recorded pages do not hold, found by reading the diff."""
    def test_a_role_number_is_taken_for_a_role_only_where_the_protocol_names_the_node_as_it_did(self):
        self.assertEqual(node_facts.role_of({'chromeRole': {'value': 212}, 'role': {'value': 'gridcell'}}), 'gridCell')
        self.assertEqual(node_facts.role_of({'chromeRole': {'value': 212}, 'role': {'value': 'something else'}}), 'unknown')
        self.assertEqual(node_facts.role_of({'chromeRole': {'value': 13}, 'role': {'value': 'cell'}}), 'cell')

    def test_the_summary_of_a_named_details_is_a_grouped_disclosure_triangle(self):
        self.assertEqual(node_facts.role_of({'chromeRole': {'value': 210}, 'role': {'value': 'DisclosureTriangleGrouped'}}), 'disclosureTriangleGrouped')
        self.assertEqual(node_facts.role_of({'chromeRole': {'value': 210}, 'role': {'value': 'something else'}}), 'unknown')
        self.assertEqual(node_facts.role_of({'chromeRole': {'value': 37}, 'role': {'value': 'DisclosureTriangle'}}), 'disclosureTriangle')

    def test_a_box_that_is_a_point_is_off_screen_wherever_it_stands(self):
        view = {'pageX': 0, 'pageY': 0, 'clientWidth': 1904, 'clientHeight': 1041}
        def off(box):      # of a node the focus can reach, with nothing round it
            dom = page_dom.Dom.__new__(page_dom.Dom); dom.by_backend = {1: {'tag': 'button', 'up': None, 'bounds': box}}
            return dom.is_offscreen(1, view, True)
        self.assertTrue(off([440, 152, 0, 0]))      # a visually hidden button of 0x0 inside the window
        self.assertFalse(page_dom.is_offscreen([440, 152, 0, 0], view))      # a node the focus cannot reach is not told
        self.assertFalse(off([868, 3500 - 3000, 20, 0]))      # a box with one side is not: the fleet does not say it of such links and buttons
        self.assertFalse(off([440, 152, 0, 19]))
        self.assertFalse(page_dom.is_offscreen([440, 152, 120, 20], view))
        self.assertTrue(page_dom.is_offscreen([440, -42, 120, 27], view))      # above the window: as it was
        self.assertFalse(page_dom.is_offscreen(None, view))      # no box at all says nothing

    def test_summaries_of_details_of_one_name_are_one_group_in_their_document(self):
        roles = ['rootWebArea', 'details', 'disclosureTriangleGrouped', 'details', 'disclosureTriangleGrouped', 'details', 'disclosureTriangleGrouped', 'rootWebArea', 'details', 'disclosureTriangleGrouped']
        names = ['', 'm', '', 'm', '', 'other', '', '', 'm', '']
        nodes = [{'_dom': {'tag': 'details', 'attrs': {'name': n} if n else {}}} for n in names]
        nodes.append({'_dom': {'tag': 'div', 'attrs': {'name': 'm'}}}); roles.append('disclosureTriangleGrouped')      # under a named div, which is no details
        axtree.Converter.details_groups(nodes, roles, {1: 0, 2: 1, 3: 0, 4: 3, 5: 0, 6: 5, 8: 7, 9: 8, 10: 7})
        self.assertEqual([(nodes[i]['posInSet'], nodes[i]['setSize']) for i in (2, 4, 6, 9)], [(1, 2), (2, 2), (1, 1), (1, 1)])
        self.assertNotIn('posInSet', nodes[10])

    def test_radio_buttons_of_one_name_in_two_documents_are_two_groups(self):
        roles = ['rootWebArea', 'radioButton', 'rootWebArea', 'radioButton']
        nodes = [{'_dom': {'tag': 'input', 'form': None, 'attrs': {'type': 'radio', 'name': 'q'}}} for _ in roles]
        axtree.Converter.radio_groups(nodes, roles, {1: 0, 3: 2})
        self.assertEqual([(nodes[i]['posInSet'], nodes[i]['setSize']) for i in (1, 3)], [(1, 1), (1, 1)])

    def test_a_contenteditable_link_is_still_a_link_and_an_editing_host_activates(self):
        d = {'tag': 'a'}
        self.assertEqual(axtree.Converter.action_verb('link', d, {'contenteditable': 'true', 'href': '#'}, None, {}), 'jump')
        self.assertEqual(axtree.Converter.action_verb('genericContainer', {'tag': 'div'}, {'contenteditable': 'true'}, None, {}), 'activate')


class Clickable(unittest.TestCase):
    def test_a_node_is_clickable_when_the_extensions_is_and_not_otherwise(self):
        """NVDA says "clickable" for the verb `click` and for no other: the 'clickable' units of step 2's measurement were a <label> with no listener of the page's own, flagged by DOMSnapshot because the browser acts on a click there."""
        for page in PAGES:
            ext, dev = extension_tree(page), devtools_tree(page)
            wrong = [(e['role'], e.get('name', '')[:30], e.get('defaultActionVerb'), d.get('defaultActionVerb')) for e, d in zip(ext['nodes'], dev['nodes']) if (e.get('defaultActionVerb') == 'click') != (d.get('defaultActionVerb') == 'click')]
            self.assertEqual(wrong, [], page)

    def test_a_label_is_clickable_only_when_the_page_listens_for_a_click_on_it(self):
        tree = devtools_tree('lists')
        verbs = {n.get('htmlId'): n['defaultActionVerb'] for n in tree['nodes'] if n['role'] == 'labelText' and n.get('htmlId')}
        self.assertEqual((verbs['clicklabel'], verbs['plainlabel']), ('click', 'clickAncestor'))

    def test_the_labels_of_a_form_are_not_clickable(self):
        """The label of a field has no listener of the page's own: it was `click` (and "clickable" with the field's name in front of it) for every label of every form (fixtures/devtools/signup)."""
        self.assertEqual({n['defaultActionVerb'] for n in convert('signup')['nodes'] if n['role'] == 'labelText'}, {'clickAncestor'})

    def test_the_verb_of_a_role_is_the_one_chromium_gives_it(self):
        """A radio button checks (it was `select`), a tab on a button is clicked and a menu item selected, a disclosure triangle presses, a native select opens."""
        tree = devtools_tree('clickable')
        verbs = {n.get('htmlId'): n['defaultActionVerb'] for n in tree['nodes'] if n.get('htmlId')}
        ext = {n.get('htmlId'): n.get('defaultActionVerb') for n in extension_tree('clickable')['nodes'] if n.get('htmlId')}
        for ident in ('in-radio-own', 'r-mi-radio', 'r-toggle', 'sum-plain', 'sel-plain', 'opt', 'r-slider', 'r-spin', 'd-role-tab-own', 'in-chk-own', 'btn-own', 'a-href', 'ta-plain', 'in-num'):
            self.assertIn(ident, verbs, ident)
            if ext[ident]: self.assertEqual(verbs[ident], ext[ident], ident)      # where the extension names a verb (it names none for a node nothing acts on)
        self.assertEqual(verbs['in-radio-own'], 'check'); self.assertEqual(verbs['r-slider'], 'click'); self.assertEqual(verbs['sum-plain'], 'press')

    def test_the_labels_the_page_listens_to_are_matched_to_the_snapshots_by_their_order(self):
        strings = ['label', 'div', 'LABEL']
        snapshot = {'strings': strings, 'documents': [{'nodes': {'nodeName': [0, 1, 2, 1], 'backendNodeId': [10, 11, 12, 13], 'parentIndex': [-1, 0, 0, 1], 'isClickable': {'index': [0, 2]}}}]}
        answer = lambda flags: {'result': {'value': json.dumps(flags)}}
        self.assertEqual(page_raw.label_listeners(answer([0, 1]), snapshot), [12])
        self.assertEqual(page_raw.label_listeners(answer([1, 0]), snapshot), [10])
        self.assertEqual(page_raw.label_listeners(answer([1]), snapshot), [], 'a page that changed between the two questions: no label is taken for another')
        self.assertEqual(page_raw.label_listeners({'exceptionDetails': {}}, snapshot), [])

    def test_a_label_in_a_shadow_root_is_not_one_the_page_script_counted(self):
        strings = ['label', 'div']
        nodes = {'nodeName': [1, 1, 0, 0], 'backendNodeId': [10, 11, 12, 13], 'parentIndex': [-1, 0, 1, 0], 'shadowRootType': {'index': [1], 'value': [0]}}
        self.assertEqual(page_raw.label_listeners({'result': {'value': '[1]'}}, {'strings': strings, 'documents': [{'nodes': nodes}]}), [13])


class Values(unittest.TestCase):
    def test_a_field_holds_the_value_the_page_gave_it_and_a_range_the_words_the_page_gave_it(self):
        self.assertEqual(differences('lists', ('value',)), [])
        tree = devtools_tree('lists')
        self.assertEqual(find(tree, 'textField', 'Preset')['value'], 'preset')
        self.assertEqual(find(tree, 'slider', 'Volume')['value'], 'three of ten')

    def test_the_description_of_a_node_and_where_it_comes_from_are_the_extensions(self):
        """A button's title, an aria-description, two aria-describedby (one of them hidden), an image's title, a title the same as the name and a description that holds a link: all as the extension has them."""
        norm = lambda d: [(a, b, f, None if v == 'none' else v, None if w == 'none' else w) for a, b, f, v, w in d]
        self.assertEqual(norm(differences('lists', ('description', 'descriptionFrom'))), [])
        tree = devtools_tree('lists')
        self.assertEqual((find(tree, 'button', 'Save')['description'], find(tree, 'button', 'Save')['descriptionFrom']), ('Saves your work', 'title'))
        self.assertEqual(find(tree, 'button', 'Share')['descriptionFrom'], 'ariaDescription')

    def test_a_link_goes_somewhere_only_when_it_has_an_address(self):
        """An anchor with no href and a role=link are not linked: only the ones that go somewhere (and their text) are."""
        self.assertEqual(differences('clickable', ('state',)), [])
        tree = devtools_tree('clickable')
        self.assertNotIn('linked', find(tree, 'link', 'Own anchor without href')['state'])
        self.assertTrue(find(tree, 'link', 'Plain link')['state']['linked'])


class TablePageUnits(unittest.TestCase):
    """The shapes of the units A11-229's structure measurement (step 2) lost on table pages, on a page written for them (sample-suite/pages/fields/table-pages.html, fixtures/structure/devtools-table-pages, A11-574). The
    extension was removed before the page was written, so what is expected is what the fleet's NVDA said of the same shapes on the measured pages: the header words with a cell, and no "clickable" on a label."""
    @classmethod
    def setUpClass(cls): cls.tree = devtools_tree('table-pages')

    def headers(self, cell, field='tableCellColumnHeadersIx'): return [self.tree['nodes'][i]['name'] for i in cell.get(field, [])]

    def labelled(self, box): return self.tree['nodes'][find(self.tree, 'checkBox', box)['labelledByIx'][0]]

    def inside(self, role, name):
        """The node and everything below it."""
        top = find(self.tree, role, name); out = [top]
        for node in self.tree['nodes'][top['ix'] + 1:]:
            if node['depth'] <= top['depth']: return out
            out.append(node)
        return out

    def test_a_cell_with_a_link_in_it_names_the_header_of_its_column(self):
        """Units 7 and 8 (links, Companies House 00000086 and 00000006): the fleet said `row 2, View slash Download (...), column 3`."""
        self.assertEqual(self.headers(find(self.tree, 'cell', 'View PDF of the annual statement')), ['View / Download'])

    def test_a_cell_with_a_list_in_it_names_the_header_of_its_column(self):
        """Units 9 and 10 (lists, Companies House 00000006): `row 14, Description (...), column 2, list` and `View slash Download (...), column 3, list`."""
        self.assertEqual(self.headers(find(self.tree, 'cell', 'Adoption of articles Change of name')), ['What was filed'])
        self.assertEqual(self.headers(find(self.tree, 'cell', 'View PDF of the resolution View PDF of the articles')), ['View / Download'])

    def test_a_cell_under_two_header_rows_names_both_headers_the_upper_first(self):
        """The words missing from the legislation changes table: `Made by Affecting Provision, column 7` was said as `column 7`."""
        self.assertEqual(self.headers(find(self.tree, 'cell', 'art. 1')), ['Made by', 'Affecting Provision'])
        self.assertEqual(self.headers(find(self.tree, 'cell', 'Applied')), ['Status'])

    def test_a_cell_of_a_table_with_no_header_section_names_its_row_and_its_column(self):
        """The words missing from the Beaufort scale: `row 13, Interpretation, column 2` was said as `row 13, column 2`."""
        flat = find(self.tree, 'cell', 'Flat')
        self.assertEqual((self.headers(flat, 'tableCellRowHeadersIx'), self.headers(flat)), (['0'], ['Sea state']))

    def test_the_hidden_label_of_a_search_field_and_the_label_around_a_checkbox_are_not_clickable(self):
        """Units 1 to 6 (landmarks and formFields, both Companies House pages): `search landmark, clickable, ...` and `clickable, Show filing type, ...`. The browser acts on a click on a label, and the page listens for none."""
        search = self.tree['nodes'][find(self.tree, 'textField', 'Search for a record')['labelledByIx'][0]]
        self.assertEqual((search['defaultActionVerb'], self.labelled('Show filing type')['defaultActionVerb']), ('clickAncestor', 'clickAncestor'))

    def test_a_label_the_page_listens_to_is_clickable(self):
        """The control for the units above: the page's own listener still counts."""
        self.assertEqual(self.labelled('Show notes')['defaultActionVerb'], 'click')

    def test_nothing_in_the_search_landmark_or_the_group_of_the_checkbox_is_clickable(self):
        """Units 1 to 6 as NVDA meets them: "clickable" is said for a `click` on the node or above it."""
        nodes = self.inside('search', 'Find a record') + self.inside('region', 'Filter by category')
        self.assertEqual([(n['role'], n.get('name', '')) for n in nodes if n['defaultActionVerb'] == 'click'], [])


# ------------------------------------------------------------------------------------------------ a list of nodes brought up to date (A11-229, step 2)
# `Converter.patch` makes again the nodes that can have changed and takes the rest of the list as it was; the list it gives is the one `convert` gives of the page as it is now.

class FieldsAFormAsksFor(unittest.TestCase):
    """A11-627: the protocol gives `required` to a text field and not to a searchbox, a select or a radio that have the attribute; NVDA on the fleet says it of all of them (NIST's and ox.ac.uk's on the development set)."""
    def test_every_field_with_the_attribute_is_required_and_no_other_element(self):
        tree = converted('required-fields', 'tree.json.gz')
        required = [(n.get('htmlTag'), n['role']) for n in tree['nodes'] if n['state'].get('required')]
        self.assertEqual(required, [('input', 'searchBox'), ('select', 'comboBoxSelect'), ('input', 'radioButton'), ('input', 'textField'), ('textarea', 'textField'), ('div', 'textField')])      # not the range or the submit button; the last says so by `aria-required`


class BoxesThatClip(unittest.TestCase):
    """A11-627: which focusable elements the boxes that contain them clip away, on a recorded page of Chromium's."""
    def test_one_is_clipped_by_the_boxes_that_contain_it_and_by_no_other(self):
        links = {n['name']: 'clippedBy' in n for n in converted('clipped', 'tree.json.gz')['nodes'] if n['role'] == 'link'}
        self.assertEqual(links, {'Seen': False, 'In a shut drawer': True, 'Placed outside its parent': False, 'Fixed to the window': False, 'Placed within a shut box': True,
                                 'First of the list': False, 'Below the fold of the list': True})


def dom_of(*elements):
    """A `Dom` of elements one within the other, outermost first, the last one the element asked about: each is (bounds, style, and, where it has them, `tag` and `attrs`)."""
    dom = object.__new__(page_dom.Dom)
    dom.by_backend = {i + 1: {'bounds': e[0], 'style': e[1], 'tag': 'div', 'attrs': {}, 'up': i or None, **(e[2] if len(e) > 2 else {})} for i, e in enumerate(elements)}
    return dom


class WhichBoxClips(unittest.TestCase):
    """A11-627: `Dom.clipped_by` on boxes made for one rule each. A link 100 by 20 at (0, 100); `HIDDEN` clips both ways."""
    HIDDEN = {'overflow-x': 'hidden', 'overflow-y': 'hidden'}
    LINK, SHUT, OPEN = [0, 100, 100, 20], [0, 0, 500, 0], [0, 0, 500, 500]

    def clipper(self, *elements): return dom_of(*elements).clipped_by(len(elements))

    def test_the_box_that_cuts_it_off_is_named(self):
        self.assertEqual(self.clipper((self.SHUT, self.HIDDEN), (self.LINK, {})), 1)
        self.assertIsNone(self.clipper((self.OPEN, self.HIDDEN), (self.LINK, {})))
        self.assertIsNone(self.clipper((self.SHUT, {}), (self.LINK, {})))      # a box of no height that clips nothing

    def test_a_box_of_no_width_or_height_is_shut(self):
        dom = dom_of((self.SHUT, {}), ([0, 0, 0, 500], {}), (self.OPEN, {}), (None, {}))
        self.assertEqual([dom.is_shut(n) for n in (1, 2, 3, 4)], [True, True, False, False])

    def test_one_axis_that_clips_is_enough(self):
        self.assertEqual(self.clipper(([200, 0, 50, 500], {'overflow-x': 'clip', 'overflow-y': 'visible'}), (self.LINK, {})), 1)

    def test_what_two_boxes_leave_of_it_is_what_both_leave(self):
        self.assertEqual(self.clipper(([0, 0, 40, 500], self.HIDDEN), ([60, 0, 100, 500], self.HIDDEN), (self.LINK, {})), 1)

    def test_a_positioned_element_leaves_the_boxes_that_do_not_place_it(self):
        absolute, shut = (self.LINK, {'position': 'absolute'}), (self.SHUT, self.HIDDEN)
        self.assertIsNone(self.clipper(shut, absolute))
        self.assertIsNone(self.clipper(shut, (self.LINK, {'position': 'fixed'})))
        for placed in ({'position': 'relative'}, {'transform': 'matrix(1, 0, 0, 1, 0, 0)'}):
            self.assertEqual(self.clipper((self.SHUT, {**self.HIDDEN, **placed}), absolute), 1, placed)
        self.assertIsNone(self.clipper(shut, (self.OPEN, {'position': 'absolute'}), (self.LINK, {})))      # it is placed with the positioned box above it, which leaves the shut one

    def test_a_box_that_overflow_does_not_apply_to_clips_nothing(self):
        for display in ('inline', 'table-row'):
            self.assertIsNone(self.clipper((self.SHUT, {**self.HIDDEN, 'display': display}), (self.LINK, {})), display)

    def test_what_is_in_the_top_layer_is_cut_off_by_nothing_above_it(self):
        self.assertIsNone(self.clipper((self.SHUT, self.HIDDEN), (self.LINK, {}, {'attrs': {'popover': None}})))
        self.assertIsNone(self.clipper((self.SHUT, self.HIDDEN), (self.OPEN, {}, {'attrs': {'popover': None}}), (self.LINK, {})))

    def test_an_inline_element_is_as_large_as_what_is_in_it(self):
        """The IRS page 18102's picture links: each link's own box is a line under its image, past the box that clips both, and the fleet does not call them off screen."""
        box, line, image = ([0, 0, 500, 100], self.HIDDEN), ([0, 100, 500, 16], {'display': 'inline'}), [0, 0, 500, 100]
        dom = dom_of(box, line, (image, {'display': 'inline'})); dom.by_backend[2]['children'] = [3]
        self.assertIsNone(dom.clipped_by(2))
        self.assertEqual(self.clipper(box, line), 1)      # the same link with nothing in it

    def test_what_is_positioned_out_of_an_inline_element_does_not_make_it_larger_and_what_has_no_box_does_not_hide_what_it_holds(self):
        box, line, image = ([0, 0, 500, 100], self.HIDDEN), ([0, 100, 500, 16], {'display': 'inline'}), [0, 0, 500, 100]
        for position, clipper in (('static', None), ('absolute', 1), ('fixed', 1)):
            dom = dom_of(box, line, (image, {'position': position})); dom.by_backend[2]['children'] = [3]
            self.assertEqual(dom.clipped_by(2), clipper, position)
        dom = dom_of(box, line, (None, {}), (image, {})); dom.by_backend[2]['children'] = [3]; dom.by_backend[3]['children'] = [4]
        self.assertIsNone(dom.clipped_by(2))

    def test_an_svg_clips_what_it_holds_though_its_box_is_inline(self):
        svg = (self.SHUT, {**self.HIDDEN, 'display': 'inline'}, {'tag': 'svg'})
        self.assertEqual(self.clipper(svg, (self.LINK, {})), 1)

    def test_the_document_s_own_boxes_and_a_box_of_no_size_say_nothing(self):
        self.assertIsNone(self.clipper((self.SHUT, self.HIDDEN, {'tag': 'body'}), (self.LINK, {})))
        self.assertIsNone(self.clipper((self.SHUT, self.HIDDEN), ([0, 100, 0, 20], {})))


class WhatClipsIsWatched(unittest.TestCase):
    """A11-627: an incremental read keeps the boxes and styles of the last full one, so a change of any style `clipped_by` reads must ask for a full one: the probe's layout digest covers each that the restyle does not copy."""
    def test_every_style_read_is_copied_by_a_restyle_or_is_in_the_layout_digest(self):
        digest = page_script.LISTENER[page_script.LISTENER.index('const boxesOf'):page_script.LISTENER.index('return {boxes, shadows, active}')]
        for style in set(page_raw.STYLES) - set(incremental.COSMETIC):
            camel = re.sub(r'-(\w)', lambda m: m.group(1).upper(), style)
            self.assertIn(f'cs.{camel}', digest, style)


class Patching(unittest.TestCase):
    def setUp(self):
        with gzip.open(os.path.join(HERE, 'fixtures', 'structure', 'devtools-lists.json.gz'), 'rt') as f: self.raw = json.load(f)
        self.converter = axtree.Converter(); self.dom = page_dom.Dom(self.raw['dom'], self.raw['listeners']); self.raw['_dom'] = self.dom
        self.first = self.converter.convert(self.raw, retain=True)
        self.ax = {n['nodeId']: n for n in self.raw['ax']}

    def now(self, changed=(), page=None, viewport=None):
        """The list `patch` makes after the AX nodes in `changed` were replaced, and the list `convert` makes of the same page."""
        page = page or self.raw['page']; viewport = viewport or self.raw['viewport']
        ax = dict(self.ax); ax.update({n['nodeId']: n for n in changed})
        patched = self.converter.patch(ax, {n['nodeId'] for n in changed}, set(), self.dom, page, viewport)
        twin = axtree.Converter(); twin.uids = dict(self.converter.uids); twin.next_uid = self.converter.next_uid
        whole = twin.convert(dict(self.raw, ax=list(ax.values()), page=page, viewport=viewport))
        return patched, whole

    def node(self, role, name=None):
        return next(n for n in self.ax.values() if n.get('role', {}).get('value') == role and (name is None or n.get('name', {}).get('value') == name))

    def focused(self, node, on=True):
        props = [p for p in node.get('properties', []) if p['name'] != 'focused']
        return dict(node, properties=[*props, {'name': 'focused', 'value': {'type': 'booleanOrUndefined', 'value': True}}] if on else props)

    def test_nothing_changed_is_the_list_that_was_made(self):
        patched, whole = self.now()
        self.assertEqual(patched, whole); self.assertEqual(patched['nodes'], self.first['nodes'])

    def test_the_focus_moved_from_one_node_to_another(self):
        old = next(n for n in self.ax.values() if any(p['name'] == 'focused' for p in n.get('properties', [])) and n['role']['value'] != 'RootWebArea')
        new = self.node('link')
        patched, whole = self.now([self.focused(old, on=False), self.focused(new)])
        self.assertEqual(patched, whole)
        self.assertEqual(patched['focusIx'], next(n['ix'] for n in patched['nodes'] if n.get('backendId') == new['backendDOMNodeId']))
        self.assertEqual(sum(1 for n in patched['nodes'] if n['state'].get('focused')), 1)

    def test_the_nodes_that_did_not_change_are_the_ones_that_were_made(self):
        patched, whole = self.now([self.focused(self.node('link'))])
        same = sum(1 for a, b in zip(patched['nodes'], self.first['nodes']) if a is b)
        self.assertGreater(same, len(self.first['nodes']) - 12)

    def test_the_name_of_a_node_that_is_no_ones_text_can_change(self):
        link = self.node('link'); renamed = dict(link, name=dict(link['name'], value='a new name'))
        patched, whole = self.now([renamed])
        self.assertEqual(patched, whole)
        self.assertEqual(next(n for n in patched['nodes'] if n.get('backendId') == link['backendDOMNodeId'])['name'], 'a new name')

    def test_the_text_of_a_text_is_the_marks_of_every_node_above_it_and_is_not_patched(self):
        text = self.node('StaticText', next(n['name']['value'] for n in self.ax.values() if n.get('role', {}).get('value') == 'StaticText' and n['name']['value'].strip()))
        with self.assertRaises(axtree.Unpatchable): self.now([dict(text, name=dict(text['name'], value='other words'))])

    def test_a_field_whose_text_changed_is_not_patched(self):
        field = self.node('textbox')
        with self.assertRaises(axtree.Unpatchable): self.now([dict(field, value={'type': 'string', 'value': 'changed'})])

    def test_a_state_other_than_the_focus_is_not_patched(self):
        box = self.node('checkbox'); flipped = dict(box, properties=[dict(p, value=dict(p['value'], value='true' if p['value']['value'] != 'true' else 'false')) if p['name'] == 'checked' else p for p in box['properties']])
        with self.assertRaises(axtree.Unpatchable): self.now([flipped])

    def test_the_page_scrolled(self):
        viewport = dict(self.raw['viewport'], pageY=self.raw['viewport'].get('pageY', 0) + 2000)
        patched, whole = self.now(viewport=viewport)
        self.assertEqual(patched, whole)
        self.assertNotEqual([n['state'].get('offscreen') for n in patched['nodes']], [n['state'].get('offscreen') for n in self.first['nodes']])

    def test_the_address_of_the_page_changed_without_a_load(self):
        patched, whole = self.now(page=dict(self.raw['page'], url=self.raw['page']['url'] + '#route'))
        self.assertEqual(patched, whole); self.assertTrue(patched['nodes'][0]['docUrl'].endswith('#route'))

    def test_the_caret_moved_in_the_field_that_has_the_focus(self):
        patched, whole = self.now(page=dict(self.raw['page'], caret=[1, 2]))
        self.assertEqual(patched, whole)

    def test_a_look_that_changed_is_patched_where_the_style_was_set(self):
        link = self.node('link'); backend = link['backendDOMNodeId']
        self.dom.get(backend)['style']['color'] = 'rgb(1, 2, 3)'
        patched = self.converter.patch(self.ax, set(), {backend}, self.dom, self.raw['page'], self.raw['viewport'])
        twin = axtree.Converter(); twin.uids = dict(self.converter.uids); twin.next_uid = self.converter.next_uid
        self.assertEqual(patched, twin.convert(self.raw))
        self.assertEqual(next(n for n in patched['nodes'] if n.get('backendId') == backend)['color'], 0xff010203)

    def test_a_page_that_was_not_converted_with_retain_cannot_be_patched(self):
        converter = axtree.Converter(); converter.convert(self.raw)
        with self.assertRaises(axtree.Unpatchable): converter.patch(self.ax, set(), set(), self.dom, self.raw['page'], self.raw['viewport'])


class MarkingText(unittest.TestCase):
    """Where the words and sentences of a text start are found once for each distinct text (a container holds the text of what is in it, so the same string comes up at each level of the tree) and the table of them is bounded."""
    def setUp(self): node_words.MARKS.clear(); node_words.MARKED[0] = 0

    def test_the_marks_of_a_text_are_the_same_the_second_time_and_a_caller_may_change_what_it_is_given(self):
        first = node_words.word_bounds('Pick a section. Then go.')
        first[0].append(99)
        self.assertEqual(node_words.word_bounds('Pick a section. Then go.'), ([0, 5, 7, 14, 16, 21, 23], [4, 6, 14, 15, 20, 23, 24]))
        sentences = node_words.sentence_starts('Pick a section. Then go.'); sentences.append(99)
        self.assertEqual(node_words.sentence_starts('Pick a section. Then go.'), [0, 16])

    def test_a_long_text_is_not_kept(self):
        node_words.word_bounds('word ' * (node_words.MARKED_LONGEST // 4)); self.assertEqual(len(node_words.MARKS), 0)

    def test_the_table_is_emptied_before_it_holds_more_than_its_limit(self):
        for i in range(node_words.MARKED_LIMIT // 1000 + 5): node_words.word_bounds(f'{i} ' + 'x' * 998)
        self.assertLessEqual(node_words.MARKED[0], node_words.MARKED_LIMIT)
        self.assertEqual(node_words.MARKED[0], sum(len(key[1]) for key in node_words.MARKS))


if __name__ == '__main__': unittest.main()
