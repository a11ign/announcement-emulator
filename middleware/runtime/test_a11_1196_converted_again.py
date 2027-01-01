"""A11-1196: a page read whole again is converted again only where the browser's answer changed (converted_again.py), and the tree is the tree a conversion from scratch gives.

The pages are made here (`Made`): each read answers what the made page holds at that moment, as `page_raw.fetch` gets it from a browser. The last tests change the recorded pages of fixtures/structure at random."""
import contextlib, itertools, json, os, random, tempfile, unittest
from types import SimpleNamespace
from unittest import mock

import axtree, incremental, node_facts, page_dom, page_raw
import converted_again
from test_incremental import Browser, copy_of, load

STYLE = dict.fromkeys(page_raw.STYLES, 'none') | {'display': 'block', 'color': 'rgb(0, 0, 0)', 'background-color': 'rgb(255, 255, 255)', 'font-size': '16px', 'font-weight': '400', 'font-style': 'normal',
                                                  'visibility': 'visible', 'overflow-x': 'visible', 'overflow-y': 'visible', 'position': 'static', 'content-visibility': 'visible'}
IDS = itertools.count(1)      # for the boxes of a line of text, which a browser numbers anew at each read
CHROME_ROLES = {name: number for number, name in node_facts.ROLES.items()}


def role(name): return {'chromeRole': {'value': CHROME_ROLES[name]}, 'role': {'value': name}}


class Element:
    """One node of a made page: what the DOMSnapshot says of it, and what the accessibility tree does (`role` None: an element the tree does not hold)."""
    def __init__(self, tag, role=None, name='', attrs=None, box=(0, 0, 100, 20), style=None, text=None, properties=()):
        self.backend, self.tag, self.role, self.name, self.text = next(IDS) + 1000, tag, role, name, text
        self.attrs, self.box, self.style, self.properties, self.children = dict(attrs or {}), list(box) if box else None, STYLE | (style or {}), dict(properties), []

    def add(self, *children): self.children.extend(children); return self

    def walk(self):
        yield self
        for child in self.children: yield from child.walk()


def words(text, box=(0, 0, 100, 20)): return Element('#text', 'staticText', text, box=box, text=text)


def ax_nodes(element, parent):
    """The AX nodes of an element and what is in it; an element with no role hangs what it holds on the one above."""
    if element.role is None:
        out = []
        for child in element.children: out += ax_nodes(child, parent)
        return out
    node_id = str(element.backend)
    node = {'nodeId': node_id, 'backendDOMNodeId': element.backend, 'ignored': False, **role(element.role), 'childIds': [], 'name': {'value': element.name},
            'properties': [{'name': k, 'value': {'value': v}} for k, v in element.properties.items()]}
    if parent: node['parentId'] = parent['nodeId']; parent['childIds'].append(node_id)
    out = [node]
    for child in element.children: out += ax_nodes(child, node)
    if element.text is not None:
        line = {'nodeId': f'-{next(IDS)}', 'parentId': node_id, 'ignored': False, **role('inlineTextBox'), 'childIds': [], 'name': {'value': element.text}, 'properties': []}
        node['childIds'].append(line['nodeId']); out.append(line)
    return out


class Made:
    """A page: a document with `body` in it, scrolled to `scroll`."""
    def __init__(self, *children):
        self.body = Element('body', 'genericContainer', box=(0, 0, 800, 3000)).add(*children)
        self.root = Element('#document', 'rootWebArea', box=(0, 0, 800, 3000)).add(self.body)
        self.scroll, self.title, self.url = 0, 'Made', 'https://made.example/'

    def raw(self):
        strings = []
        def s(value):
            if value not in strings: strings.append(value)
            return strings.index(value)
        nodes = {'backendNodeId': [], 'parentIndex': [], 'nodeName': [], 'nodeType': [], 'nodeValue': [], 'attributes': [], 'isClickable': {'index': []}}
        layout = {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}
        def visit(element, parent):
            here = len(nodes['backendNodeId'])
            for key, value in (('backendNodeId', element.backend), ('parentIndex', parent), ('nodeName', s(element.tag.upper())), ('nodeType', 9 if element.tag == '#document' else 3 if element.text is not None else 1),
                               ('nodeValue', s(element.text) if element.text is not None else -1), ('attributes', [s(x) for pair in element.attrs.items() for x in pair])): nodes[key].append(value)
            if element.box:
                layout['nodeIndex'].append(here); layout['text'].append(-1); layout['bounds'].append(list(element.box))
                layout['styles'].append([s(element.style[name]) for name in page_raw.STYLES])
            for child in element.children: visit(child, here)
        visit(self.root, -1)
        return {'ax': ax_nodes(self.root, None), 'dom': {'documents': [{'nodes': nodes, 'layout': layout, 'frameId': s('main'), 'baseURL': -1}], 'strings': strings},
                'viewport': {'pageX': 0, 'pageY': self.scroll, 'clientWidth': 800, 'clientHeight': 600},
                'page': {'url': self.url, 'title': self.title, 'readyState': 'complete', 'lang': 'en', 'language': 'en', 'caret': None}, 'listeners': []}


class Reading(unittest.TestCase):
    """A made page read whole, then read whole again after it has changed."""
    def setUp(self):
        self.heading = Element('h1', 'heading', 'News', box=(0, 0, 800, 40), properties={'level': 1}).add(words('News', box=(0, 0, 60, 40)))
        self.button = Element('button', 'button', 'Open', {'aria-label': 'Open'}, box=(0, 60, 80, 20), properties={'focusable': True})
        self.link = Element('a', 'link', 'Below', {'href': '/below'}, box=(0, 900, 80, 20), style={'display': 'inline'}, properties={'focusable': True, 'url': 'https://made.example/below'}).add(words('Below', box=(0, 900, 80, 20)))
        self.drawer = Element('div', 'genericContainer', box=(0, 100, 200, 100), style={'overflow-x': 'hidden', 'overflow-y': 'hidden'})
        self.inside = Element('button', 'button', 'In the drawer', box=(0, 120, 80, 20), properties={'focusable': True})
        self.picture = Element('img', 'image', 'A cat', {'alt': 'A cat', 'src': 'cat.png'}, box=(0, 220, 10, 10))
        self.formula = Element('math', 'math', box=(0, 240, 50, 20), attrs={}).add(Element('mi', box=(0, 240, 10, 20)).add(words('x', box=(0, 240, 10, 20))))
        self.status = Element('div', 'status', box=(0, 270, 200, 20), properties={'live': 'polite'}).add(words('Ready', box=(0, 270, 50, 20)))
        self.cell = Element('td', 'cell', box=(0, 300, 100, 20)).add(words('1', box=(0, 300, 10, 20)))
        self.table = Element('table', 'table', box=(0, 300, 100, 20)).add(Element('tr', 'row', box=(0, 300, 100, 20)).add(self.cell))
        self.made = Made(self.heading, self.button, self.drawer.add(self.inside), self.picture, self.formula, self.status, self.table, self.link)
        self.reader = incremental.Reader(); self.first = self.read()

    def read(self):
        self.raw = self.made.raw()
        return self.reader.full(Browser(self.raw).call_many, 'a change')

    def from_scratch(self):
        twin = axtree.Converter(); twin.uids = dict(self.reader.converter.uids); twin.next_uid = self.reader.converter.next_uid
        return twin.convert(copy_of(self.raw))

    def assertPart(self, tree, made):
        self.assertEqual(tree, self.from_scratch())
        self.assertEqual((self.reader.cost.get('made'), self.reader.cost.get('whole')), (made, None))

    def assertWhole(self, tree, why):
        self.assertEqual(tree, self.from_scratch())
        self.assertEqual(self.reader.cost.get('whole'), why)

    def node(self, tree, element): return next(n for n in tree['nodes'] if n.get('backendId') == element.backend)

    def test_one_node_changed_and_no_other_is_converted_again(self):
        self.button.name = 'Close'
        with mock.patch.object(axtree.Converter, 'node', autospec=True, side_effect=axtree.Converter.node) as converts: tree = self.read()
        self.assertEqual(converts.call_count, 1)
        self.assertPart(tree, 1)
        self.assertEqual(self.node(tree, self.button)['name'], 'Close')

    def test_nothing_changed_converts_nothing(self):
        with mock.patch.object(axtree.Converter, 'node', autospec=True, side_effect=axtree.Converter.node) as converts: tree = self.read()
        self.assertEqual(converts.call_count, 0)
        self.assertPart(tree, 0)

    def test_a_box_that_moved_is_written_without_converting_its_node(self):
        self.button.box = [300, 60, 80, 20]
        tree = self.read()
        self.assertPart(tree, 0)
        self.assertEqual(self.node(tree, self.button)['location']['left'], 300)

    def test_a_scrolled_page_says_off_screen_again(self):
        self.assertTrue(self.node(self.first, self.link)['state']['offscreen'])
        self.made.scroll = 700
        tree = self.read()
        self.assertPart(tree, 0)
        self.assertNotIn('offscreen', self.node(tree, self.link)['state'])

    def test_a_box_moved_inside_a_scroller_is_clipped_again(self):
        self.inside.box = [0, 500, 80, 20]
        tree = self.read()
        self.assertPart(tree, 0)
        self.assertEqual(self.node(tree, self.inside)['clippedBy'], self.drawer.backend)
        self.inside.box = [0, 120, 80, 20]
        tree = self.read()
        self.assertPart(tree, 0)
        self.assertNotIn('clippedBy', self.node(tree, self.inside))

    def test_a_colour_and_a_class_changed_convert_their_node(self):
        self.button.style['color'] = 'rgb(255, 0, 0)'; self.heading.attrs['class'] = 'big'
        self.assertPart(self.read(), 2)

    def test_the_focus_that_moved_converts_the_nodes_it_is_on(self):
        self.button.properties['focused'] = True
        self.assertPart(self.read(), 1)
        del self.button.properties['focused']; self.inside.properties['focused'] = True
        tree = self.read()
        self.assertPart(tree, 2)
        self.assertEqual(tree['focusIx'], self.node(tree, self.inside)['ix'])
        self.made.root.properties['focused'] = True      # the document says it is focused while a field in it is
        self.assertEqual(self.read()['focusIx'], self.node(tree, self.inside)['ix']); self.assertEqual(self.read(), self.from_scratch())
        del self.inside.properties['focused']
        tree = self.read()
        self.assertEqual((tree, tree['focusIx']), (self.from_scratch(), 0))

    def test_what_can_change_other_nodes_than_its_own_is_converted_whole(self):
        def added(): self.made.body.add(Element('button', 'button', 'More'))
        def removed(): self.made.body.children.pop()
        def state(): self.button.properties['expanded'] = True
        def display(): self.button.style['display'] = 'inline'
        def visibility(): self.button.style['visibility'] = 'hidden'
        def aria_hidden(): self.drawer.attrs['aria-hidden'] = 'true'
        def attribute_gone(): del self.drawer.attrs['aria-hidden']
        def box_gone(): self.button.box = None
        def box_back(): self.button.box = [0, 60, 80, 20]
        def image(): self.picture.box = [0, 220, 100, 100]
        def turned(): self.drawer.style['transform'] = 'matrix(1, 0, 0, 1, 5, 0)'
        def text(): run = self.status.children[0]; run.text = run.name = 'Saved'
        def formula(): run = self.formula.children[0].children[0]; run.text = run.name = 'y'
        def in_table(): self.cell.attrs['colspan'] = '2'
        def live(): self.status.properties['live'] = 'assertive'
        def title(): self.made.title = 'Made again'
        for change, why in ((added, 'the shape of the tree changed'), (removed, 'the shape of the tree changed'), (state, 'the state of a node changed'), (display, 'the display of an element changed'),
                            (visibility, 'the visibility of an element changed'), (aria_hidden, 'an attribute of an element changed'), (attribute_gone, 'an attribute of an element changed'),
                            (box_gone, 'a box came or went'), (box_back, 'a box came or went'), (image, 'an image became, or is no longer, large enough to be described'), (turned, 'the transform of an element changed'), (text, 'the text of a node changed'), (formula, 'a formula changed'),
                            (in_table, 'an attribute of an element changed'), (live, 'liveStatus of a node changed'), (title, 'the address, title, language or load state of the page changed')):
            with self.subTest(change.__name__):
                change()
                self.assertWhole(self.read(), why)

    def test_a_transform_that_only_moved_and_an_image_that_stayed_large_or_small_are_taken_in_part(self):
        self.drawer.style['transform'] = 'matrix(1, 0, 0, 1, 5, 0)'; self.picture.box = [0, 220, 12, 12]; self.read()
        self.drawer.style['transform'] = 'matrix(0, 0, 0, 0, 9, 0)'; self.picture.box = [0, 220, 15, 15]
        tree = self.read()
        self.assertPart(tree, 1)      # the drawer's own node, whose element differs

    def test_the_read_after_one_converted_whole_is_converted_in_part_again(self):
        self.button.style['display'] = 'inline'; self.read()
        self.assertPart(self.read(), 0)

    def test_a_page_refused_half_way_leaves_what_is_held_as_it_was(self):
        context = self.reader.converter.context
        self.button.name = 'Close'; self.heading.properties['level'] = 2
        self.assertWhole(self.read(), 'hierarchicalLevel of a node changed')
        self.assertEqual(context.nodes, self.first['nodes'])

    def test_the_read_after_an_incremental_read_patched_the_list_is_converted_whole(self):
        converter, held = self.reader.converter, self.reader.page
        converter.patch(held.ax, set(), set(), held.dom, self.raw['page'], self.raw['viewport'])
        self.assertWhole(self.read(), 'an incremental read had patched the list')
        self.assertPart(self.read(), 0)

    def test_an_image_that_got_or_lost_its_address_is_converted_whole(self):
        picture = Element('img', 'image', box=(0, 220, 100, 100))      # no `src`: the address is the browser's alone to say (`srcset`)
        self.made = Made(picture); self.reader = incremental.Reader(); self.read()
        picture.properties['url'] = 'https://made.example/cat.png'
        self.assertWhole(self.read(), 'an image got or lost its address')
        del picture.properties['url']
        self.assertWhole(self.read(), 'an image got or lost its address')

    def test_a_node_whose_chromium_role_alone_changed_is_converted_whole(self):
        answered = self.made.raw()
        next(n for n in answered['ax'] if n.get('backendDOMNodeId') == self.button.backend)['chromeRole'] = {'value': CHROME_ROLES['popUpButton']}
        self.made.raw = lambda: answered
        self.assertWhole(self.read(), 'the shape of the tree changed')

    def changed_answer(self, change):
        """A read whose answer is what the made page holds, with `change` done to it: what a made page cannot say."""
        made, answered = self.made, self.made.raw()
        change(answered); made.raw = lambda: answered
        try: return self.read()
        finally: del made.raw

    def test_a_remade_pseudo_element_image_and_a_refused_frame_are_converted_whole(self):
        refused = {'nodeId': '1', 'ignored': False, **role('rootWebArea'), 'childIds': [], 'properties': [{'name': 'url', 'value': {'value': 'chrome-error://chromewebdata/'}}]}
        self.reader.converter.remade = {self.button.backend}      # as a read after the image was made anew leaves it
        self.assertWhole(self.read(), 'the image of a pseudo-element was made anew')
        self.assertWhole(self.changed_answer(lambda raw: raw.update(frames={'f': [refused]})), 'a frame was refused')

    def test_a_relation_that_changed_is_converted_whole(self):
        def labelled(raw): next(n for n in raw['ax'] if n.get('backendDOMNodeId') == self.button.backend)['properties'].append({'name': 'labelledby', 'value': {'relatedNodes': [{'backendDOMNodeId': self.heading.backend}]}})
        self.assertWhole(self.changed_answer(labelled), 'what names or details a node changed')

    def test_an_element_the_tree_does_not_hold_that_came_is_converted_whole(self):
        self.made.body.add(Element('script', box=None))
        self.assertWhole(self.read(), 'the elements of the page are not the ones it had')

    def test_a_frame_that_holds_another_document_is_refused(self):
        held, now = (SimpleNamespace(by_backend={}, frame_of_owner={7: frame}) for frame in ('first', 'second'))
        with self.assertRaisesRegex(axtree.Unpatchable, 'the elements of the page are not the ones it had'): converted_again.changed_elements(held, now)

    def test_white_space_with_no_box_that_became_a_word_is_converted_whole(self):
        blank = words('\n ', box=None); self.made.body.add(blank); self.read()
        blank.text = blank.name = 'Now'
        self.assertWhole(self.read(), 'white space with no box came or went')

    def test_a_stop_whose_holder_alone_moved_is_clipped_again(self):
        self.drawer.box = [0, 100, 200, 10]
        tree = self.read()
        self.assertPart(tree, 0)
        self.assertEqual(self.node(tree, self.inside)['clippedBy'], self.drawer.backend)

    def test_a_link_to_the_top_beside_the_tree_is_made_again(self):
        top = Element('a', attrs={'href': '#top', 'aria-label': 'Top'}, box=(0, 2000, 40, 40)).add(Element('svg', box=(0, 2000, 40, 40)))
        self.made.body.add(top); self.read()
        top.box = [300, 2000, 40, 40]
        tree = self.read()
        self.assertPart(tree, 0)
        self.assertEqual(tree['topLinks'][0]['nodes'][0]['location']['left'], 300)

    def test_a_name_beside_an_image_the_browser_names_is_converted_whole(self):
        picture = Element('img', 'image', attrs={'src': 'p.png'}, box=(0, 220, 100, 100))
        link = Element('a', 'link', attrs={'href': '/gallery'}, box=(0, 220, 100, 100)).add(picture)
        for name, changed, why in (('the link that took the image\'s name', link, 'a pass over the tree wrote over what changed'), ('another node', self.button, 'a name changed where other names are made of names')):
            with self.subTest(name):
                link.name, self.button.name = '', 'Open'
                self.made = Made(self.button, link); self.reader = incremental.Reader(); self.read()
                changed.name = 'Gallery'
                self.assertWhole(self.read(), why)

    def test_after_a_read_converted_whole_the_answer_compared_with_is_that_reads(self):
        self.read()
        self.button.name = 'Close'; self.button.style['display'] = 'inline'; self.read()
        self.button.name = 'Open'
        self.assertPart(self.read(), 1)

    def test_the_check_names_the_port_of_the_page(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'AE_CHECK_CONVERSION': os.path.join(folder, 'check.jsonl')}):
            self.made.url = 'http://127.0.0.1:18001/words'; self.reader = incremental.Reader(); self.read()
            with open(os.path.join(folder, 'check.jsonl'), encoding='utf-8') as f: line = json.loads(f.read())
        self.assertEqual(line['port'], 18001); self.assertNotIn('words', json.dumps(line))

    def test_with_the_check_on_each_whole_read_is_held_against_a_conversion_from_scratch(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {'AE_CHECK_CONVERSION': os.path.join(folder, 'check.jsonl')}):
            self.reader = incremental.Reader(); self.read()
            self.button.name = 'Close'; self.read()
            with mock.patch.object(axtree.Converter, 'scroll'): self.made.scroll = 700; self.read()      # a rule left out, which the check has to say
            with open(os.path.join(folder, 'check.jsonl'), encoding='utf-8') as f: lines = [json.loads(line) for line in f]
        self.assertEqual([(line['read'], line.get('made'), line['differ']) for line in lines], [(1, None, []), (2, 1, []), (3, 0, ['state'])])
        self.assertNotIn('Close', json.dumps(lines))
        self.assertEqual({line['port'] for line in lines}, {None})      # the made page's address names none


class AfterAFailedRead(unittest.TestCase):
    def test_an_incremental_read_that_failed_in_any_other_way_leaves_nothing_to_bring_up_to_date(self):
        browser = Browser(load()); reader = incremental.Reader()
        reader.read(browser.call_many, browser.context_of); reader.read(browser.call_many, browser.context_of)
        browser.type_into(275, 'Adam')
        with mock.patch.object(incremental.Reader, 'convert_again', side_effect=ValueError('half way')), self.assertRaises(ValueError): reader.read(browser.call_many, browser.context_of)
        self.assertIsNone(reader.converter.context)

    def test_the_read_after_an_incremental_read_that_failed_half_way_is_converted_whole(self):
        browser = Browser(load()); reader = incremental.Reader()
        reader.read(browser.call_many, browser.context_of); reader.read(browser.call_many, browser.context_of)
        browser.type_into(275, 'Adam')
        with mock.patch.object(incremental.Reader, 'convert_again', side_effect=incremental.Stale('half way')): tree = reader.read(browser.call_many, browser.context_of)
        self.assertEqual((reader.cost['how'], reader.cost.get('made'), reader.cost['whole']), ('full', None, 'there is no conversion to bring up to date'))
        twin = axtree.Converter(); twin.uids = dict(reader.converter.uids); twin.next_uid = reader.converter.next_uid
        self.assertEqual({k: v for k, v in tree.items() if k != 'doc'}, twin.convert(copy_of(dict(browser.raw, ax=list(browser.ax.values())))))


# ---- recorded pages changed at random

def change_at_random(chance, raw):
    """One small change, of the kinds a page makes between two reads, to a recorded read."""
    document = chance.choice(raw['dom']['documents']); layout, strings, nodes = document['layout'], raw['dom']['strings'], document['nodes']
    def s(value): strings.append(value); return len(strings) - 1
    row = chance.randrange(len(layout['bounds']))
    named = chance.choice([n for n in raw['ax'] if isinstance(n.get('name'), dict)])
    def move(): x, y, w, h = layout['bounds'][row]; layout['bounds'][row] = [x + chance.choice((-900, -5, 7)), y + chance.choice((-400, 3, 900)), w, h]
    def resize(): x, y, w, h = layout['bounds'][row]; layout['bounds'][row] = [x, y, chance.choice((0, 1, w + 9)), chance.choice((0, h, h + 9))]
    def scroll(): raw['viewport'] = dict(raw['viewport'], pageY=chance.choice((0, 300, 2000)))
    def colour():
        if layout['styles'][row]: layout['styles'][row] = [*layout['styles'][row][:1], s('rgb(1, 2, 3)'), *layout['styles'][row][2:]]
    def classed(): nodes['attributes'][chance.randrange(len(nodes['attributes']))] += [s('data-mark'), s('1')]
    def name(): named['name'] = dict(named['name'], value=f'{named["name"].get("value", "")} more')
    def focus():
        for n in raw['ax']: n['properties'] = [p for p in n.get('properties', []) if p['name'] != 'focused']
        for n in chance.sample(raw['ax'], 2): n['properties'] = [*n.get('properties', []), {'name': 'focused', 'value': {'value': True}}]
    chance.choice((move, move, resize, scroll, scroll, colour, classed, name, focus))()


class AtRandom(unittest.TestCase):
    def test_hundreds_of_small_changes_to_recorded_pages_give_the_tree_a_conversion_from_scratch_gives(self):
        in_part = 0
        for name in ('lists', 'tables', 'table-pages', 'clickable'):
            for seed in range(40):
                chance = random.Random(f'{name} {seed}'); raw = load(name); raw.setdefault('listeners', [])
                reader = incremental.Reader(); reader.full(Browser(raw).call_many, 'first')
                for step in range(3):
                    change_at_random(chance, raw)
                    twin = axtree.Converter(); twin.uids = dict(reader.converter.uids); twin.next_uid = reader.converter.next_uid
                    tree = reader.full(Browser(raw).call_many, 'a change')
                    fresh = twin.convert(copy_of(raw))
                    self.assertEqual(incremental.differing_fields(tree, fresh), [], (name, seed, step, reader.cost))
                    in_part += 'made' in reader.cost
        self.assertGreater(in_part, 200)


if __name__ == '__main__': unittest.main()
