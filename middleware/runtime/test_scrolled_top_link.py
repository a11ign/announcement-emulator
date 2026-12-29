"""A11-689: the link sweep lists a page's footer links in the fleet's order only when the page's "back to top" link is in the tree. The page shows that link once it is scrolled (noaa.gov: not drawn until then; epa.gov: drawn, clear,
`aria-hidden`), NVDA's reading scrolled the page to its end on the fleet, and the link was the last thing the sweeps began from. A passive read scrolls nothing, and the browser's tree has no node for it.

fixtures/scrolled-top-link: a made-up page (no third party's text) whose footer ends with such a link, as noaa.gov's does (`tree.json.gz`, not drawn) and as epa.gov's does (`tree-clear.json.gz`, drawn and clear), and two links to the
top that are not this one: one in a menu the page does not draw, and one with no graphic in it.

The boxes' NVDA 2026.3.2 said of both pages what `WithNvda` asks of the links and graphics (A11-1101, job fj-20261229T031216Z-2705d5, Edge 156.0.4314.42, two boxes, both passes alike)."""
import copy, gzip, json, os, subprocess, types, unittest
from unittest import mock

import axtree, sweeper
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, 'fixtures', 'scrolled-top-link')


def raw(name): return json.load(gzip.open(os.path.join(FIXTURES, name), 'rt'))
def converted(name): return axtree.Converter().convert(raw(name))


class TheLinkTheBrowsersTreeLeavesOut(unittest.TestCase):
    def test_a_link_to_the_top_that_the_page_does_not_draw_is_found_with_its_graphic(self):
        tree = converted('tree.json.gz')
        self.assertEqual(len(tree['topLinks']), 1)      # not the link in the menu the page does not draw, and not the one with no graphic
        found = tree['topLinks'][0]
        link, graphic = found['nodes']
        self.assertEqual((link['role'], link['name'], link['depth'], link['childrenIx'], link['state'], link['defaultActionVerb']), ('link', 'Back to top', 3, [graphic['ix']], {'focusable': True, 'linked': True}, 'jump'))
        self.assertEqual((graphic['role'], graphic['name'], graphic['depth'], graphic['children']), ('image', 'Back to top', 4, []))
        self.assertTrue(link['url'].endswith('/scrolled-top-link.html#top'))
        self.assertEqual((link['ix'], graphic['ix']), (len(tree['nodes']), len(tree['nodes']) + 1))

    def test_it_goes_under_the_footer_after_the_footers_own_links(self):
        tree = converted('tree.json.gz')
        found = tree['topLinks'][0]
        parent = tree['nodes'][found['parentIx']]
        self.assertEqual((parent['role'], found['before']), ('footer', None))
        self.assertEqual([tree['nodes'][k].get('name') for k in parent['childrenIx'] if tree['nodes'][k]['role'] == 'link'], ['About the station', 'Privacy', 'Accessibility'])

    def test_a_link_that_is_drawn_and_clear_and_hidden_from_a_screen_reader_is_found_too(self):
        tree = converted('tree-clear.json.gz')
        self.assertEqual([[n['role'] for n in found['nodes']] for found in tree['topLinks']], [['link', 'image']])

    def test_the_tree_the_browser_gave_is_not_changed_by_it(self):
        for name in ('tree.json.gz', 'tree-clear.json.gz'):
            tree = converted(name)
            self.assertNotIn('Back to top', [n.get('name') for n in tree['nodes']], name)
            self.assertEqual(max(n['ix'] for n in tree['nodes']), len(tree['nodes']) - 1, name)

    def test_a_page_with_no_such_link_has_no_top_links(self):
        self.assertNotIn('topLinks', axtree.Converter().convert(json.load(gzip.open(os.path.join(HERE, 'fixtures', 'sweeps-start-mid-page', 'tree.json.gz'), 'rt'))))

    def test_a_link_to_another_page_or_to_a_place_below_the_top_is_not_one(self):
        for href in ('/other#top', '#contact', 'https://elsewhere.test/#top'):
            page = raw('tree.json.gz')
            page['page']['url'] = 'http://127.0.0.1:1/scrolled-top-link.html'
            tree = axtree.Converter().convert(self.with_address(page, href))
            self.assertNotIn('topLinks', tree, href)

    @staticmethod
    def with_address(page, href):
        """The page with the back-to-top link's address changed: the link is the one `<a>` whose `class` is `back-to-top`."""
        strings = page['dom']['strings']
        for document in page['dom']['documents']:
            nodes = document['nodes']
            for i, attrs in enumerate(nodes['attributes']):
                names = [strings[a] for a in attrs[0::2]]
                if 'class' in names and strings[attrs[2 * names.index('class') + 1]] == 'back-to-top':
                    strings.append(href); attrs[2 * names.index('href') + 1] = len(strings) - 1
        return page

    def test_an_address_that_is_none_does_not_lose_the_tree(self):
        for href in ('http://[bad', '//[x', 'http://[::1/#top'):
            self.assertNotIn('topLinks', axtree.Converter().convert(self.with_address(raw('tree.json.gz'), href)), href)

    def test_a_tree_patched_at_another_address_is_not_patched(self):
        page = raw('tree.json.gz')
        converter = axtree.Converter(); converter.convert(page, retain=True)
        with self.assertRaises(axtree.Unpatchable):
            converter.patch({n['nodeId']: n for n in page['ax']}, set(), set(), converter.context.dom, dict(page['page'], url='http://elsewhere.test/'), page['viewport'])

    def test_a_tree_patched_from_a_few_nodes_has_them_as_a_tree_made_whole_has(self):
        page = raw('tree.json.gz')
        converter = axtree.Converter(); whole = converter.convert(page, retain=True)
        patched = converter.patch({n['nodeId']: n for n in page['ax']}, set(), set(), converter.context.dom, page['page'], page['viewport'])
        self.assertEqual(patched['topLinks'], whole['topLinks'])


class TheLinkShownInTheTree(unittest.TestCase):
    def test_a_graphics_walk_from_the_top_does_not_meet_it_drawn_or_not(self):
        for name in ('tree.json.gz', 'tree-clear.json.gz'):
            tree = dict(converted(name), unmetFromTop={'graphic': ['other'], 'link': ['kept']})
            link = tree['topLinks'][0]['nodes'][0]['uid']
            self.assertEqual(sweeper.with_top_links_shown(tree)['unmetFromTop'], {'graphic': ['other', link], 'link': ['kept']}, name)

    def test_it_is_the_last_of_the_footers_children_and_nothing_else_moves(self):
        tree = converted('tree.json.gz'); before = copy.deepcopy(tree)
        shown = sweeper.with_top_links_shown(tree)
        self.assertEqual(tree, before)      # the tree it was made from is not changed
        self.assertNotIn('topLinks', shown)
        footer = tree['topLinks'][0]['parentIx']
        link = tree['topLinks'][0]['nodes'][0]
        self.assertEqual(shown['nodes'][footer]['childrenIx'], [*tree['nodes'][footer]['childrenIx'], link['ix']])
        self.assertEqual(shown['nodes'][link['ix']]['indexInParent'], len(tree['nodes'][footer]['childrenIx']))
        self.assertEqual([n for n in shown['nodes'][:len(tree['nodes'])] if n['ix'] != footer], [n for n in tree['nodes'] if n['ix'] != footer])
        self.assertEqual([n['ix'] for n in shown['nodes']], list(range(len(shown['nodes']))))

    def test_two_links_under_one_parent_each_know_their_place(self):
        tree = converted('tree.json.gz'); found = tree['topLinks'][0]
        second = copy.deepcopy(found); n = len(tree['nodes']) + 2
        second['nodes'][0].update(ix=n, childrenIx=[n + 1]); second['nodes'][1]['ix'] = n + 1
        second['before'] = found['nodes'][0]['ix']
        tree['topLinks'] = [found, second]
        shown = sweeper.with_top_links_shown(tree)
        kids = shown['nodes'][found['parentIx']]['childrenIx']
        self.assertEqual([shown['nodes'][k]['indexInParent'] for k in kids], list(range(len(kids))))

    def test_it_goes_before_the_sibling_that_is_after_it_in_the_page(self):
        tree = converted('tree.json.gz')
        footer = tree['nodes'][tree['topLinks'][0]['parentIx']]
        tree['topLinks'][0]['before'] = footer['childrenIx'][1]      # as a page that has more after the link would have it
        shown = sweeper.with_top_links_shown(tree)
        link = tree['topLinks'][0]['nodes'][0]['uid']
        kids = shown['nodes'][footer['ix']]['childrenIx']
        siblings = [tree['nodes'][k]['uid'] for k in footer['childrenIx']]
        self.assertEqual([shown['nodes'][k]['uid'] for k in kids], [siblings[0], link, *siblings[1:]])
        self.assertEqual(kids, sorted(kids))      # the buffer is built from the order of the list (emu/standin.py), so the link is there too
        self.assertEqual([shown['nodes'][k]['indexInParent'] for k in kids], list(range(len(kids))))


def stand_in(reasons, reads):
    """NVDA's side of a sweep, with a reading that ends as `reasons` say, one after the other, and a record in `reads` of the nodes each reading was of."""
    def read_through(walker, deadline): return [], reasons[min(len(reads), len(reasons)) - 1]
    def live_page(session): reads.append([n['ix'] for n in session.dump()[0]]); return types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)
    sweep = types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(perform=lambda key: None, actions=0, errors=[]), anchor_to_top=lambda walker: None, read_through=read_through, structure_sweep=lambda walker, deadline, leaf_walks=False: ({}, []))
    return types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=live_page), sweep=sweep)


class WhenTheLinkIsShown(unittest.TestCase):
    def sweep(self, reason, name='tree.json.gz'):
        reads = []
        sweeper.sweep_snapshot(dict(converted(name), sel=None, t=0), stand_in([reason], reads))
        return reads

    def test_a_page_read_to_its_bottom_is_read_again_with_the_link_in_it(self):
        reads = self.sweep('repeatBottom')
        self.assertEqual(len(reads), 2)
        self.assertEqual(reads[1][:len(reads[0])], reads[0])
        self.assertEqual(len(reads[1]), len(reads[0]) + 2)

    def test_a_page_whose_reading_ended_any_other_way_is_swept_as_it_was(self):
        for reason in ('wrap', 'deadline', 'stepError', 'silent', 'maxSteps'): self.assertEqual(len(self.sweep(reason)), 1, reason)

    def test_a_page_with_no_such_link_is_read_once(self):
        reads = []
        sweeper.sweep_snapshot(dict(converted('tree.json.gz'), sel=None, t=0, topLinks=[]), stand_in(['repeatBottom'], reads))
        self.assertEqual(len(reads), 1)


# the fixture's page, read as the runtime reads it and swept with NVDA; and the same tree with the link where a read-through that ends part of the way down (`wrap`) would not have it
SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import axtree, sweeper
from predictor import nvda
modules = nvda.boot_nvda()
tree = axtree.Converter().convert(json.load(gzip.open(sys.argv[1], 'rt')))
without = {k: v for k, v in tree.items() if k != 'topLinks'}
lists = lambda snap: sweeper.sweep_snapshot(dict(snap, sel=None, t=0), modules)['lists']
print(json.dumps({'main': lists(without)['links'], 'shown': lists(tree)}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def sweeps(self, name):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(FIXTURES, name)], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout.splitlines()[-1])

    def test_the_links_begin_with_the_footers_in_reverse_and_back_to_top_is_listed(self):
        for name in ('tree.json.gz', 'tree-clear.json.gz'):
            found = self.sweeps(name)
            self.assertEqual(found['shown']['links'], ['Accessibility, link', 'Privacy, link', 'About the station, link', 'banner landmark, Main, navigation landmark, Charts, link', 'Storms, link', 'Tides, link', 'Back to top, graphic, same page, link'], name)
            self.assertEqual(found['shown']['graphics'], [], name)      # the one graphic is under the caret Control+End leaves, so the walk back records nothing and the walk goes on from the top (A11-819), where the page has hidden the link again; of the links it is the last of several, which the tail step reaches
            self.assertEqual(found['main'], ['Privacy, link', 'About the station, link', 'banner landmark, Main, navigation landmark, Charts, link', 'Storms, link', 'Tides, link', 'Accessibility, link'], name)      # back from the end, the last link (under the caret) last, as the fleet's tail step has it (A11-738)


if __name__ == '__main__': unittest.main()
