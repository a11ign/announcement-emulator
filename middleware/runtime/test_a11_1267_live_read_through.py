"""A11-1267: the read-through of a live walk (`readListsAsNvda`, rules.md `sweep-scroll`) goes on over the page as its own scrolls left it.

Each caret move of NVDA's ends in `obj.scrollIntoView()` (browseMode.py `_set_selection`, `:1973`) and the next line is read from the buffer as that scroll left it, so what a scroll draws is read, scrolled to in turn,
and draws what it draws. The generated pages (sample-suite/pages/a11-1267) are read with real NVDA through the package's own `readListsAsNvda`; the expected lists are written from that order, not from a run.
Those tests skip as test_a11_1127_lists_as_scrolled.py does."""
import json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from predictor.asked import Asked, AskedLists, box_age_passed
from test_a11_1110_typed import driven
from test_a11_1127_lists_as_scrolled import DRIVE, HAVE, NODE, PYTHON
from test_a11_1155_held_reads import a_cdp, reads, said
from test_replay import DOWNLOADS

# a walk over made trees, whose page answers each scroll from `script`: the words of the read-through, and what was asked
WALK = r"""
import json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
from predictor import nvda
modules = nvda.boot_nvda()
from lists_as_scrolled import walk_as_scrolled

def tree(*paragraphs):
    nodes = [{'ix': 0, 'depth': 0, 'uid': 'root', 'role': 'rootWebArea', 'name': 'Made', 'state': {}, 'childrenIx': list(range(1, len(paragraphs) + 1))}]
    for place, words in enumerate(paragraphs, 1):
        nodes.append({'ix': place, 'depth': 1, 'uid': words, 'role': 'button', 'name': words, 'state': {}, 'childrenIx': []})
    return {'nodes': nodes, 'focusIx': 0, 'sel': None, 'url': 'https://made.test/', 't': 1}

def walked(script, snap):
    asked = []
    def ask(question):
        asked.append(question['uids'][0])
        return script(question, len(asked))
    found = walk_as_scrolled(snap, modules, ask)
    return {'asked': asked, 'found': found}

def planned(ages):
    plans = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
    json.dump({'https://made.test/': {'caps': {}, 'reads': ages}}, plans); plans.close()
    os.environ['AE_SWEEP_PLANS'] = plans.name
    waited = []
    def ask(question):
        waited.append([question['ask'], question.get('kind'), question.get('atAge')])
        return {'tree': None}
    walk_as_scrolled(tree('Alpha button', 'Beta button'), modules, ask)
    os.environ.pop('AE_SWEEP_PLANS'); os.unlink(plans.name)
    return waited

def grown(question, number):
    from lists_as_scrolled import changes
    if number != 1: return {'tree': None}
    return {'tree': changes(tree('Alpha button'), tree('Alpha button', 'Drawn button'))}

got = {'grown': walked(grown, tree('Alpha button')), 'stopped': walked(lambda question, number: {'stop': 'the page navigated'} if number == 2 else {'tree': None}, tree('Alpha button', 'Beta button'))}
got['paced'] = planned([100, 200])
print(json.dumps(got))
"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheReadThroughOfALiveWalk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        done = subprocess.run([str(PYTHON), '-c', WALK], cwd=RUNTIME, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert done.returncode == 0, done.stderr[-3000:]
        cls.got = json.loads(done.stdout.splitlines()[-1])

    def test_a_line_the_first_scroll_drew_is_read_and_scrolled_to_next(self):
        self.assertIn('Drawn button', self.got['grown']['asked'])

    def test_under_a_plan_with_reads_each_line_waits_for_its_age_while_there_is_one(self):
        paced = self.got['paced']
        waits = [step for step in paced if step[0] == 'wait']
        self.assertEqual(waits, [['wait', 'line', 100], ['wait', 'line', 200]])
        first_two = [step[0] for step in paced[:4]]
        self.assertEqual(first_two, ['scroll', 'wait', 'scroll', 'wait'])      # control+home's scroll, then each line's wait ahead of its key

    def test_a_walk_stopped_in_the_read_through_asks_nothing_more_and_gives_no_lists(self):
        self.assertEqual(self.got['stopped']['found'], {'stopped': 'the page navigated'})
        self.assertEqual(len(self.got['stopped']['asked']), 2)


class AWaitingWalk(AskedLists):
    """A call of a page loaded at 0 that has begun its walk, whose clock is `self.now` in seconds."""
    def __init__(self, age=0):
        self.answers, self.asked = [], []
        self.sweeper = mock.Mock(answer=lambda number, reply: self.answers.append(reply))
        self.ask_page = self.page_asked; self.has_changed = False      # whether the page says it has changed since its last read
        self.page = mock.Mock(uid=1, url='https://made.test/', root_uid='a')
        self.page.asked = self.walk = Asked(self.page, 'call', 0, 0, age)
        self.walk.start = self.walk.tree = self.walk.held = self.tree(1, 'Alpha')
        self.walk.url = self.page.url; self.walk.requests = [mock.Mock()]; self.walk.began = 0

    def page_asked(self, number, message, node=None):
        if message.get('readChanges'): return self.has_changed
        self.asked.append(message)

    def tree(self, t, *names):
        nodes = [{'ix': 0, 'uid': 'a', 'role': 'rootWebArea', 'name': 'Made', 'state': {}, 'childrenIx': list(range(1, len(names) + 1))}]
        nodes += [{'ix': place, 'uid': name, 'role': 'button', 'name': name, 'state': {}, 'childrenIx': []} for place, name in enumerate(names, 1)]
        return {'nodes': nodes, 'focusIx': 0, 'sel': None, 'url': 'https://made.test/', 't': t}

    def read(self, tree):
        with mock.patch.object(self, 'say_at_work', create=True), mock.patch.object(self, 'seen_now', create=True, return_value=0):
            return self.take_walk_tree(self.page, tree)

    def waits(self, at, kind='line', now=0):
        with mock.patch('predictor.asked.clock.time.time', return_value=now):
            self.walk_asks(self.walk, {'ask': 'wait', 'kind': kind, 'atAge': at, 'uid': 'Alpha'})


def answered(reply): return reply['tree'] and [node['name'] for _, node in reply['tree']['nodes']]


class TheWaitAheadOfALine(unittest.TestCase):
    def test_a_line_waits_for_its_age_and_then_asks_the_page_nothing(self):
        walk = AWaitingWalk()
        walk.waits(5_000)
        self.assertEqual((walk.walk.due, walk.answers), (5.0, []))
        walk.end_wait(walk.walk)
        self.assertEqual((walk.answers, walk.asked, walk.walk.due, walk.walk.kind_ages), ([{'tree': None}], [], None, {}))

    def test_what_the_page_changed_by_itself_meanwhile_is_taken_up_once(self):
        walk = AWaitingWalk()
        walk.waits(5_000)
        self.assertTrue(walk.read(walk.tree(2, 'Alpha', 'Bravo')))
        walk.end_wait(walk.walk); walk.waits(0)
        self.assertEqual([answered(reply) for reply in walk.answers], [['Made', 'Bravo'], None])

    def test_a_change_the_hold_kept_back_is_read_for_the_line(self):
        walk = AWaitingWalk()
        walk.has_changed = True; walk.pages = {1: walk.page}
        walk.waits(0, now=6)
        self.assertEqual((walk.answers, walk.walk.after), ([], 6000))
        self.assertFalse(walk.walk_is_at_work(), "the wait is for the browser: the held clock goes on where it is not busy")
        self.assertTrue(walk.read(walk.tree(6000, 'Alpha', 'Bravo')))
        self.assertEqual([answered(reply) for reply in walk.answers], [['Made', 'Bravo']])

    def test_a_walk_stopped_while_it_waits_for_that_tree_tells_the_sweeper(self):
        walk = AWaitingWalk()
        walk.has_changed = True
        walk.waits(0)
        walk.record_not_made = mock.Mock(); walk.pending_sweeps = []
        walk.stop_walk(walk.walk, 'the page navigated')
        self.assertEqual(walk.answers, [{'stop': 'the page navigated'}])

    def test_a_held_page_is_read_for_a_line_only_where_it_told_of_a_change(self):
        cdp = a_cdp()
        said(cdp, e='asked-lists', id='call'); cdp.wanted.clear()
        cdp.ask_page(0, {'id': 'call', 'n': 1})
        walk = AWaitingWalk()
        walk.walk.ident, walk.walk.page_uid, walk.ask_page = 'call', 0, cdp.ask_page
        walk.waits(0)
        self.assertEqual((reads(cdp), walk.answers), ([], [{'tree': None}]))
        said(cdp, e='tick', why='mutation')
        walk.waits(0)
        self.assertEqual((reads(cdp), len(walk.answers)), ([['asked-scrolled', 'mutation']], 1))

    def test_a_line_whose_age_has_passed_is_read_at_once(self):
        walk = AWaitingWalk()
        walk.read(walk.tree(2, 'Alpha', 'Bravo'))
        walk.waits(5_000, now=6)
        self.assertEqual(([answered(reply) for reply in walk.answers], walk.walk.due), ([['Made', 'Bravo']], None))

    def test_a_call_that_told_no_age_waits_for_none(self):
        walk = AWaitingWalk(age=None)
        walk.waits(5_000)
        self.assertEqual((walk.answers, walk.walk.due), ([{'tree': None}], None))

    def test_the_second_walk_starts_from_the_first_tree_and_takes_up_nothing_the_first_was_not_asked_for(self):
        walk = AWaitingWalk()
        walk.read(walk.tree(2, 'Alpha', 'Bravo'))
        with mock.patch('predictor.asked.dom_node_of', return_value=1): walk.walk_asks(walk.walk, {'ask': 'scroll', 'uids': ['Alpha'], 'fresh': True})
        self.assertIsNone(walk.walk.unasked)

    def test_a_page_that_never_rests_is_waited_for_no_longer_than_the_first_line(self):
        walk = AWaitingWalk()
        with mock.patch('predictor.asked.plan_of', return_value={'starts': {'heading': 9_000}, 'reads': [4_000, 4_100]}):
            self.assertEqual([box_age_passed(walk.walk, now) for now in (3.9, 4.0)], [False, True])


PAGES = ('carousel', 'drawn')


@unittest.skipUnless(NODE and HAVE, "needs node and the emulator's virtualenv and NVDA's source (setup.sh)")
class PagesThatDrawAsTheyAreRead(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = [{'name': name, 'page': f'../a11-1267/{name}', 'on': True} for name in PAGES]
        cls.got = driven(DRIVE, str(PYTHON), str(RUNTIME / 'main.py'), str(RUNTIME.parent), json.dumps(cases), '')
        print(json.dumps(cls.got, indent=1), file=sys.stderr)      # the words, for the pull request

    def lists(self, name, which='asked'):
        got = self.got[name]
        self.assertEqual(got['errors'], [], name)
        self.assertIsNotNone(got[which], f'{name}: {got["skipped"]}')
        return got[which]['lists']

    def test_the_carousel_ends_on_the_cards_the_read_through_brought_it_to(self):
        links = ' | '.join(self.lists('carousel')['links'])
        for card in ('fourth', 'fifth', 'sixth', 'seventh'): self.assertIn(f'the {card} offer', links)
        for card in ('first', 'second', 'third'): self.assertNotIn(f'the {card} offer', links)

    def test_the_carousel_has_stopped_turning(self):
        self.assertIn('Pause carousel, button', self.lists('carousel', 'load')['formFields'])
        self.assertIn('Play carousel, button', self.lists('carousel')['formFields'])

    def test_a_line_drawn_on_a_scroll_to_a_drawn_line_is_there(self):
        self.assertNotIn('Accept terms, button', self.lists('drawn', 'load')['formFields'])
        self.assertIn('Accept terms, button', self.lists('drawn')['formFields'])


if __name__ == '__main__': unittest.main()
