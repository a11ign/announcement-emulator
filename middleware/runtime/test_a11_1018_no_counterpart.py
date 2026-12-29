"""A11-1018: a link to the top that the page does not draw at all (noaa.gov) is not in the page the walk back from the end reads. The fleet's links' walk that goes on from the top never hears it, and its graphics'
walk hears it in the tail, last. Kept in the walk back, it took one of the links' walk's steps, and the link that walk ends on (18157 `links` 50) was listed out of place.

The tree is the made-up page of A11-689 (fixtures/scrolled-top-link), whose link is not drawn in `tree.json.gz` and drawn and clear in `tree-clear.json.gz`."""
import json, os, subprocess, types, unittest

import sweeper
from predictor.trees import with_parts
from test_replay import DOWNLOADS, HAVE, PYTHON
from test_scrolled_top_link import FIXTURES, converted

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = 'Back to top'


def shown(name='tree.json.gz'): return sweeper.with_top_links_shown(converted(name))


def walks(tree, marks):
    """What `as_walked` makes of a sweep of `tree` whose walks left `marks` ({kind: forward}), with NVDA's side stood in for: a walk lists the name of every link, or image, of the tree it is given, in the order of the
    document. (the lists, how many trees were walked)"""
    read = []
    def live_page(session):
        read.append(session.dump()[0]); return types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)
    def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
        names = lambda role: [n['name'] for n in read[-1] if n['role'] == role]
        return {'links': names('link'), 'graphics': names('image')}, [{'type': kind, 'forward': forward} for kind, forward in marks.items()]
    sweep = types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(perform=lambda key: None, actions=0, errors=[]), anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'repeatBottom'),
                                  structure_sweep=structure_sweep)
    modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=live_page), sweep=sweep)
    whole = {'links': [n['name'] for n in tree['nodes'] if n['role'] == 'link'], 'graphics': [n['name'] for n in tree['nodes'] if n['role'] == 'image']}
    lists, _, _ = sweeper.as_walked(tree, modules, float('inf'), whole, [{'type': kind, 'forward': forward} for kind, forward in marks.items()], [])
    return lists, len(read)


def with_an_image_after_the_link(tree):
    """`tree` with an image at its end, so that the link's graphic is not the last of the graphics."""
    after = dict(tree['nodes'][-1], ix=0, uid=10 ** 6, backendId=10 ** 6, role='image', name='After', childrenIx=[])
    footer = next(n['ix'] for n in tree['nodes'] if n['role'] == 'footer')
    return with_parts(tree, {footer: [(None, {0: after}, 0)]})


class WhichWalksMeetTheLink(unittest.TestCase):
    def test_only_a_link_the_page_does_not_draw_is_marked(self):
        self.assertEqual(shown()['notDrawnTopLinks'], [converted('tree.json.gz')['topLinks'][0]['nodes'][0]['uid']])
        self.assertNotIn('notDrawnTopLinks', shown('tree-clear.json.gz'))

    def test_the_links_walk_that_goes_on_from_the_top_does_not_meet_it(self):
        lists, read = walks(shown(), {'link': 'fromTop'})
        self.assertNotIn(TOP, lists['links'])
        self.assertIn('Accessibility', lists['links'])
        self.assertEqual(read, 1)

    def test_the_links_walk_that_goes_on_from_the_end_or_from_where_it_is_keeps_it(self):
        for forward in ('tail', 'fromHere', None):
            lists, read = walks(shown(), {'link': forward})
            self.assertEqual((lists['links'][-1], read), (TOP, 0), forward)

    def test_the_graphics_walks_tail_hears_it_last(self):
        lists, read = walks(with_an_image_after_the_link(shown()), {'graphic': 'tail'})
        self.assertEqual(lists['graphics'], ['After', TOP])
        self.assertEqual(read, 2)

    def test_a_graphic_said_with_its_containers_words_in_one_walk_only_is_listed_once(self):
        back, found = ['footer, Seal, graphic', 'After, graphic'], ['footer, Back, graphic', 'Seal, graphic', 'After, graphic']
        self.assertEqual(sweeper.without_the_heard(found, back), ['footer, Back, graphic'])
        self.assertEqual(sweeper.without_the_heard(back, found[1:]), [])

    def test_a_phrase_that_is_the_same_word_for_word_is_taken_before_one_that_ends_as_it_does(self):
        self.assertEqual(sweeper.without_the_heard(['footer, Seal, graphic', 'Seal, graphic'], ['Seal, graphic']), ['footer, Seal, graphic'])

    def test_of_two_graphics_that_say_the_same_one_heard_takes_one(self):
        self.assertEqual(sweeper.without_the_heard(['Seal, graphic', 'Seal, graphic'], ['Seal, graphic']), ['Seal, graphic'])

    def test_a_link_with_a_box_on_what_it_holds_is_drawn(self):
        tree = converted('tree.json.gz')
        tree['topLinks'][0]['nodes'][-1]['location'] = {'left': 0, 'top': 0, 'width': 1, 'height': 1}
        self.assertNotIn('notDrawnTopLinks', sweeper.with_top_links_shown(tree))

    def test_the_graphics_walk_that_goes_on_from_the_top_does_not_meet_it(self):
        """The boxes' walk from the top heard no graphic of either such page (A11-1101, job fj-20261229T031216Z-2705d5)."""
        lists, read = walks(with_an_image_after_the_link(shown()), {'graphic': 'fromTop'})
        self.assertEqual((lists['graphics'], read), (['After'], 1))

    def test_the_graphics_walk_of_another_mark_is_left_as_it_was(self):
        for forward in ('fromHere', None):
            self.assertEqual(walks(with_an_image_after_the_link(shown()), {'graphic': forward})[1], 0, forward)

    def test_a_link_that_is_drawn_is_met_by_every_walk(self):
        lists, read = walks(shown('tree-clear.json.gz'), {'link': 'fromTop', 'graphic': 'tail'})
        self.assertEqual((lists['links'][-1], lists['graphics'], read), (TOP, [TOP], 0))


SWEEP = """import gzip, json, sys
sys.path.insert(0, '.')
import axtree, sweeper
from predictor import nvda
modules = nvda.boot_nvda()
tree = sweeper.with_top_links_shown(axtree.Converter().convert(json.load(gzip.open(sys.argv[1], 'rt'))))
plan = {'caps': {'link': 4}, 'forward': {'link': 'fromTop'}, 'meet': {'link': 7}, 'head': {'link': True}}
links = lambda snap: sweeper.planned_sweep(snap, modules, __import__('time').time() + 200, plan)['lists']['links']
print(json.dumps([links(tree), links({k: v for k, v in tree.items() if k != 'notDrawnTopLinks'})]))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    def test_a_walk_of_four_steps_back_reaches_one_link_further_without_the_link_the_page_does_not_draw(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, os.path.join(FIXTURES, 'tree.json.gz')], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        links, kept = json.loads(out.stdout.splitlines()[-1])
        about, charts = 'About the station, link', 'banner landmark, Main, navigation landmark, Charts, link'
        self.assertEqual(links, ['Privacy, link', about, charts, 'Storms, link', 'Main, navigation landmark, Tides, link'])      # four steps back reach `Storms`
        self.assertEqual(kept, ['Accessibility, link', 'Privacy, link', about, charts, 'Main, navigation landmark, Tides, link', 'Storms, link'])      # with the link in the walk back they stop at `Charts`, and `Storms` is listed out of its place


if __name__ == '__main__': unittest.main()
