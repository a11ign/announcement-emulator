"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_lost_pages.py'   (from the repository root)"""
import json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import dev_loop as dl

A, B = '160.0.8195.19', '159.0.8154.6'
READING = 'devtools-linux'
STATUS_FILE = 'page-status.json'
PAGES = ['http://capture-host:18100/', 'http://capture-host:18609/', 'http://capture-host:18610/']


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f: json.dump(value, f)


def scored_round(root, name, of_build):
    """A scored round as score_round.sh leaves it: the agreement.json of each build, then `units` run through the command line, as the pass runs it. `of_build` is {build: [status of each of PAGES]}."""
    held_out, scored = os.path.join(root, 'work', name), os.path.join(root, 'scored', name)
    for build, statuses in of_build.items():
        for reading in (READING, f'{READING}-second'):
            write(os.path.join(held_out, build, reading, 'agreement.json'), {'rows': [], 'status': {page: {'status': status} for page, status in zip(PAGES, statuses)}})
    os.makedirs(scored)
    subprocess.run([sys.executable, os.path.join(HERE, 'dev_loop.py'), 'units', held_out, os.path.join(scored, dl.ALL_UNITS)], check=True)
    return scored


def bars_of(scored):
    """Stands for `round2_records.bars`: the pages compared are those of the status file beside it that are `comparable`."""
    statuses = dl.load(os.path.join(scored, STATUS_FILE)) if os.path.exists(os.path.join(scored, STATUS_FILE)) else {A: {READING: {}}}
    return [{'build': build, 'reading': READING, 'agreed': 10, 'units': 10, 'pages': sum(s == 'comparable' for s in of_build[READING].values()), 'fleetDiffers': None, 'classes': [], 'allUnits': 0}
            for build, of_build in statuses.items()]


def figure(root, rounds, secondary=()):
    out = os.path.join(root, 'out')
    with mock.patch.object(dl.records, 'bars', side_effect=bars_of):
        status = dl.main(['figure', out, *(f'{name}={path}' for name, path in rounds), *(arg for name in secondary for arg in ('--secondary', name))])
    with open(os.path.join(out, 'dev-figure.txt')) as f: text = f.read()
    return status, text, dl.load(os.path.join(out, 'dev-figure.json'))


ALL = ['comparable'] * 3
ONE_LOST = ['comparable', 'not comparable', 'comparable']


class LostPages(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.root = folder.name
        silenced = mock.patch('builtins.print'); silenced.start(); self.addCleanup(silenced.stop)

    def test_a_page_lost_in_one_build_fails_the_figure_with_its_port_and_status(self):
        status, text, saved = figure(self.root, [('r', scored_round(self.root, 'r', {A: ALL, B: ['comparable', 'not comparable', 'no passive reading']}))])
        self.assertEqual(status, 3)
        lines = text.splitlines()
        self.assertEqual(lines[0], 'INCOMPLETE: 2 pages missing, 0 cut short of 3')      # A11-1299: said before all else
        start = lines.index('FIGURE NOT VALID: 2 pages were lost in one build and compared in the other')
        self.assertEqual((start, lines[start + 1]), (3, f'  {B} {READING}: 18609 (not comparable), 18610 (no passive reading)'))
        self.assertFalse(saved['met'])
        self.assertEqual([(row['build'], row['address'], row['status']) for row in saved['lostPages']], [(B, PAGES[1], 'not comparable'), (B, PAGES[2], 'no passive reading')])

    def test_the_figures_own_line_says_the_pages_expected_beside_the_pages_compared(self):
        unread = ['comparable', 'comparable', 'no fleet reading']
        _, text, _ = figure(self.root, [('r', scored_round(self.root, 'r', {A: ALL, B: ONE_LOST})), ('s', scored_round(self.root, 's', {A: unread, B: unread}))])
        lines = {build: text.split(f'\nINCOMPLETE {build} {READING}: ')[1].splitlines()[0] for build in (A, B)}      # A11-1299: pages with no fleet reading
        self.assertIn('(5 of 5 pages compared)', lines[A])
        self.assertIn('(4 of 5 pages compared)', lines[B])

    def test_a_page_lost_in_every_build_does_not_fail_and_shows_in_the_line(self):
        status, text, saved = figure(self.root, [('r', scored_round(self.root, 'r', {A: ONE_LOST, B: ONE_LOST}))])
        self.assertEqual((status, saved['met'], saved['lostPages']), (0, True, []))
        self.assertNotIn('NOT VALID', text); self.assertIn('(2 of 3 pages compared)', text)

    def test_a_pass_of_one_build_does_not_fail(self):
        status, _, saved = figure(self.root, [('r', scored_round(self.root, 'r', {B: ONE_LOST}))])
        self.assertEqual((status, saved['lostPages']), (0, []))

    def test_another_status_is_not_a_lost_page(self):
        status, _, _ = figure(self.root, [('r', scored_round(self.root, 'r', {A: ALL, B: ['comparable', 'other page state', 'served by different code']}))])
        self.assertEqual(status, 0)

    def test_a_page_over_its_memory_limit_in_one_build_alone_is_a_lost_page_and_is_printed_by_name_for_each_build(self):
        over = ['comparable', dl.lost_pages.OVER_MEMORY, 'comparable']
        status, text, saved = figure(self.root, [('r', scored_round(self.root, 'r', {A: ALL, B: over}))])
        self.assertEqual((status, saved['met'], [row['address'] for row in saved['lostPages']]), (dl.LOST_PAGE_EXIT, False, [PAGES[1]]))
        self.assertIn(f'Pages not read, over its memory limit (no unit of them is agreed or missed):\n  {B} {READING}: 18609 (not read, over its memory limit)', text)
        self.assertEqual([(row['build'], row['address']) for row in saved['overMemoryPages']], [(B, PAGES[1])])

    def test_a_page_over_its_memory_limit_in_every_build_is_still_printed(self):
        over = ['comparable', dl.lost_pages.OVER_MEMORY, 'comparable']
        status, text, saved = figure(self.root, [('r', scored_round(self.root, 'r', {A: over, B: over}))])
        self.assertEqual((status, saved['lostPages'], len(saved['overMemoryPages'])), (0, [], 2))
        self.assertIn(f'  {A} {READING}: 18609 (not read, over its memory limit)', text)

    def test_a_round_without_the_file_reads_as_before(self):
        scored = scored_round(self.root, 'r', {A: ALL, B: ONE_LOST})
        os.remove(os.path.join(scored, STATUS_FILE))
        status, text, saved = figure(self.root, [('r', scored)])
        self.assertEqual((status, saved['lostPages']), (0, []))
        self.assertIn('(0 pages compared)', text)

    def test_a_page_of_a_secondary_round_is_listed_and_does_not_fail(self):
        rounds = [('r', scored_round(self.root, 'r', {A: ALL, B: ALL})), ('old', scored_round(self.root, 'old', {A: ALL, B: ONE_LOST}))]
        status, text, saved = figure(self.root, rounds, secondary=['old'])
        self.assertEqual((status, saved['met'], saved['lostPages']), (0, True, []))
        self.assertIn(f'they do not fail the figure):\n  {B} {READING}: 18609 (not comparable)', text)
        self.assertEqual([row['address'] for row in saved['secondaryLostPages']], [PAGES[1]])


class AReadingThatContradictsItsPage(unittest.TestCase):
    def test_a_page_not_read_for_it_in_one_build_and_compared_in_the_other_is_lost(self):
        """A11-1064: the figure is not met, by the rule there is."""
        for status in (dl.lost_pages.CONTRADICTS, dl.lost_pages.LOST_PART):
            self.assert_lost(status)

    def assert_lost(self, status):
        found = dl.lost_pages.lost_in_round('r', {A: {READING: {PAGES[0]: 'comparable'}}, B: {READING: {PAGES[0]: status}}})
        self.assertEqual([(row['build'], row['status']) for row in found], [(B, status)])


if __name__ == '__main__': unittest.main()
