"""A11-1298 step 1: the generator of made-up pages, its geometry set and the browser's check of the layout."""
import contextlib, io, json, pathlib, subprocess, tempfile, unittest

from rule_pages import __main__ as command, check, make

HERE = pathlib.Path(__file__).resolve().parent
COMMITTED = HERE / 'pages' / 'geometry'
CHROME = check.installed_chrome()

# a family no file of the generator knows: a button that grows when Enter is pressed on it, so the case has an event and a check before and after it
MADE_UP = """PROPERTIES = {'grows': (True, False), 'start': (10, 20)}
CSS = '[data-subject] { box-sizing: border-box; padding: 0; border: 0; height: 10px; }'
def page_of(case): return 'only'
def words(case): return ['grows' if case['grows'] else 'stays', f"s{case['start']}"]
def markup(case, name):
    grow = ' onclick="this.style.width = `90px`"' if case['grows'] else ''
    return f'<button data-subject type="button" aria-label="{name}" style="width: {case["start"]}px"{grow}></button>'
def keys(case): return ['enter', 'list:links']
MEASURE = 'element => ({ width: element.getBoundingClientRect().width })'
def laid_out(case, measured): return None if measured['width'] == case['start'] else f"width is {measured['width']}"
def laid_out_after(case, measured): return None if measured['width'] == 90 else f"after Enter the width is {measured['width']}"
"""


def read(folder): return {path.name: path.read_bytes() for path in pathlib.Path(folder).iterdir() if path.name != make.LAYOUT}


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)


class Maker(Folder):
    def test_the_same_seed_gives_the_same_pages_and_keys(self):
        make.make('geometry', 7, self.folder / 'a')
        make.make('geometry', 7, self.folder / 'b')
        self.assertEqual(read(self.folder / 'a'), read(self.folder / 'b'))
        self.assertEqual(len([name for name in read(self.folder / 'a') if name.endswith('.keys.json')]), 9)

    def test_another_seed_orders_the_same_cases_otherwise(self):
        family = make.load('geometry')
        one, two = make.pages(family, 1), make.pages(family, 2)
        self.assertNotEqual(one, two)
        self.assertEqual({page: sorted(name for name, _ in on) for page, on in one.items()}, {page: sorted(name for name, _ in on) for page, on in two.items()})

    def test_the_committed_pages_are_the_seeds(self):
        make.make('geometry', 1, self.folder)
        self.assertEqual(read(self.folder), read(COMMITTED))

    def test_the_geometry_set_is_162_cases_of_their_own_names_on_nine_pages_of_18(self):
        made = make.pages(make.load('geometry'), 1)
        names = [name for on_page in made.values() for name, _ in on_page]
        self.assertEqual((len(made), {len(on_page) for on_page in made.values()}, len(names), len(set(names))), (9, {18}, 162, 162))
        self.assertIn('case w1 h0 hidden edge focus', names)

    def test_an_element_too_narrow_to_lie_across_the_edge_starts_on_its_last_inner_pixel(self):
        geometry = make.load('geometry')
        self.assertEqual([geometry.left_of({'width': width, 'position': 'edge'}) for width in (0, 1, 100)], [199, 199, 150])

    def test_two_cases_of_one_name_are_refused(self):
        family = make.load('geometry')
        family.words = lambda case: ['same']
        with self.assertRaisesRegex(ValueError, 'one name'): make.pages(family, 1)

    def test_an_unknown_family_is_refused_by_name(self):
        with self.assertRaisesRegex(SystemExit, 'no family nothing'): make.load('nothing')

    def test_the_whole_pages_keys_are_pressed_once_and_a_cases_own_for_each(self):
        (self.folder / 'made_up.py').write_text(MADE_UP)
        made = make.make('made_up', 1, self.folder / 'out', self.folder)
        keys = json.loads(made['only.keys.json'])
        names = [entry['name'] for entry in json.loads(made[make.MANIFEST])['pages'][0]['cases']]
        self.assertEqual(keys, [{'key': 'enter', 'cases': [name]} for name in names] + [{'key': 'list:links', 'cases': names}])

    def test_the_committed_answer_of_the_browser_is_for_every_case(self):
        answer = json.loads((COMMITTED / make.LAYOUT).read_text())
        self.assertEqual((answer['cases'], answer['laidOut'], answer['notLaidOut']), (162, 162, []))

    def test_new_pages_keep_no_browser_answer_of_the_old_ones(self):
        (self.folder / make.LAYOUT).write_text('{}')
        make.make('geometry', 1, self.folder)
        self.assertFalse((self.folder / make.LAYOUT).exists())

    def test_the_command_writes_the_pages(self):
        with contextlib.redirect_stdout(io.StringIO()) as said: command.main(['make', 'geometry', '--seed', '1', '--out', str(self.folder)])
        self.assertIn('9 pages', said.getvalue())
        self.assertEqual(read(self.folder), read(COMMITTED))


@unittest.skipUnless(CHROME, 'needs a Chrome or a Chromium')
class Layout(Folder):
    def change(self, page, name, old, new):
        """The page with `old` made `new` inside one case's element, so that the case is laid out wrongly on purpose."""
        path = self.folder / f'{page}.html'
        lines = path.read_text().split('\n')
        at = next(number for number, line in enumerate(lines) if f'data-case="{name}"' in line)
        self.assertIn(old, lines[at])
        lines[at] = lines[at].replace(old, new)
        path.write_text('\n'.join(lines))

    def test_every_geometry_case_is_laid_out_as_meant(self):
        make.make('geometry', 1, self.folder)
        answer = check.check(self.folder, CHROME)
        self.assertEqual((answer['cases'], answer['laidOut'], answer['notLaidOut']), (162, 162, []))
        self.assertEqual(json.loads((self.folder / make.LAYOUT).read_text()), answer)

    def test_a_case_laid_out_wrongly_is_reported_and_not_counted(self):
        make.make('geometry', 1, self.folder)
        self.change('w100-h100', 'case w100 h100 hidden inside focus', 'width: 100px', 'width: 99px')
        self.change('w1-h1', 'case w1 h1 scroll edge focus', '<button data-subject', '<button data-subject disabled')
        self.change('w0-h0', 'case w0 h0 visible inside nofocus', 'data-subject', 'data-other')
        self.change('w0-h1', 'case w0 h1 visible inside focus', '<button data-subject', '<button data-subject tabindex="-1"')
        self.change('w1-h0', 'case w1 h0 visible inside nofocus', 'alt="case w1 h0 visible inside nofocus"', 'alt=""')
        self.change('w1-h100', 'case w1 h100 hidden inside nofocus', 'left: 50px', 'visibility: hidden; left: 50px')
        answer = check.check(self.folder, CHROME)
        self.assertEqual(answer['laidOut'], 156)
        why = {each['case']: each['why'] for each in answer['notLaidOut']}
        self.assertEqual(why, {'case w0 h1 visible inside focus': 'tabStop is False, meant True',
                               'case w1 h0 visible inside nofocus': 'name is , meant one ending in w1 h0 visible inside nofocus',
                               'case w1 h100 hidden inside nofocus': 'visibility is hidden, meant visible',
                               'case w100 h100 hidden inside focus': 'width is 99, meant 100',
                               'case w1 h1 scroll edge focus': 'focused is False, meant True',
                               'case w0 h0 visible inside nofocus': 'the page has no element marked data-subject for it'})

    def test_a_family_of_a_folder_of_its_own_is_made_and_checked_before_and_after_its_key(self):
        (self.folder / 'made_up.py').write_text(MADE_UP)
        make.make('made_up', 1, self.folder / 'out', self.folder)
        answer = check.check(self.folder / 'out', CHROME, self.folder)
        self.assertEqual((answer['cases'], answer['laidOut']), (4, 2))
        self.assertEqual({each['case']: each['why'] for each in answer['notLaidOut']},
                         {'case stays s10': 'after Enter the width is 10', 'case stays s20': 'after Enter the width is 20'})


@unittest.skipUnless(CHROME, 'needs a Chrome or a Chromium')
class EndedEarly(Folder):
    def test_a_check_that_ends_early_leaves_no_older_answer(self):
        (self.folder / 'made_up.py').write_text(MADE_UP.replace('element.getBoundingClientRect()', 'element.missing.width'))
        make.make('made_up', 1, self.folder / 'out', self.folder)
        (self.folder / 'out' / make.LAYOUT).write_text('{}')
        with self.assertRaisesRegex(RuntimeError, 'TypeError'): check.check(self.folder / 'out', CHROME, self.folder)
        self.assertFalse((self.folder / 'out' / make.LAYOUT).exists())


class Predictor(unittest.TestCase):
    def test_the_runtime_names_no_page_case_or_fixture_of_these(self):
        runtime = HERE.parents[1] / 'runtime'
        tracked = subprocess.run(['git', 'ls-files', '-z'], cwd=runtime, capture_output=True, text=True, check=True).stdout.split('\0')
        cases = [name for path in sorted(make.FAMILIES.glob('*.py')) for family in [make.load(path.stem)] for name in (make.name_of(family, case) for case in make.cases(family))]
        labels = [name.removeprefix(make.PREFIX) for name in cases]
        named = [HERE.name, *labels, *(label.replace(' ', '-') for label in labels)]      # a case's words, and as its links' addresses spell them
        found = [(file, word) for file in tracked if file for text in [(runtime / file).read_bytes()] for word in named if word.encode() in text]
        self.assertEqual(found, [])


if __name__ == '__main__': unittest.main()
