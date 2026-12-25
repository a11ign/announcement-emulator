"""A11-962: Chromium 160 no longer names a video that cannot be played `Unable to play media.`, and the fleet's browser does (media_notice.py).

fixtures/misses/devtools-failed-media-{159,160}.json.gz are one read each of sample-suite/pages/misses/failed-media.html (`AE_RAW`, the last read of tests/misses/failed-media.spec.ts before its last video fails), in Chromium 159.0.8154.6, which has the notice,
and 160.0.8195.19, which has not."""
import copy, gzip, json, os, re, sys, tarfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import axtree, focus_tree, media_notice

MIDDLEWARE = os.path.dirname(HERE)
NOTICE = 'Unable to play media.'
SAID = ('name', 'description', 'descriptionFrom')


def raw(build):
    with gzip.open(os.path.join(HERE, 'fixtures', 'misses', f'devtools-failed-media-{build}.json.gz'), 'rt') as f: return json.loads(f.readline())


def convert(read, **more): return axtree.Converter().convert(read, **more)['nodes']


def as_the_browser_names_it(read):
    """The conversion with the rule left out."""
    restore, media_notice.restore = media_notice.restore, lambda *_: set()
    try: return convert(read)
    finally: media_notice.restore = restore


def said(nodes):
    """(role, what is said of it) of every node but the lines of text."""
    return [(n['role'], *(n.get(k) for k in SAID)) for n in nodes if n['role'] not in ('staticText', 'inlineTextBox')]


def links(nodes): return [(n.get('name'), n.get('description')) for n in nodes if n['role'] == 'link']


def named(nodes, name): return next(n for n in nodes if n.get('name') == name)


class Chromium160(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.old, cls.new = convert(raw(159)), convert(raw(160))

    def test_every_name_and_description_is_the_one_159_gives(self):
        self.assertEqual(said(self.new), said(self.old))

    def test_the_names_of_the_links_that_hold_a_failed_video(self):
        self.assertEqual(links(self.new)[:14], [
            (f'{NOTICE} Research', None), (f'{NOTICE} Research', None), (f'{NOTICE} Research', None), (f'{NOTICE} No source', None),
            (f'foo {NOTICE} bar', None), (f'Latest News {NOTICE}', None), (f'Research {NOTICE} Research', None), (NOTICE, None), (NOTICE, 'Tip'), ('Watch the talk', None),
            (f'{NOTICE} and {NOTICE}', None), (f'Deep {NOTICE} end', None), (f'Twice spaced {NOTICE}', None), (f'{NOTICE} Listen', None)])

    def test_a_lists_markers_are_no_part_of_the_name(self):
        self.assertIn((f'{NOTICE} two', None), links(self.new))

    def test_a_link_that_has_the_notice_is_not_offered_the_image_prompt(self):
        self.assertIn((NOTICE, None), links(self.new)[14:])
        self.assertFalse([name for name, _ in links(self.new) if 'image descriptions' in (name or '')])

    def test_a_video_and_audio_are_named_by_the_notice_and_described_by_their_title(self):
        media = [(n.get('name'), n.get('description'), n.get('descriptionFrom')) for n in self.new if n.get('htmlTag') in ('video', 'audio') and n.get('restriction') == 'disabled']
        self.assertIn((NOTICE, 'Titled video', 'title'), media)
        self.assertIn((NOTICE, 'About the talk', 'relatedElement'), media)
        self.assertEqual([m for m in media if m[0] != NOTICE], [('Off itself', None, None), ('Controls above', None, None), ('Owned', None, None), ('Hosted', None, None)])

    def test_a_playable_video_under_aria_disabled_keeps_its_name(self):
        for name in ('Off itself', 'Controls above', 'Owned', 'Hosted'):
            node = named(self.new, name)
            self.assertEqual((node['htmlTag'], node['restriction']), ('video', 'disabled'), name)
        self.assertIn(('Off itself Itself', None), links(self.new))

    def test_a_focus_tree_that_does_not_describe_what_disables_it(self):
        """focus_tree.py has the attributes of the menu and what is in it, and of the nodes above it only what the tree says."""
        for build in (159, 160):
            read = raw(build)
            video = next(n for n in read['ax'] if n.get('name', {}).get('value') == 'Controls above')
            element = video['backendDOMNodeId']
            described = {'node': {'backendNodeId': element, 'nodeName': 'VIDEO', 'nodeType': 1, 'attributes': ['controls', '', 'preload', 'none']}}
            captured = focus_tree.capture(element, {'nodes': read['ax']}, {'nodes': [video]}, described)
            self.assertEqual([n.get('name') for n in captured['nodes'] if n.get('htmlTag') == 'video'], ['Controls above'], build)

    def test_without_the_rule_160_has_no_notice(self):
        self.assertNotIn(NOTICE, json.dumps(as_the_browser_names_it(raw(160))))


class Chromium159(unittest.TestCase):
    def test_its_tree_is_converted_as_before(self):
        self.assertEqual(convert(raw(159)), as_the_browser_names_it(raw(159)))


class ANameItsPartsAreNotFoundIn(unittest.TestCase):
    def test_it_is_left_as_it_is(self):
        read = raw(160)
        link = next(n for n in read['ax'] if n.get('name', {}).get('value') == 'foo bar')
        link['name']['value'] = 'something else'
        self.assertEqual(sum(n.get('name') == 'something else' for n in convert(read)), 1)

    def test_a_part_that_is_not_in_the_name(self):
        self.assertIsNone(media_notice.with_notices('foo bar', [('foo', False), ('', True), ('baz', False)]))

    def test_the_parts_are_found_in_order_and_not_replaced_as_text(self):
        self.assertEqual(media_notice.with_notices('Research Research Research', [('Research', False), ('Research', True), ('Research', False)]), f'Research {NOTICE} Research')


class APatchedList(unittest.TestCase):
    def setUp(self):
        self.read = raw(160); self.converter = axtree.Converter()
        self.converter.convert(self.read, retain=True)
        self.kept = self.converter.context
        self.ax = {n['nodeId']: n for n in self.read['ax']}

    def patch(self, *ids):
        return self.converter.patch(self.ax, set(ids), set(), self.kept.dom, self.read['page'], self.read['viewport'])['nodes']

    def node_id(self, name):
        """The AX node id of the node that the conversion named `name`."""
        return self.kept.order[named(self.kept.nodes, name)['ix']][0]['nodeId']

    def test_nothing_changed_leaves_the_notices(self):
        before = copy.deepcopy(self.kept.nodes)
        self.assertEqual(self.patch(self.node_id(f'foo {NOTICE} bar'), self.node_id(NOTICE)), before)

    def test_another_name_of_a_node_with_the_notice_is_not_patched_in(self):
        node_id = self.node_id(f'foo {NOTICE} bar')
        self.ax[node_id]['name']['value'] = 'foo baz'
        with self.assertRaises(axtree.Unpatchable): self.patch(node_id)

    def test_a_name_the_browser_gives_only_later_to_what_holds_a_failed_video_is_not_patched_in(self):
        """A section is named while it has the focus alone: there was no name then to put the notice in. A table's row stands for it here: it is above a failed video and the rule changed nothing of it."""
        holder = [n for n in self.kept.nodes if n.get('htmlTag') == 'tr'][-1]['ix']
        self.assertNotIn('name', self.kept.nodes[holder])
        ax_node = self.ax[self.kept.order[holder][0]['nodeId']]
        ax_node['name'] = {'type': 'computedString', 'value': 'now named'}
        with self.assertRaises(axtree.Unpatchable): self.patch(ax_node['nodeId'])

    def test_a_video_that_fails_afterwards_has_the_page_converted_whole(self):
        later = next(i for i, n in enumerate(self.kept.nodes) if n.get('htmlId') == 'later')
        ax_node = self.ax[self.kept.order[later][0]['nodeId']]
        self.assertNotIn('restriction', self.kept.nodes[later])
        ax_node['properties'] = [*ax_node.get('properties', []), {'name': 'disabled', 'value': {'type': 'boolean', 'value': True}}]
        with self.assertRaises(axtree.Unpatchable): self.patch(ax_node['nodeId'])


def measured_browsers():
    """The browser versions of the fleet records of the primary rounds (`results/dev-loop/rounds.txt`)."""
    with open(os.path.join(MIDDLEWARE, 'results', 'dev-loop', 'rounds.txt')) as f: lines = [line.split() for line in f if line.strip() and not line.startswith('#')]
    found = set()
    for folder, *rest in lines:
        if 'secondary' in rest: continue
        with tarfile.open(os.path.join(MIDDLEWARE, folder, 'fleet-records.tar.gz')) as archive:
            for member in archive.getmembers():
                if member.isfile(): found.update(re.findall(r'"browserVersion":\s*"([^"]+)"', archive.extractfile(member).read().decode()))
    return found


class TheRuleEndsWithTheFleetsEdge(unittest.TestCase):
    def test_the_fleet_is_measured_on_a_browser_older_than_160(self):
        versions = measured_browsers()
        self.assertTrue(versions)
        self.assertLess(max(int(v.split('.')[0]) for v in versions), 160, 'the fleet records are of Edge 160 or later: check whether NVDA still says `Unable to play media.` of a failed video there, and remove runtime/media_notice.py if not (A11-962)')


if __name__ == '__main__': unittest.main()
