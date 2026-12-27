"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py'   (from the repository root)

A11-1064: a reading whose lists contradict its own page is refused. The trees and predictions are the test's own."""
import base64, contextlib, inspect, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', 'runtime'))
import quiet_monitoring  # noqa: E402,F401
import dev_loop as dl
import measure, own_page
from test_a11_935_focused_dialog import QUIET
from test_a11_946_focused_modal import APageWithAFocusedModal, key
from test_a11_1064_key_during_a_read import loaded, moved, read

FULL = {'headings': ['Shop, heading, level 1'], 'landmarks': ['main landmark'], 'formFields': [], 'graphics': [], 'links': ['Offers, link'], 'lists': [], 'frames': []}
NONE = {kind: [] for kind in FULL}
CENSUS = {'heading': 1, 'link': 1, 'graphic': 0, 'landmark': 1}
NOTHING_THERE = {'heading': 0, 'link': 0, 'graphic': 0, 'landmark': 0}


def prediction(lists=FULL, census=CENSUS, **sweep):
    return {'predictedSpeech': [{'cause': 'load', 'text': 'Shop, document', 'utterances': ['Shop, document']}], 'sweeps': [{'trigger': 'load', 'lists': {**lists}, 'census': census, **sweep}]}


def rooted(seen, **outside):
    return {'rooted': {'seenBeforeKeys': seen, 'outside': {'headings': 0, 'landmarks': 0, 'links': 0, 'formFields': 0, 'lists': 0, 'graphics': 0, **outside}}}


def cut(reason="the sweep's time ran out", *kinds): return [{'reason': reason, 'kinds': list(kinds)}]


class TheFaultItself(APageWithAFocusedModal):
    """18654 in owner-13: the walk's first Tab came while the load was read and put the focus in a cookie dialog, and the page was swept as that dialog. Step 1's rule is taken out: the tree's focus is dated by the start of its read."""
    def swept(self, without_the_rule):
        if without_the_rule: self.predictor.key_before_the_focus = lambda page, snap: self.predictor.key_heard_before(page, snap['t'])
        self.see(loaded(), key(472), moved(473), read(446, ms=247), QUIET)
        self.predictor.finish()
        (load,) = [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']
        return prediction({**NONE, **load['lists']}, load['census'], tree=load['tree'])

    def test_the_reading_is_refused(self):
        reading = self.swept(without_the_rule=True)
        self.assertEqual(reading['sweeps'][0]['lists']['headings'], [])
        self.assertEqual(own_page.contradicts(reading), ['read from a dialog that no tree from before the first key had the focus in, with none of what the page holds outside it: headings (1)'])

    def test_with_the_rule_the_page_is_read_and_accepted(self):
        self.assertEqual(own_page.contradicts(self.swept(without_the_rule=False)), [])


class Contradicts(unittest.TestCase):
    def test_a_page_with_no_headings_links_or_graphics_is_accepted(self):
        self.assertEqual(own_page.contradicts(prediction(NONE, NOTHING_THERE)), [])

    def test_an_empty_list_of_a_finished_walk_is_accepted_though_the_census_counts_one(self):
        """18171: one landmark that NVDA's walk never stops at."""
        self.assertEqual(own_page.contradicts(prediction({**FULL, 'landmarks': []})), [])

    def test_a_dialog_nothing_vouches_for_that_lists_none_of_a_kind_outside_it_is_refused(self):
        refused = own_page.contradicts(prediction(FULL, tree=rooted(False, graphics=22, headings=19)))
        self.assertEqual(len(refused), 1)
        self.assertIn('graphics (22)', refused[0]); self.assertNotIn('headings', refused[0])      # the dialog lists a heading of its own

    def test_a_dialog_that_had_the_focus_before_the_first_key_is_accepted(self):
        self.assertEqual(own_page.contradicts(prediction(NONE, NOTHING_THERE, tree=rooted(True, graphics=22))), [])

    def test_a_dialog_with_nothing_outside_it_of_what_it_does_not_list_is_accepted(self):
        self.assertEqual(own_page.contradicts(prediction(FULL, tree=rooted(False, links=3))), [])

    def test_a_walk_cut_short_with_an_empty_list_of_a_kind_the_tree_holds_is_refused(self):
        for kind, counted in own_page.CENSUS_KINDS.items():
            refused = own_page.contradicts(prediction(NONE, {**NOTHING_THERE, counted: 4}, cutShort=cut('a key of the sweep failed', kind)))
            self.assertEqual(refused, [f'no {kind}, from a walk that did not finish (a key of the sweep failed), on a page whose tree holds 4'])

    def test_a_walk_cut_short_is_accepted_where_it_listed_something_or_the_tree_holds_none(self):
        self.assertEqual(own_page.contradicts(prediction(FULL, cutShort=cut('r', 'headings', 'links'))), [])
        self.assertEqual(own_page.contradicts(prediction(NONE, {**NOTHING_THERE, 'link': 1}, cutShort=cut('r', 'headings'))), [])

    def test_next_to_nothing_on_a_page_with_content_is_refused(self):
        self.assertEqual(own_page.contradicts(prediction(NONE, NOTHING_THERE, nearlyEmpty={'treeNodes': 416})), ['almost nothing found on a page whose tree had 416 nodes'])

    def test_a_load_that_was_never_swept_is_refused_and_a_dialog_that_was_not_is_not(self):
        def unswept(trigger): return {'predictedSpeech': [], 'sweeps': [], 'sweepsNotMade': [{'trigger': trigger, 'reason': 'the sweeper has ended'}]}
        self.assertEqual(own_page.contradicts(unswept('load')), ['its load was not swept: the sweeper has ended'])
        self.assertEqual(own_page.contradicts(unswept('dialog')), [])

    def test_the_sweep_looked_at_is_the_one_the_measure_takes_the_lists_from(self):
        reading = prediction(NONE, NOTHING_THERE, nearlyEmpty={'treeNodes': 416})      # an empty document's sweep
        reading['sweeps'].append(prediction()['sweeps'][0])
        self.assertIs(measure.chosen_sweep, own_page.chosen_sweep)
        self.assertEqual(own_page.contradicts(reading), [])

    def test_the_answer_depends_on_the_prediction_alone(self):
        """No record of the fleet and no score can be given to it, and neither what reads them nor what scores is imported."""
        self.assertEqual(list(inspect.signature(own_page.contradicts).parameters), ['prediction'])
        imported = {line.split()[1].rstrip(',') for line in inspect.getsource(own_page).splitlines() if line.startswith(('import ', 'from '))}
        self.assertEqual(inspect.getsource(own_page).count('\nimport '), 1)
        self.assertEqual(imported, {'argparse'})


def spec(address, reading):
    body = base64.b64encode(json.dumps(reading).encode()).decode()
    return {'title': f'keyboard walk of {address}', 'tests': [{'results': [{'status': 'passed', 'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}


def report(*specs): return {'suites': [{'suites': [{'specs': list(specs)}]}]}


BAD, GOOD = prediction(NONE, NOTHING_THERE, nearlyEmpty={'treeNodes': 416}), prediction()
ONE, TWO = 'http://capture-host:18654/', 'http://capture-host:18515/'


class TheRepeatedReading(unittest.TestCase):
    def test_only_the_pages_that_contradict_themselves_are_read_again(self):
        pages = [{'address': ONE, 'number': 1}, {'address': TWO, 'number': 2}]
        for listed in (pages, {'sample': pages}):
            self.assertEqual(own_page.pages_to_repeat(report(spec(ONE, BAD), spec(TWO, GOOD)), listed), pages[:1])
        self.assertEqual(own_page.pages_to_repeat(report(spec(ONE, GOOD)), pages), [])

    def test_the_second_test_takes_the_place_of_the_first_whether_it_is_valid_or_not(self):
        for second, valid in ((GOOD, True), ({**BAD, 'sweeps': [{**BAD['sweeps'][0], 'nearlyEmpty': {'treeNodes': 9}}]}, False)):
            first, again = report(spec(ONE, BAD), spec(TWO, GOOD)), report(spec(ONE, second))
            joined, run = dl.merge_runs([first, again], [{'tests': 2, 'lostEvents': 1, 'workers': [1]}, {'tests': 1, 'lostEvents': 2, 'workers': [2]}])
            self.assertEqual([(a, own_page.prediction_in(s)) for a, s in own_page.specs(joined)], [(TWO, GOOD), (ONE, second)])
            self.assertEqual((run['tests'], run['lostEvents'], run['workers']), (3, 3, [1, 2]))
            self.assertEqual(own_page.repeats(first, again), [{'address': ONE, 'reasons': own_page.contradicts(BAD), 'valid': valid}])

    def test_a_page_the_second_reading_left_nothing_of_keeps_its_first_and_is_not_valid(self):
        nothing = {'title': f'keyboard walk of {ONE}', 'tests': [{'results': []}]}
        for again in (report(), report(nothing)):
            joined, _ = dl.merge_runs([report(spec(ONE, BAD)), again], [{'workers': []}, {'workers': []}])
            self.assertEqual(own_page.failures(joined), {ONE: own_page.contradicts(BAD)})
            self.assertFalse(own_page.repeats(report(spec(ONE, BAD)), again)[0]['valid'])

    def test_a_repeat_that_was_not_kept_leaves_the_first_reading_and_is_still_said(self):
        with tempfile.TemporaryDirectory() as d:
            own_page.write(os.path.join(d, 'report.json'), report(spec(ONE, BAD))); own_page.write(os.path.join(d, 'run.json'), {'workers': [1]})
            own_page.replace_command(d, os.path.join(d, 'repeat'))
            self.assertEqual([(r['address'], r['valid']) for r in own_page.load(os.path.join(d, 'repeated.json'))], [(ONE, False)])
            self.assertEqual((own_page.load(os.path.join(d, 'report.json')), own_page.load(os.path.join(d, 'run.json'))), (report(spec(ONE, BAD)), {'workers': [1]}))

    def test_the_pass_says_how_many_were_read_again_and_names_those_not_read(self):
        self.assertEqual(own_page.said([]), ['Readings repeated: 0'])
        repeated = [{'address': ONE, 'valid': False}, {'address': TWO, 'valid': True}]
        self.assertEqual(own_page.said(repeated), ['Readings repeated: 2 (18654, 18515)', 'Not read, by name: 18654'])
        with tempfile.TemporaryDirectory() as d:
            files = [os.path.join(d, n) for n in ('a.json', 'b.json')]
            for path, rows in zip(files, (repeated[:1], repeated[1:])): own_page.write(path, rows)
            with contextlib.redirect_stdout(io.StringIO()) as out: own_page.main(['say', *files])
        self.assertEqual(out.getvalue().splitlines(), own_page.said(repeated))


if __name__ == '__main__': unittest.main()
