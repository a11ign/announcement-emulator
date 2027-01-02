"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page.py'   (from the repository root)

A11-1064: a reading whose lists contradict its own page is refused. A11-1153: so is one that lost part of its page. The trees and predictions are the test's own, and fixtures/a11-1153 holds what
runtime/test_a11_1153_lost_reading.py read from generated pages."""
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
        self.assertEqual(inspect.getsource(own_page).count('\nimport '), 2)
        self.assertEqual(imported, {'argparse', 'browser_crash'})      # A11-1191: what a crash means, which imports neither
        self.assertEqual({line for line in inspect.getsource(own_page.browser_crash).splitlines() if line.startswith(('import ', 'from '))}, {'import base64, json'})


def attachment(name, value): return {'name': name, 'body': base64.b64encode(json.dumps(value).encode()).decode()}


def spec(address, reading, **also):
    """A test's spec whose prediction is `reading`; `also` holds the other attachments, as `test_left` for `test-left.json`."""
    attachments = [attachment('predicted-nvda-speech.json', reading), *(attachment(f"{name.replace('_', '-')}.json", value) for name, value in also.items())]
    return {'title': f'keyboard walk of {address}', 'tests': [{'results': [{'status': 'passed', 'attachments': attachments}]}]}


def report(*specs): return {'suites': [{'suites': [{'specs': list(specs)}]}]}


BAD, GOOD = prediction(NONE, NOTHING_THERE, nearlyEmpty={'treeNodes': 416}), prediction()
ONE, TWO = 'http://capture-host:18654/', 'http://capture-host:18515/'


def keys_lost(**names):
    """A prediction of a whole reading but for the lost key presses `names`: {name: how many}, `Shift_Tab` for `Shift+Tab`."""
    by_key = {name.replace('_', '+'): count for name, count in names.items()}
    return {**prediction(), 'lostEvents': [{'cause': 'no-tree', 'count': sum(by_key.values()), 'byKind': {'keydown': sum(by_key.values())}, 'byKey': by_key}]}


def unnamed_keys(*counts):
    """As a report made before lost keys were named holds them."""
    return {**prediction(), 'lostEvents': [{'cause': 'no-tree', 'count': n, 'byKind': {'keydown': n}} for n in counts]}


def not_made(trigger, reason): return {**prediction(), 'sweepsNotMade': [{'trigger': trigger, 'reason': reason}]}


class LostPart(unittest.TestCase):
    def test_one_lost_tab_is_a_loss_whatever_took_it(self):
        for name in ('Tab', 'Shift_Tab'):
            self.assertEqual(own_page.lost_part(keys_lost(**{name: 1})), ['1 Tab press was not heard'])
        undelivered = keys_lost(Tab=1); undelivered['lostEvents'][0]['cause'] = 'undelivered'
        self.assertEqual(own_page.lost_part(undelivered), ['1 Tab press was not heard'])

    def test_the_tabs_of_every_entry_are_added_up(self):
        two = keys_lost(Tab=2); two['lostEvents'] += keys_lost(Shift_Tab=3)['lostEvents']
        self.assertEqual(own_page.lost_part(two), ['5 Tab presses were not heard'])

    def test_a_press_foresay_never_heard_is_read_again_for_a_tab_and_for_control_home(self):
        """A11-1162: `unheard` is the reporter's own cause, for a press the page never told of."""
        for by_key, reasons in (({'Tab': 1}, ['1 Tab press was not heard']), ({'Control_Home': 1}, ['Control+Home was not heard']),
                                ({'Control_Home': 1, 'Tab': 1}, ['1 Tab press was not heard', 'Control+Home was not heard']), ({'Escape': 1}, [])):
            unheard = keys_lost(**by_key); unheard['lostEvents'][0]['cause'] = 'unheard'
            self.assertEqual(own_page.lost_part(unheard), reasons, by_key)

    def test_the_other_keys_of_the_walk_are_no_loss_however_many(self):
        self.assertEqual(own_page.lost_part(keys_lost(Escape=3, Control=1, character=12)), [])

    def test_a_report_that_does_not_name_its_keys_is_judged_by_more_than_11_of_them(self):
        self.assertEqual(own_page.lost_part(unnamed_keys(11)), [])
        self.assertEqual(own_page.lost_part(unnamed_keys(12)), ['12 key presses were not heard, in a report that does not name them'])
        self.assertEqual(own_page.lost_part(unnamed_keys(6, 6)), ['12 key presses were not heard, in a report that does not name them'])

    def test_a_page_the_walk_noted_as_gone_is_a_loss(self):
        for kind in ('closed', 'crashed', 'another-document'):
            self.assertEqual(own_page.lost_part({**prediction(), 'left': [{'kind': kind, 'atMs': 5}]}), [f"the page went away before the walk's last Tab ({kind})"])
        self.assertEqual(own_page.lost_part({**prediction(), 'left': []}), [])
        twice = {**prediction(), 'left': [{'kind': 'another-document', 'atMs': 5}, {'kind': 'another-document', 'atMs': 9}]}
        self.assertEqual(len(own_page.lost_part(twice)), 1)

    def test_a_second_reading_of_the_lists_that_ended_with_the_page_closed_is_a_loss(self):
        self.assertEqual(own_page.lost_part(not_made('asked', 'the page was closed')), ['the second reading of its lists was not made: the page was closed'])
        for trigger, reason in (('asked', 'the page navigated'), ('asked', 'the walk reached its limit of 900 s'), ('dialog', 'the page was closed'), ('route', 'the page was closed')):
            self.assertEqual(own_page.lost_part(not_made(trigger, reason)), [], (trigger, reason))

    def test_the_answer_depends_on_the_prediction_alone(self):
        """Nothing the fleet read and no count of units the page was expected to have can be given to it."""
        for check in (own_page.lost_part, own_page.not_a_reading):
            self.assertEqual(list(inspect.signature(check).parameters), ['prediction'])

    def test_the_walks_note_is_put_on_the_prediction_from_the_tests_attachments(self):
        gone = spec(ONE, prediction(), test_left=[{'kind': 'closed', 'atMs': 1}])
        self.assertEqual(own_page.failures(report(gone)), {ONE: ["the page went away before the walk's last Tab (closed)"]})
        for read in (own_page.prediction_in(gone), measure.prediction_of({a['name']: a for a in gone['tests'][0]['results'][0]['attachments']})):
            self.assertEqual(read['left'], [{'kind': 'closed', 'atMs': 1}])

    def test_a_page_over_its_memory_limit_is_not_read_again_for_having_closed(self):
        over = {'test_left': [{'kind': 'closed', 'atMs': 1}], 'test_memory': {'overLimit': {'mb': 2304}}}
        self.assertEqual(own_page.failures(report(spec(ONE, prediction(), **over))), {})
        self.assertEqual(own_page.failures(report(spec(ONE, BAD, **over))), {ONE: own_page.contradicts(BAD)})
        within = spec(ONE, prediction(), test_left=over['test_left'], test_memory={'peakMb': 100})
        self.assertEqual(list(own_page.failures(report(within))), [ONE])

    def test_the_readings_of_the_generated_pages(self):
        read = {name: own_page.load(os.path.join(HERE, 'fixtures', 'a11-1153', f'{name}.json')) for name in
                ('goes-away', 'goes-away-once-first', 'goes-away-once-second', 'goes-away-in-the-walk', 'loses-one-tab', 'nothing-to-tab', 'address-as-typed', 'address-in-the-walk')}
        lost = {name for name, reading in read.items() if own_page.not_a_reading(reading)}
        self.assertEqual(lost, {'goes-away', 'goes-away-once-first', 'goes-away-in-the-walk', 'loses-one-tab'})
        self.assertEqual(own_page.lost_part(read['loses-one-tab']), ['1 Tab press was not heard'])
        walk = own_page.lost_part(read['goes-away-in-the-walk'])
        self.assertEqual(walk, [f"{own_page.lost_keys(read['goes-away-in-the-walk'])[0]} Tab presses were not heard", "the page went away before the walk's last Tab (another-document)"])

    def test_the_check_of_kept_reports_names_what_it_would_read_again(self):
        kept = report(spec(ONE, unnamed_keys(12)), spec(TWO, prediction(), test_left=[]))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'report.json'); own_page.write(path, kept)
            with contextlib.redirect_stdout(io.StringIO()) as out: own_page.main(['lost', path])
            self.assertEqual(os.listdir(d), ['report.json'])
        self.assertEqual(out.getvalue().splitlines(), [f'{path}:', '2 readings, 1 to be read again, 1 with lost keys judged by their count, 1 with no note of the page going away',
                                                       '  18654: 12 key presses were not heard, in a report that does not name them'])

    def test_a_page_whose_browser_did_not_start_is_read_again_and_not_valid_where_it_did_not_again(self):
        """The batch path's repeat (A11-1240): such a test leaves no prediction, and was passed over."""
        unstarted = {'title': f'keyboard walk of {ONE}', 'tests': [{'results': [{'status': 'failed', 'errors': [{'message': 'Error: browserType.launch: no executable'}]}]}]}
        self.assertEqual(own_page.failures(report(unstarted, spec(TWO, prediction()))), {ONE: ['its browser did not start']})
        for again, valid in ((spec(ONE, prediction()), True), (unstarted, False)):
            self.assertEqual([r['valid'] for r in own_page.repeats(report(unstarted), report(again))], [valid])

    def test_again_says_each_pages_port_and_why(self):
        with tempfile.TemporaryDirectory() as d:
            first, pages, out_file = (os.path.join(d, n) for n in ('report.json', 'pages.json', 'again.json'))
            own_page.write(first, report(spec(ONE, keys_lost(Tab=2)))); own_page.write(pages, [{'address': ONE}])
            with contextlib.redirect_stdout(io.StringIO()) as out: own_page.main(['again', first, pages, out_file])
        self.assertEqual(out.getvalue(), '18654: 2 Tab presses were not heard\n')

    def test_a_second_reading_that_lost_part_is_not_valid_and_is_named_with_why(self):
        lost = keys_lost(Tab=2)
        repeated = own_page.repeats(report(spec(ONE, lost)), report(spec(ONE, lost)))
        self.assertEqual([r['valid'] for r in repeated], [False])
        self.assertEqual(own_page.said(repeated), ['Readings repeated: 1 (18654)', 'Not read, by name: 18654', '  18654: 2 Tab presses were not heard'])
        recovered = own_page.repeats(report(spec(ONE, lost)), report(spec(ONE, prediction())))
        self.assertEqual([r['valid'] for r in recovered], [True])
        other = [{**row, 'address': TWO} for row in repeated]      # read again and lost again, beside the one its retake read well
        self.assertEqual(own_page.said(recovered + other), ['Readings repeated: 2 (18654, 18515)', 'Not read, by name: 18515', '  18515: 2 Tab presses were not heard',
                                                               'Read again, and then read:', '  18654: 2 Tab presses were not heard'])      # A11-1191: every page read again is said with why


class TheRepeatedReading(unittest.TestCase):
    def test_only_the_pages_that_contradict_themselves_are_read_again(self):
        pages = [{'address': ONE, 'number': 1}, {'address': TWO, 'number': 2}]
        for listed in (pages, {'sample': pages}):
            self.assertEqual(own_page.pages_to_repeat(report(spec(ONE, BAD), spec(TWO, GOOD)), listed), pages[:1])
        self.assertEqual(own_page.pages_to_repeat(report(spec(ONE, GOOD)), pages), [])

    def test_the_second_test_takes_the_place_of_the_first_whether_it_is_valid_or_not(self):
        for second, valid in ((GOOD, True), ({**BAD, 'sweeps': [{**BAD['sweeps'][0], 'nearlyEmpty': {'treeNodes': 9}}]}, False)):
            first, again = report(spec(ONE, BAD), spec(TWO, GOOD)), report(spec(ONE, second))
            joined, run = dl.merge_runs([first, again], [{'tests': 2, 'lostEvents': 1, 'unheardKeys': 0, 'nearlySilentTests': 1, 'browserNotReachedTests': 0, 'startedLateTests': 1, 'workers': [1]}, {'tests': 1, 'lostEvents': 2, 'unheardKeys': 3, 'nearlySilentTests': 1, 'browserNotReachedTests': 2, 'startedLateTests': 2, 'workers': [2]}])
            self.assertEqual((run['nearlySilentTests'], run['browserNotReachedTests'], run['startedLateTests']), (2, 2, 3))
            self.assertEqual([(a, own_page.prediction_in(s)) for a, s in own_page.specs(joined)], [(TWO, GOOD), (ONE, second)])
            self.assertEqual((run['tests'], run['lostEvents'], run['unheardKeys'], run['workers']), (3, 3, 3, [1, 2]))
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
