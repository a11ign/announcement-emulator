"""A11-1267: the read-through of a live walk (`readListsAsNvda`, rules.md `sweep-scroll`) goes on over the page as its own scrolls left it.

Each caret move of NVDA's ends in `obj.scrollIntoView()` (browseMode.py `_set_selection`, `:1973`) and the next line is read from the buffer as that scroll left it, so what a scroll draws is read, scrolled to in turn,
and draws what it draws. The generated pages (sample-suite/pages/a11-1267) are read with real NVDA through the package's own `readListsAsNvda`; the expected lists are written from that order, not from a run.
Those tests skip as test_a11_1127_lists_as_scrolled.py does."""
import json, os, pathlib, subprocess, sys, unittest

RUNTIME = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RUNTIME))
from test_a11_1110_typed import driven
from test_a11_1127_lists_as_scrolled import DRIVE, HAVE, NODE, PYTHON
from test_replay import DOWNLOADS

# a walk over made trees, whose page answers each scroll from `script`: the words of the read-through, and what was asked
WALK = r"""
import json, os, sys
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

def grown(question, number):
    from lists_as_scrolled import changes
    if number != 1: return {'tree': None}
    return {'tree': changes(tree('Alpha button'), tree('Alpha button', 'Drawn button'))}

got = {'grown': walked(grown, tree('Alpha button')), 'stopped': walked(lambda question, number: {'stop': 'the page navigated'} if number == 2 else {'tree': None}, tree('Alpha button', 'Beta button'))}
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

    def test_a_walk_stopped_in_the_read_through_asks_nothing_more_and_gives_no_lists(self):
        self.assertEqual(self.got['stopped']['found'], {'stopped': 'the page navigated'})
        self.assertEqual(len(self.got['stopped']['asked']), 2)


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
