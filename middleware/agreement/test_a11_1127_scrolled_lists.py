"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1127_scrolled_lists.py'   (from the repository root)

The list figure twice from one reading (scrolled_lists.py): made-up readings whose `asked` lists differ from the load's, scored by the tooling a pass is scored with."""
import base64, json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_only_pages import A, B, HEADINGS, ONE, TWO, Made, address, read, walk      # noqa: E402
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import scrolled_lists      # noqa: E402

OFF, ON = 'lists, scrollAsNvda off', 'lists, scrollAsNvda on'


def add_asked(report_file, asked):
    """Gives the prediction of each page of `asked` ({port: headings}) an `asked` sweep with those headings."""
    with open(report_file) as f: report = json.load(f)
    for spec in report['suites'][0]['specs']:
        for port, headings in asked.items():
            if spec['title'] != f'keyboard walk of {address(port)}': continue
            attachment = spec['tests'][0]['results'][0]['attachments'][0]
            prediction = json.loads(base64.b64decode(attachment['body']))
            prediction['sweeps'].append({'trigger': 'asked', 'lists': {'headings': headings}, 'census': {'heading': len(HEADINGS), 'link': 0}})
            attachment['body'] = base64.b64encode(json.dumps(prediction).encode()).decode()
    with open(report_file, 'w') as f: json.dump(report, f)


class TheTwoFigures(Made):
    def scored(self, asked, predicted):
        after = self.readings('after', predicted)
        for build in (A, B): add_asked(os.path.join(after, build, 'report.json'), asked)
        return self.score(f'{ONE},{TWO}', self.a_pass(predicted=predicted), after)

    def test_the_figure_is_given_with_and_without_the_option_both_named_from_one_reading(self):
        short = {ONE: [HEADINGS[0]]}      # the load's list lacks two headings, which the scrolled walk hears
        out, text, result = self.scored({ONE: HEADINGS}, short)
        for build in (A, B):
            found = result['lists']['figures'][build]
            self.assertEqual((found[OFF]['headings'], found[ON]['headings']), ({'agreed': 1, 'units': 3}, {'agreed': 3, 'units': 3}))
            self.assertIn(f'{build} {OFF}: 1 of 3 units (headings 1 of 3)', text)
            self.assertIn(f'{build} {ON}: 3 of 3 units (headings 3 of 3)', text)
        page = result['asked'][0]
        self.assertEqual([m['i'] for m in page['scrolled'][A]['lost']], [1, 2])      # misses of BEFORE that the option's lists do not have
        self.assertEqual(page['builds'][A]['lost'], [])      # and the lists without it are as they were
        self.assertIn('with scrollAsNvda on', read(os.path.join(out, 'only-pages.txt')))

    def test_a_page_with_no_asked_sweep_is_named_and_counted_on_neither_side(self):
        _, text, result = self.scored({ONE: HEADINGS}, {})
        for build in (A, B):
            self.assertEqual(result['lists']['leftOut'][build], [address(TWO), address(18003)])
            self.assertEqual([result['lists']['figures'][build][name]['headings']['units'] for name in (OFF, ON)], [3, 3])      # page ONE's alone
        self.assertIn(f'left out of both, with no whole `asked` sweep (2): {address(TWO)}', text)
        self.assertEqual(result['asked'][1]['scrolled'], {})

    def test_the_readings_themselves_keep_the_loads_lists(self):
        out, _, result = self.scored({ONE: HEADINGS}, {ONE: [HEADINGS[0]]})
        for build in (A, B): self.assertEqual(result['asked'][0]['builds'][build]['after']['agreed'], 2)      # the title and one heading


class TheSweepThatStandsAsTheLoads(unittest.TestCase):
    def test_the_walks_fields_replace_the_loads_and_the_loads_tree_and_time_stay(self):
        load = {'trigger': 'load', 'url': 'u', 'atMs': 5, 'tree': 't', 'lists': {'links': ['a']}, 'census': {'link': 1}, 'cutShort': ['x']}
        asked = {'trigger': 'asked', 'url': 'u', 'atMs': 9, 'lists': {'links': ['b']}, 'census': {'link': 2}}
        changed = scrolled_lists.scrolled({'sweeps': [load, asked]})['sweeps']
        self.assertEqual(changed[0], {'trigger': 'load', 'url': 'u', 'atMs': 5, 'tree': 't', 'lists': {'links': ['b']}, 'census': {'link': 2}})

    def test_a_kind_the_planned_walk_finished_is_that_walks_and_a_kind_it_cut_short_is_the_whole_walks(self):
        planned = {'lists': {'links': ['the first'], 'formFields': ['button, unavailable']},
                   'walks': {'link': {'prevStop': 'budget', 'nextStop': 'exhausted'}, 'formField': {'prevStop': 'exhausted', 'nextStop': 'exhausted'}}}
        asked = {'trigger': 'asked', 'url': 'u', 'lists': {'links': ['the first', 'the last'], 'formFields': ['button']}, 'planned': planned}
        load = {'trigger': 'load', 'url': 'u', 'lists': {}}
        lists = scrolled_lists.scrolled({'sweeps': [load, asked]})['sweeps'][0]['lists']
        self.assertEqual(lists, {'links': ['the first', 'the last'], 'formFields': ['button, unavailable']})

    def test_an_asked_sweep_of_another_address_is_not_the_pages(self):
        load = {'trigger': 'load', 'url': 'u', 'lists': {}, 'census': {'link': 1}}
        self.assertIsNone(scrolled_lists.scrolled({'sweeps': [load, {'trigger': 'asked', 'url': 'v', 'lists': {}}]}))


if __name__ == '__main__': unittest.main()
