"""A11-1298 step 1: the generator of made-up pages, its geometry set and the browser's check of the layout."""
import base64, contextlib, io, json, pathlib, subprocess, tempfile, threading, unittest, urllib.request

from rule_pages import __main__ as command, check, compare, make, heard, serve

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


# ---- a stand-in for the two readers: what each would leave behind, made from the set's own manifest. Both say the start link, the case and the end link of each case in every list and walk the keys ask for

HEARD = {'screenReaderVersion': '2026.3.2', 'screenReaderBackend': 'own', 'browserVersion': '156.0', 'windowsBuild': '1', 'workerCode': 'w', 'captureProtocol': 68, 'windowSize': '1920x1080'}


def phrases(names):
    return [phrase for name in names for label in [name.removeprefix(make.PREFIX)] for phrase in (f'start {label}, link', f'{name}, button', f'end {label}, link')]


def attachment(name, value): return {'name': name, 'body': base64.b64encode(json.dumps(value).encode()).decode()}


def stand_in(folder, manifest, nvda_says=lambda page, number, said: said, foresay_says=lambda page, said: said):
    """A fetched job folder and a Playwright report of the pages of `manifest`. `nvda_says` and `foresay_says` change what one side says of a page."""
    job, captures, specs = folder / 'job', [], []
    job.mkdir()
    for entry in manifest['pages']:
        page, address = entry['page'], f"http://host:1/{entry['page']}.html"
        links = phrases(case['name'] for case in entry['cases'])
        for number in (1, 2):
            said = nvda_says(page, number, list(links))
            record = {'status': 200, 'capture': {'structure': {'links': said}, 'transcript': said, 'interaction': {'focusOrder': said[1:]}, 'environment': HEARD, 'diagnostics': []}}
            (job / f'{page}.p{number}.json').write_text(json.dumps(record))
            captures.append({'page': address, 'pass': number, 'status': 'done', 'file': f'{page}.p{number}.json'})
        said = foresay_says(page, list(links))
        speech = [{'cause': 'focus', 'text': 'unused', 'repeatFocus': phrase, 'utterances': [phrase]} for phrase in [*said[1:], said[0]]]      # the walk goes round, to the link NVDA's never asks
        prediction = {'predictedSpeech': speech, 'sweeps': [{'trigger': 'load', 'lists': {'links': said}}]}
        specs.append({'title': f'keyboard walk of {address}', 'tests': [{'results': [{'status': 'passed', 'attachments': [attachment('predicted-nvda-speech.json', prediction)]}]}]})
    (job / 'manifest.json').write_text(json.dumps({'job': 'fj-stand-in', 'startedAt': '2027-01-02T00:00:00Z', 'captures': captures}))
    (folder / 'report.json').write_text(json.dumps({'stats': {'startTime': '2027-01-02T00:00:00Z'}, 'suites': [{'specs': specs}]}))
    return job, folder / 'report.json'


def for_each_side(results, manifest, presses):
    """Puts into each side's kept reading what a reader that presses a case's own key would have heard."""
    for side in ('nvda.json', 'foresay-160.json'):
        said = json.loads((results / side).read_text())
        for entry in manifest['pages']:
            own = {case['name']: {'enter': presses(side, case['name'])} for case in entry['cases']}
            kept = said['pages'][entry['page']]
            for page in kept if side == 'nvda.json' else [kept]: page['own'] = own
        (results / side).write_text(json.dumps(said))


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


class ComparingAMadeUpFamily(Folder):
    """A family no file of the runner or of the comparison knows, taken through both with a stand-in reader."""

    def compared(self, **says):
        """The comparison of the made-up family's four cases, each command run as it is from the command line."""
        (self.folder / 'made_up.py').write_text(MADE_UP)
        self.pages = self.folder / 'pages'
        manifest = json.loads(make.make('made_up', 1, self.pages, self.folder)[make.MANIFEST])
        (self.pages / make.LAYOUT).write_text(json.dumps({'notLaidOut': self.unlaid}))
        job, report = stand_in(self.folder, manifest, **says)
        results, figure = self.folder / 'results', self.folder / 'figure.json'
        with contextlib.redirect_stdout(io.StringIO()) as said:
            command.main(['nvda', str(job), '--out', str(results / 'nvda.json')])
            command.main(['foresay', str(report), '--build', '160', '--out', str(results / 'foresay-160.json')])
            if self.presses: for_each_side(results, manifest, self.presses)
            command.main(['compare', str(results), '--pages', str(self.pages), '--figure', str(figure)])
        self.said, self.figure = said.getvalue(), json.loads(figure.read_text())['made_up']
        return json.loads((results / 'comparison.json').read_text())['160']

    unlaid = []
    presses = staticmethod(lambda side, case: ['pressed'])      # what each side's reading says of a case's own key, which no reader of the fleet or of the corpus presses yet

    def counts(self): return {name: value for name, value in self.figure['builds']['160'].items() if name != 'foresayDate'}

    def test_two_readers_that_say_the_same_agree_on_every_case(self):
        answer = self.compared()
        self.assertEqual((answer['differences'], answer['condition']), ([], None))
        self.assertEqual(self.counts(), {'cases': 4, 'agree': 4, 'differ': 0, 'notSteady': 0, 'notRead': 0, 'notLaidOut': 0, 'ofNoCase': 0})
        self.assertEqual((self.figure['nvda']['job'], self.figure['nvda']['workerCode']), ('fj-stand-in', 'w'))

    def test_a_case_said_otherwise_is_named_with_the_key_and_the_smallest_condition(self):
        answer = self.compared(foresay_says=lambda page, said: [phrase.replace('case grows s20, button', 'case grows s20, button, off screen') for phrase in said])
        self.assertEqual([(each['case'], each['key'], each['kind']) for each in answer['differences']], [('case grows s20', 'list:links', 'off screen')])
        self.assertEqual(answer['condition'], {'grows': True, 'start': 20})
        self.assertEqual((self.counts()['agree'], self.counts()['differ']), (3, 1))
        self.assertIn('case grows s20 [list:links] off screen', self.said)

    def test_a_case_one_pass_says_otherwise_is_not_steady_and_in_no_other_count(self):
        answer = self.compared(nvda_says=lambda page, number, said: [phrase for phrase in said if not (number == 2 and phrase == 'case stays s10, button')],
                               foresay_says=lambda page, said: [phrase.replace('case stays s10, button', 'case stays s10, toggle button') for phrase in said])
        self.assertEqual(answer['cases']['case stays s10'], 'not steady')
        self.assertEqual(answer['differences'], [])
        self.assertEqual(self.counts(), {'cases': 4, 'agree': 3, 'differ': 0, 'notSteady': 1, 'notRead': 0, 'notLaidOut': 0, 'ofNoCase': 0})

    def test_a_case_nvda_said_nothing_of_is_not_read_and_never_agrees(self):
        def silent(*said): return [phrase for phrase in said[-1] if 's10' not in phrase]
        answer = self.compared(nvda_says=silent, foresay_says=silent)
        self.assertEqual((self.counts()['notRead'], self.counts()['agree']), (2, 2))

    def test_a_page_nvda_read_once_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'two passes'): compare.unsteady_cases([], [{}], {})

    def test_a_case_not_laid_out_as_meant_is_not_counted(self):
        self.unlaid = [{'case': 'case stays s20'}]
        answer = self.compared(foresay_says=lambda page, said: [phrase.replace('case stays s20, button', 'case stays s20, link') for phrase in said])
        self.assertEqual((answer['cases']['case stays s20'], answer['differences']), ('not laid out', []))
        self.assertEqual((self.counts()['notLaidOut'], self.counts()['agree']), (1, 3))

    def test_what_is_said_of_no_case_is_the_pages_own(self):
        self.compared(foresay_says=lambda page, said: [*said, 'address bar, edit'])
        self.assertEqual(self.counts()['ofNoCase'], 1)
        self.assertIn('the page only [list:links]', self.said)

    def test_a_name_spaced_otherwise_by_a_reader_is_still_its_case(self):
        answer = self.compared(nvda_says=lambda page, number, said: [phrase.replace(' s', ' s ') for phrase in said], foresay_says=lambda page, said: [phrase.replace(' s', ' s ') for phrase in said])
        self.assertEqual((answer['differences'], self.counts()['agree']), ([], 4))

    def test_a_capture_that_failed_is_refused(self):
        (self.folder / 'job').mkdir()
        (self.folder / 'job' / 'manifest.json').write_text(json.dumps({'captures': [{'page': 'http://h/a.html', 'pass': 1, 'status': 'failed', 'file': 'a', 'error': 'no NVDA'}]}))
        with self.assertRaisesRegex(ValueError, 'a.html pass 1 was not captured: no NVDA'): heard.nvda(self.folder / 'job')

    def test_a_case_whose_own_key_no_reader_pressed_is_not_read_and_never_agrees(self):
        self.presses = None
        answer = self.compared()
        self.assertEqual(set(answer['cases'].values()), {'not read'})
        self.assertEqual((self.counts()['notRead'], self.counts()['agree']), (4, 0))

    def test_what_a_cases_own_key_said_otherwise_is_a_difference_of_that_key(self):
        self.presses = lambda side, case: ['grown' if side == 'nvda.json' and case == 'case grows s10' else 'pressed']
        answer = self.compared()
        self.assertEqual([(each['case'], each['key'], each['kind']) for each in answer['differences']], [('case grows s10', 'enter', 'words')])

    def test_captures_of_two_sets_of_versions_are_refused(self):
        manifest = {'pages': [{'page': 'only', 'cases': [{'name': 'case a'}]}]}
        job, _ = stand_in(self.folder, manifest)
        record = json.loads((job / 'only.p2.json').read_text())
        record['capture']['environment'] = {**HEARD, 'browserVersion': '157.0'}
        (job / 'only.p2.json').write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, '2 different sets of versions'): heard.nvda(job)

    def test_a_reading_of_foresay_that_did_not_finish_is_refused(self):
        _, report = stand_in(self.folder, {'pages': [{'page': 'only', 'cases': [{'name': 'case a'}]}]})
        report.write_text(report.read_text().replace('"passed"', '"timedOut"'))
        with self.assertRaisesRegex(ValueError, 'did not finish'): heard.foresay(report, '160')


class Comparison(unittest.TestCase):
    def test_how_the_phrases_of_a_case_differ(self):
        self.assertEqual([compare.kind_of(*sides) for sides in ((['a'], ['a']), (['a'], []), (['a, off screen'], ['a']), (['a, link'], ['a, button']))], [None, 'left out', 'off screen', 'words'])

    def test_cases_in_another_order_are_named(self):
        names = compare.names_of(['case a', 'case b', 'case c'])
        found = compare.differences('links', ['case a', 'case b', 'case c'], ['case b', 'case c', 'case a'], names)
        self.assertEqual([(each['case'], each['kind']) for each in found], [('case a', 'order')])

    def test_only_the_first_link_nvdas_walk_never_asks_is_dropped(self):
        self.assertEqual(compare.without_the_first_link(['b', 'end a, link', 'start a, link, focused'], ['b', 'end a, link'], 'case a'), ['b', 'end a, link'])
        self.assertEqual(compare.without_the_first_link(['start a, link'], ['start a, link'], 'case a'), ['start a, link'])

    def test_a_walk_of_nvdas_cut_short_shows_as_left_out(self):
        names = compare.names_of(['case a', 'case b'])
        said = {'tab': ['case a, button']}
        found, _ = compare.of_page([{'key': 'walk:tab'}], said, {'tab': ['case a, button', 'case b, button', 'start a, link']}, names, first='case a')
        self.assertEqual([(each['case'], each['kind']) for each in found], [('case b', 'left out')])

    def test_a_line_that_says_the_role_first_is_still_its_cases(self):
        self.assertEqual(compare.case_of('link, start w 0', compare.names_of(['case w0'])), 'case w0')

    def test_another_order_is_named_beside_a_case_left_out(self):
        names = compare.names_of(['case a', 'case b', 'case c'])
        found = compare.differences('list:links', ['case a', 'case b', 'case c'], ['case c', 'case b'], names)
        self.assertEqual({each['kind'] for each in found}, {'left out', 'order'})

    def test_the_smallest_condition_is_the_fewest_values_no_agreeing_case_has(self):
        cases = [{'w': w, 'h': h} for w in (0, 1) for h in (0, 1)]
        self.assertEqual(compare.smallest_condition([case for case in cases if case['w'] == 0], [case for case in cases if case['w'] == 1]), {'w': 0})
        diagonal, other = [cases[0], cases[3]], [cases[1], cases[2]]
        self.assertEqual(compare.smallest_condition(diagonal, other), {'nearest': [cases[0], cases[1]]})

    def test_a_key_the_comparison_cannot_read_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'list:buttons'): compare.of_page([{'key': 'list:buttons', 'cases': []}], {}, {}, {})

    def test_the_committed_comparison_and_figure_are_of_the_committed_words(self):
        results = HERE / 'results' / 'geometry'
        with tempfile.TemporaryDirectory() as folder:
            copy = pathlib.Path(folder)
            for path in results.glob('*.json'): (copy / path.name).write_bytes(path.read_bytes())
            compare.compare(copy, COMMITTED, copy / 'figure.json')
            self.assertEqual((copy / 'comparison.json').read_bytes(), (results / 'comparison.json').read_bytes())
            self.assertEqual((copy / 'figure.json').read_bytes(), (HERE / 'figure.json').read_bytes())


class Served(Folder):
    def test_a_link_of_a_rule_page_leads_to_a_page_and_not_to_an_error(self):
        (self.folder / 'a.html').write_text('the page')
        server = serve.server(self.folder, '127.0.0.1', 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        said = {path: urllib.request.urlopen(f'http://127.0.0.1:{server.server_address[1]}{path}', timeout=10).read() for path in ('/a.html', '/to/start-of-a')}
        self.assertEqual(said, {'/a.html': b'the page', '/to/start-of-a': serve.ELSEWHERE})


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
