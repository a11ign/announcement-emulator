"""A11-1043: a header that only loses elements to a scroll is met as the scroll left it by the form field and list walks: NVDA counts a list's items among those its buffer holds at that moment (`childControlCount`,
storage.cpp; `getControlFieldSpeech`, speech.py). The headings, links and graphics walks are left to `unmet_walking_up`. The trees are the tests' own."""
import types, unittest
from unittest import mock

from test_a11_1010_redrawn_gone_and_blank import BODY, DEPTH, ENGLISH, LOGO, MORE, el, page, redrawn
import sweeper
from predictor.scrolling import redrawn_banner

APPLY = el(4, 'link', 40, window=True, name='Apply')
ITEMS = el(5, 'list', 40, el(6, 'listItem', 40, APPLY, window=True), el(7, 'listItem', 40, ENGLISH, window=True), window=True)
SHRUNK = el(5, 'list', 40, el(7, 'listItem', 40, ENGLISH, window=True), window=True)
BELOW = el(26, 'list', 900, name='Stories')
HEADER, SMALL = el(10, 'banner', 0, LOGO, ITEMS), el(10, 'banner', 0, SHRUNK)
PAGE = (*BODY, BELOW)


class TheShrunkBanner(unittest.TestCase):
    def test_the_form_field_and_list_walks_meet_it_and_no_other(self):
        found = redrawn((HEADER, *PAGE), (SMALL, *PAGE))
        self.assertEqual((found['uid'], found['kinds']), (10, ['formField', 'list']))
        self.assertNotIn('Apply', [n['name'] for n in found['nodes']])

    def test_no_list_walk_where_no_list_below_needs_a_scroll(self):
        self.assertEqual(redrawn((HEADER, *BODY), (SMALL, *BODY))['kinds'], ['formField'])

    def test_a_banner_that_is_left_empty_is_put_away_and_not_redrawn(self):
        self.assertIsNone(redrawn((HEADER, *PAGE), (el(10, 'banner', 0), *PAGE)))

    def test_a_banner_that_only_gains_elements_is_not_swapped(self):
        self.assertIsNone(redrawn((SMALL, *PAGE), (HEADER, *PAGE)))

    def test_a_button_the_page_added_after_the_scrolled_read_is_not_taken_by_the_scroll(self):
        at_top, low = page(0, SMALL, *PAGE, t=100), page(DEPTH, SMALL, *PAGE, t=500)
        self.assertIsNone(redrawn_banner(page(0, HEADER, *PAGE, t=900), low, at_top))

    def test_what_the_page_had_at_its_top_is_taken_by_the_scroll_however_late_it_is_read_again(self):
        at_top, low = page(0, HEADER, *PAGE, t=100), page(DEPTH, SMALL, *PAGE, t=500)
        self.assertEqual(redrawn_banner(page(0, HEADER, *PAGE, t=900), low, at_top)['kinds'], ['formField', 'list'])

    def test_a_banner_that_is_redrawn_is_taken_before_an_earlier_one_that_only_shrinks(self):
        first = el(8, 'banner', 0, el(40, 'button', 10, window=True), el(41, 'button', 10, window=True))
        less = el(8, 'banner', 0, el(40, 'button', 10, window=True))
        found = redrawn((first, el(10, 'banner', 0, LOGO, ENGLISH), *PAGE), (less, el(10, 'banner', 0, LOGO, MORE), *PAGE))
        self.assertEqual(found['uid'], 10)

    def test_a_banner_that_is_redrawn_is_not_met_by_the_list_walk(self):
        self.assertEqual(sorted(redrawn((el(10, 'banner', 0, LOGO, ENGLISH), *PAGE), (el(10, 'banner', 0, LOGO, MORE), *PAGE))['kinds']), ['formField', 'graphic'])


class TheWalks(unittest.TestCase):
    """A list walk that says of each list the number of its items."""
    def lists(self, forward):
        def walked(walker):
            nodes = walker.snap['nodes']
            return [len(n.get('childrenIx', [])) for n in nodes if n['role'] == 'list']
        top = page(0, HEADER, *PAGE)
        return swept_lists(dict(top, redrawnBanner=redrawn_banner(top, page(DEPTH, SMALL, *PAGE))), forward, walked)

    def test_a_list_walk_from_here_meets_the_header_with_one_item(self):
        self.assertEqual(self.lists('fromHere'), [1, 0])

    def test_a_list_walk_from_the_top_does_not(self):
        self.assertEqual(self.lists('fromTop'), [2, 0])


def swept_lists(snap, forward, walked):
    """The `lists` of `sweep_snapshot` with NVDA's side stood in for, its list walk marked `forward`."""
    def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
        return {'lists': walked(walker)}, [{'type': 'list', 'forward': forward, 'prevStop': 'budget', 'nextStop': 'budget'}]
    walker = lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[])
    modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                                    sweep=types.SimpleNamespace(Walker=walker, structure_sweep=structure_sweep, anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'end')))
    with mock.patch.object(sweeper, 'SweepSession', lambda tree: types.SimpleNamespace(snap=tree, refused=[])):
        return sweeper.sweep_snapshot(snap, modules)['lists']['lists']


if __name__ == '__main__': unittest.main()
