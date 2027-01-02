"""python3 -m unittest test_a11_1252_anchor_wait      (from middleware/runtime)

A11-1252: a paced walk of the live page waits for the box's age ahead of the anchor keys of its lists and frames, and gives the list of each kind that the walk under the plan finished.
The order of keys and waits is read off a stand-in for the walker and the runtime's answers; the lists are written from the rule."""
import pathlib, sys, types, unittest
from unittest import mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME)); sys.path.insert(0, str(RUNTIME.parent.parent / 'q3')); sys.path.insert(0, str(RUNTIME.parent / 'agreement'))
import late_kinds, sweep
import lists_as_scrolled
from test_sweep_from_the_end import StandInWalker

KEY_TAKES, LEAVES_AFTER = 50, 400      # ms of the page's time a key takes, and after which the made page takes its button out once Control+Home has put it at its top


class ThePage(StandInWalker):
    """A walker over a page with a clock: each key takes `KEY_TAKES`, a wait moves the clock to its age, and a button leaves `LEAVES_AFTER` after a Control+Home."""
    def __init__(self):
        super().__init__({}); self.now = 0; self.leaves = None; self.button_at_end = []

    def perform(self, key):
        self.now += KEY_TAKES
        if key == 'control+home': self.leaves = self.now + LEAVES_AFTER
        if key == 'control+end':
            self.button_at_end.append(self.leaves is None or self.now < self.leaves)
            self.pressed.append(f'{key}'); self.log.append(''); return ''
        return super().perform(key)

    def wait(self, question):
        self.pressed.append((question['kind'], question['atAge'])); self.now = max(self.now, question['atAge'])
        return {'tree': None}


def walked(starts, anchors=None):
    """The page after one walk, whose graphics go to the end of the page right after the frames."""
    page = ThePage()
    census = types.SimpleNamespace(census=lambda: {})
    snap = {'nodes': [], 'sel': None}
    modules = types.SimpleNamespace(sweep=sweep)
    page.actions, page.errors = 0, []
    with mock.patch.object(lists_as_scrolled, 'read_through_of', lambda *a, **k: (None, census, page, {})), \
         mock.patch.object(lists_as_scrolled, 'census_of', lambda doc: {}), mock.patch.object(lists_as_scrolled, 'as_walked', lambda snap, modules, deadline, structure, marks, errors, plan: (structure, marks, errors)), \
         mock.patch.object(lists_as_scrolled.LiveSession, 'wait_until', lambda self, kind, age: bool(page.wait({'kind': kind, 'atAge': age}).get('tree'))):
        lists_as_scrolled.one_walk(snap, modules, page.wait, None, False, starts=starts, anchors=anchors)
    return page


def around(page, kind):
    """What was pressed and waited for from the first wait of `kind` to its first quick-navigation key."""
    first = next(i for i, each in enumerate(page.pressed) if isinstance(each, tuple) and each[0] == kind)
    key = {'list': 'shift+l', 'frame': 'shift+m'}[kind]
    return page.pressed[first:page.pressed.index(key, first) + 1]


STARTS = {'list': 3000, 'frame': 5000, 'graphic': 5100}


class TheWaitAheadOfTheAnchorKeys(unittest.TestCase):
    def test_lists_and_frames_wait_ahead_of_escape_and_again_ahead_of_their_first_key(self):
        page = walked(STARTS, {'list': 2000, 'frame': 4000})
        self.assertEqual(around(page, 'list'), [('list', 2000), 'escape', 'control+home', ('list', 3000), 'shift+l'])
        self.assertEqual(around(page, 'frame'), [('frame', 4000), 'escape', 'control+home', ('frame', 5000), 'shift+m'])

    def test_a_record_with_no_key_times_keeps_the_one_wait(self):
        self.assertEqual(around(walked(STARTS), 'frame'), [('frame', 5000), 'escape', 'control+home', 'shift+m'])

    def test_a_walk_with_no_ages_waits_for_nothing(self):
        self.assertEqual([each for each in walked(None).pressed if isinstance(each, tuple)], [])

    def test_a_button_that_leaves_after_a_scroll_to_the_top_is_gone_at_the_control_end_that_follows(self):
        graphics_end = -1      # the graphics are walked last, so theirs is the last Control+End
        self.assertFalse(walked(STARTS, {'frame': 4100}).button_at_end[graphics_end])
        self.assertTrue(walked(STARTS).button_at_end[graphics_end])


def a_walk(stops, lists):
    kinds = {'graphic': 'graphics', 'link': 'links', 'frame': 'frames'}
    return {'lists': {kinds[kind]: lists[kind] for kind in kinds}, 'counts': {kinds[kind]: len(lists[kind]) for kind in kinds}, 'stops': stops,
            'walks': {kind: {'prevStop': stops[kind][0], 'nextStop': stops[kind][1]} for kind in kinds}, 'readThrough': {}, 'errors': []}


DONE = ['exhausted', 'exhausted']


class TheListOfAFinishedKind(unittest.TestCase):
    def listed(self, link_stops, starts={'link': 1}):
        planned = a_walk({'graphic': DONE, 'link': link_stops, 'frame': DONE}, {'graphic': ['At the age', 'Also'], 'link': ['Cut'], 'frame': ['Frame at the age']})
        second = a_walk({'graphic': DONE, 'link': DONE, 'frame': DONE}, {'graphic': ['Later'], 'link': ['Whole', 'Both'], 'frame': ['Frame later']})
        plan = {'caps': {}, 'starts': starts}
        with mock.patch.object(lists_as_scrolled, 'plan_of', lambda url: plan), mock.patch.object(lists_as_scrolled, 'one_walk', lambda snap, modules, ask, held, **kw: planned if held else second):
            return lists_as_scrolled.walk_as_scrolled({}, None, None)

    def test_it_is_the_planned_walks_and_a_cut_kind_is_the_second_walks(self):
        for stop in ('budget', 'cap'):
            found = self.listed([stop, 'exhausted'])
            self.assertEqual(found['lists'], {'graphics': ['At the age', 'Also'], 'links': ['Whole', 'Both'], 'frames': ['Frame at the age']}, stop)

    def test_a_kind_the_clock_ended_is_not_taken_from_the_planned_walk(self):
        planned = a_walk({'graphic': ['deadline', 'exhausted'], 'link': ['budget', 'exhausted'], 'frame': DONE}, {'graphic': ['Half'], 'link': ['Cut'], 'frame': []})
        second = a_walk({'graphic': DONE, 'link': DONE, 'frame': DONE}, {'graphic': ['Whole'], 'link': [], 'frame': []})
        self.assertEqual(lists_as_scrolled.with_finished_kinds(second, planned)['lists']['graphics'], ['Whole'])

    def test_a_kind_a_failure_ended_is_the_second_walks(self):
        second = a_walk({'graphic': DONE, 'link': DONE, 'frame': DONE}, {'graphic': [], 'link': ['Whole', 'Both'], 'frame': []})
        for stop in ('error', 'focusModeStuck', 'channelReset', 'deadline'):
            planned = a_walk({'graphic': ['budget', 'exhausted'], 'link': [stop, 'exhausted'], 'frame': DONE}, {'graphic': [], 'link': ['Cut'], 'frame': []})
            self.assertEqual(lists_as_scrolled.with_finished_kinds(second, planned)['lists']['links'], ['Whole', 'Both'], stop)

    def test_a_walk_with_no_ages_lists_every_kind_from_the_second_walk(self):
        self.assertEqual(self.listed(['budget', 'exhausted'], starts=None)['lists']['graphics'], ['Later'])

    def test_its_count_and_stops_go_with_it(self):
        found = self.listed(['budget', 'exhausted'])
        self.assertEqual((found['counts'], found['stops']), ({'graphics': 2, 'links': 2, 'frames': 1}, {'graphic': DONE, 'link': DONE, 'frame': DONE}))

    def test_a_late_count_names_the_kinds_still_taken_from_the_second_walk(self):
        walks = {'graphic': {'prevStop': 'exhausted', 'nextStop': 'exhausted'}, 'link': {'prevStop': 'budget', 'nextStop': 'exhausted'}}
        self.assertEqual(late_kinds.from_second_walk({'listedAgain': True, 'walks': walks}), ['link'])
        self.assertEqual(late_kinds.UNFINISHED, lists_as_scrolled.UNFINISHED)


if __name__ == '__main__': unittest.main()
