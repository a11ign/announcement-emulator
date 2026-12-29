"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)"""
import contextlib, io, json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import compare_sources as cs
import round as rnd

TFL = 'https://tfl.gov.uk/plan-a-journey/'
GOV = 'https://design-system.service.gov.uk/components/tabs/'
LEFT_OPEN_PAGE = 'https://www.nationalarchives.gov.uk/'
DISCLOSURE = 'Menu, button, expanded'
LEFT_OPEN_REASON = f"the fleet's form-field sweep left 1 disclosure(s) not shown closed: {DISCLOSURE}"


def row(address, channel, i, expected, predicted, kind='fleet-vs-passive', shape=('NAME', 'ROLE'), klass=None):
    ok = expected == predicted
    return {'address': address, 'kind': kind, 'stable': True, 'channel': channel, 'i': i, 'expected': expected, 'predicted': predicted, 'ok': ok, 'shape': list(shape),
            'class': 'agree' if ok else klass or ('no counterpart' if predicted is None else 'unexplained')}


NO_BANNER = {'fleet': [{'state': 'none', 'how': 'speech', 'evidence': ''}], 'passive': [{'state': 'none', 'how': 'tree', 'evidence': ''}]}


def agreement(rows, pages=(GOV,), statuses=None):
    return {'status': {**{a: {'status': 'comparable', 'unstable': [], 'bannerState': NO_BANNER} for a in pages}, **(statuses or {})}, 'rows': rows}


def reading(rows, pages=(GOV,)): return cs.Reading('r', agreement(rows, pages))


def write(root, name, rows, pages=(GOV,), statuses=None):
    os.makedirs(root + '/' + name, exist_ok=True)
    with open(f'{root}/{name}/agreement.json', 'w') as f: json.dump(agreement(rows, pages, statuses), f)
    with open(f'{root}/{name}/agreement.txt', 'w') as f: f.write('all channels: 1 of 2 units agreed = 50.0%\n')


class Interval(unittest.TestCase):
    def test_the_upper_bound_of_the_wilson_interval(self):
        self.assertAlmostEqual(rnd.wilson_upper(50, 100), 0.5962, places=3)
        self.assertAlmostEqual(rnd.wilson_upper(0, 3), 0.5615, places=3)
        self.assertEqual(rnd.wilson_upper(10, 10), 1.0)
        self.assertEqual(rnd.wilson_upper(0, 0), 1.0)

    def test_a_shape_is_low_confidence_when_the_interval_is_below_the_overall_rate_and_a_miss_is_the_middlewares(self):
        self.assertTrue(rnd.low_confidence(40, 80, 0.8, ['emulator'] * 40))

    def test_a_weak_shape_whose_misses_are_all_the_oracles_is_not_low_confidence(self):
        for cause in rnd.ORACLE_CAUSES: self.assertFalse(rnd.low_confidence(40, 80, 0.8, [cause] * 40), cause)

    def test_one_miss_of_the_middlewares_among_the_oracles_is_enough(self):
        self.assertTrue(rnd.low_confidence(40, 80, 0.8, ['page moved'] * 39 + ['unexplained']))

    def test_a_shape_with_few_units_has_a_wide_interval_and_is_not_flagged_on_noise(self):
        self.assertFalse(rnd.low_confidence(3, 4, 0.8, ['emulator']))      # 75%, below 80%, but the interval reaches 99%
        self.assertTrue(rnd.low_confidence(30, 40, 0.9, ['emulator'] * 10))

    def test_a_shape_that_agrees_as_much_as_the_whole_is_not_flagged_even_with_misses(self):
        self.assertFalse(rnd.low_confidence(790, 1000, 0.78, ['emulator'] * 210))

    def test_a_shape_with_no_miss_is_not_flagged(self):
        self.assertFalse(rnd.low_confidence(0, 0, 0.8, []))
        self.assertFalse(rnd.low_confidence(90, 90, 0.99, []))


class Printed(unittest.TestCase):
    def test_the_rate_is_the_one_agreement_txt_prints(self):
        self.assertEqual(rnd.printed(871, 1072), 0.812)      # 81.25% prints 81.2%
        self.assertEqual(rnd.printed(1022, 1072), 0.953)
        self.assertEqual(rnd.printed(1, 1), 1.0)


class Blocked(unittest.TestCase):
    def report(self, *statuses):
        return {'suites': [{'suites': [], 'specs': [{'title': f'keyboard walk of {a}', 'tests': [{'results': [{'status': s}]}]} for a, s in statuses]}]}

    def test_a_corpus_test_that_did_not_finish_is_listed_and_one_that_passed_is_not(self):
        r = self.report((GOV, 'passed'), (TFL, 'timedOut'))
        self.assertEqual(rnd.unfinished(r), [TFL])
        self.assertEqual(rnd.unfinished(self.report((GOV, 'passed'))), [])
        self.assertEqual(rnd.unfinished(self.report((GOV, 'failed'))), [GOV])

    def test_the_last_attempt_of_a_test_decides(self):
        r = {'suites': [{'specs': [{'title': f'keyboard walk of {TFL}', 'tests': [{'results': [{'status': 'timedOut'}, {'status': 'passed'}]}]}]}]}
        self.assertEqual(rnd.unfinished(r), [])

    def test_a_test_that_never_started_did_not_finish(self):
        r = {'suites': [{'specs': [{'title': f'keyboard walk of {TFL}', 'tests': [{'results': []}]}]}]}
        self.assertEqual(rnd.unfinished(r), [TFL])

    def test_other_tests_are_not_the_corpus(self):
        r = {'suites': [{'specs': [{'title': 'a fixture', 'tests': [{'results': [{'status': 'failed'}]}]}]}]}
        self.assertEqual(rnd.unfinished(r), [])


class Retag(unittest.TestCase):
    def miss(self, **kw): return {'address': TFL, 'channel': 'typed', 'i': 0, 'expected': '1', 'predicted': None, 'cause': 'no counterpart', 'reason': '', 'shape': ['NAME'], **kw}

    def test_nothing_typed_by_a_test_that_did_not_finish_is_test_blocked(self):
        m = rnd.retag(self.miss(), 'devtools-linux', {TFL})
        self.assertEqual(m['cause'], 'test blocked')
        self.assertIn('did not finish', m['reason'])

    def test_it_applies_to_the_field_channel_too(self):
        self.assertEqual(rnd.retag(self.miss(channel='field'), 'ext-linux', {TFL})['cause'], 'test blocked')

    def test_a_page_whose_test_finished_keeps_its_cause(self):
        self.assertEqual(rnd.retag(self.miss(), 'devtools-linux', set())['cause'], 'no counterpart')
        self.assertEqual(rnd.retag(self.miss(address=GOV), 'devtools-linux', {TFL})['cause'], 'no counterpart')

    def test_a_stop_of_a_page_whose_test_did_not_finish_keeps_its_cause(self):
        self.assertEqual(rnd.retag(self.miss(channel='stops'), 'devtools-linux', {TFL})['cause'], 'no counterpart')

    def test_a_typed_unit_with_a_prediction_keeps_its_cause(self):
        self.assertEqual(rnd.retag(self.miss(predicted='2', cause='unexplained'), 'devtools-linux', {TFL})['cause'], 'unexplained')

    def test_the_extensions_frame_that_only_devtools_has_is_an_offscreen_frame(self):
        m = self.miss(channel='frames', address=GOV, predicted='x', cause='tree: node', reason='DevTools agrees')
        self.assertEqual(rnd.retag(m, 'ext-linux', set())['cause'], 'offscreen frame')
        self.assertEqual(rnd.retag(m, 'devtools-linux', set())['cause'], 'tree: node')
        self.assertEqual(rnd.retag({**m, 'channel': 'links'}, 'ext-linux', set())['cause'], 'tree: node')

    def test_both_new_causes_are_in_the_closed_list_and_an_invented_one_is_not(self):
        for c in ('test blocked', 'offscreen frame', 'chromium build', 'one reading', 'page moved', 'conversion: name', 'macos: state'): self.assertTrue(rnd.is_closed(c), c)
        self.assertNotIn('one reading', rnd.ORACLE_CAUSES)      # it may be the middleware's own fault (A11-875)
        for c in ('bad luck', 'conversion', 'oracle'): self.assertFalse(rnd.is_closed(c), c)


class Rates(unittest.TestCase):
    def rows(self):
        main = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'b'), row(GOV, 'headings', 0, 'h 1', 'h 2', shape=('NAME', 'ROLE', 'LEVEL')), row(GOV, 'headings', 1, 'h 3', 'h 3', shape=('NAME', 'ROLE', 'LEVEL'))]
        fleet = [row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(GOV, 'stops', 1, 'b', 'x', 'fleet-vs-fleet'), row(GOV, 'headings', 0, 'h 1', 'h 1', 'fleet-vs-fleet', ('NAME', 'ROLE', 'LEVEL')),
                 row(GOV, 'headings', 1, 'h 3', 'h 3', 'fleet-vs-fleet', ('NAME', 'ROLE', 'LEVEL'))]
        return main + fleet

    def test_the_figure_the_ceiling_and_each_shape_are_counted_from_the_same_units(self):
        rd = reading(self.rows())
        misses = [{'shape': ['NAME', 'ROLE', 'LEVEL'], 'cause': 'emulator'}]
        r = rnd.rates_of(rd, misses, True)
        self.assertEqual((r['headline'], r['ceiling'], r['pages'], r['heldOut']), ({'agreed': 3, 'units': 4}, {'agreed': 3, 'units': 4}, 1, True))
        self.assertEqual(r['shapes']['NAME + ROLE'], {'agreed': 2, 'units': 2, 'ceiling': {'agreed': 1, 'units': 2}, 'misses': {}, 'lowConfidence': False})
        self.assertEqual(r['shapes']['NAME + ROLE + LEVEL']['misses'], {'emulator': 1})
        self.assertEqual(sum(s['units'] for s in r['shapes'].values()), r['headline']['units'])
        self.assertEqual(sum(s['agreed'] for s in r['shapes'].values()), r['headline']['agreed'])
        self.assertEqual(r['byChannel']['stops'], {'agreed': 2, 'units': 2, 'ceiling': {'agreed': 1, 'units': 2}})
        self.assertEqual(r['causes'], {'emulator': 1})

    def test_the_figure_is_given_with_and_without_the_pages_whose_second_run_recorded_nothing(self):
        other = 'https://example.test/other'
        unread = {'fleet': [{'state': 'none', 'how': 'speech', 'evidence': ''}], 'passive': [{'state': 'none', 'how': 'tree', 'evidence': ''}, {'state': None, 'how': 'tree', 'evidence': ''}]}
        rows = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'b'), row(other, 'stops', 0, 'c', 'x'), row(other, 'stops', 1, 'd', 'd')]
        rd = cs.Reading('r', agreement(rows, (GOV, other), {other: {'status': 'comparable', 'unstable': [], 'bannerState': unread}}))
        r = rnd.rates_of(rd, [], True)
        self.assertEqual(r['headline'], {'agreed': 3, 'units': 4})
        self.assertEqual(r['secondRunUnread'], {'pages': [other], 'headlineWithout': {'agreed': 2, 'units': 2}})
        self.assertIn('with them left out: 2 of 2 = 100.0%', rnd.render_reading('x', r, None))
        self.assertEqual(rnd.rates_of(reading(self.rows()), [], True)['secondRunUnread'], {'pages': [], 'headlineWithout': {'agreed': 3, 'units': 4}})

    def test_the_shapes_are_in_the_order_of_their_units(self):
        r = rnd.rates_of(reading(self.rows() + [row(GOV, 'links', i, 'l', 'l', shape=('NAME', 'ROLE', 'STATE')) for i in range(5)]), [], False)
        self.assertEqual(next(iter(r['shapes'])), 'NAME + ROLE + STATE')
        self.assertFalse(r['heldOut'])

    def test_the_list_entry_is_what_the_report_reads(self):
        r = rnd.rates_of(reading(self.rows()), [{'shape': ['NAME', 'ROLE', 'LEVEL'], 'cause': 'emulator'}], True)
        e = rnd.list_entry(r, '2026-10-26', 'middleware/results/agreement-round-1/held-out/156.0.8078.4/extension-linux/')
        self.assertEqual((e['agreement'], e['units'], e['date']), (0.75, 4, '2026-10-26'))
        self.assertEqual(e['population'], {'pages': 1, 'heldOut': True, 'units': 4})
        self.assertEqual(e['ceiling'], {'agreement': 0.75, 'units': 4})
        self.assertEqual(e['shapes']['NAME + ROLE'], {'agreement': 1.0, 'units': 2, 'lowConfidence': False})
        self.assertEqual(set(e['shapes']), {'NAME + ROLE', 'NAME + ROLE + LEVEL'})


def figure_of(n, key='extension-linux', agreement=0.8, build='156.0.8078.4'):
    return {'agreement': agreement, 'units': 10 * n, 'date': 'd', 'figure': f'middleware/results/agreement-round-{n}/held-out/{build}/{key}/'}


class List(unittest.TestCase):
    def listing(self):
        return {'builds': [{'chromium': '156.0.8078.4', 'playwright': ['1.64.1'], 'measured': {'extension-linux': figure_of(1), 'devtools-macos': figure_of(1, 'devtools-macos', 0.7)}},
                           {'chromium': '153.0.8010.12', 'playwright': ['1.63.0'], 'measured': {'extension-linux': figure_of(1, build='153.0.8010.12', agreement=0.6)}}]}

    def test_a_measured_reading_is_replaced_and_every_other_is_left(self):
        out = rnd.fill_list(self.listing(), {'156.0.8078.4': {'extension-linux': figure_of(2, agreement=0.9)}})
        b156, b153 = out['builds']
        self.assertEqual(b156['measured']['extension-linux'], figure_of(2, agreement=0.9))
        self.assertEqual(b156['measured']['devtools-macos'], figure_of(1, 'devtools-macos', 0.7))
        self.assertEqual(b153, self.listing()['builds'][1])
        self.assertEqual(b156['playwright'], ['1.64.1'])

    def test_a_replaced_figure_moves_into_earlier_under_its_own_round_and_none_is_dropped(self):
        # A11-612: round three measures the builds round two did, and round two's figures stay as the record
        once = rnd.fill_list(self.listing(), {'156.0.8078.4': {'extension-linux': figure_of(2, agreement=0.9), 'devtools-macos': figure_of(2, 'devtools-macos', 0.95)}})
        self.assertEqual(once['builds'][0]['earlier'], [{'round': 1, 'measured': {'devtools-macos': figure_of(1, 'devtools-macos', 0.7), 'extension-linux': figure_of(1)}}])
        twice = rnd.fill_list(once, {'156.0.8078.4': {'extension-linux': figure_of(3, agreement=0.99)}})
        b = twice['builds'][0]
        self.assertEqual([(e['round'], sorted(e['measured'])) for e in b['earlier']], [(2, ['extension-linux']), (1, ['devtools-macos', 'extension-linux'])])
        self.assertEqual(b['earlier'][0]['measured']['extension-linux'], figure_of(2, agreement=0.9))
        self.assertEqual(b['measured']['extension-linux'], figure_of(3, agreement=0.99))
        self.assertEqual(b['measured']['devtools-macos'], figure_of(2, 'devtools-macos', 0.95))      # not measured again: left as it is, and not moved
        every = [f for e in b['earlier'] for f in e['measured'].values()] + list(b['measured'].values())
        self.assertEqual(len(every), 5)      # the five figures the three fills brought in and replaced
        self.assertNotIn('earlier', twice['builds'][1])

    def test_the_production_exams_figure_replaces_a_rounds_and_a_round_five_keeps_it_in_the_record(self):
        exam = {**figure_of(1, agreement=0.91), 'figure': 'middleware/results/production-exam/held-out/156.0.8078.4/extension-linux/'}
        once = rnd.fill_list(self.listing(), {'156.0.8078.4': {'extension-linux': exam}})
        twice = rnd.fill_list(once, {'156.0.8078.4': {'extension-linux': figure_of(5, agreement=0.99)}})
        self.assertEqual([e['round'] for e in once['builds'][0]['earlier']], [1])
        self.assertEqual([e['round'] for e in twice['builds'][0]['earlier']], [4.5, 1])
        self.assertEqual(twice['builds'][0]['earlier'][0]['measured']['extension-linux'], exam)

    def test_the_second_production_exam_is_round_four_point_six_and_the_first_stays_in_the_record(self):
        first = {**figure_of(1, agreement=0.91), 'figure': 'middleware/results/production-exam/held-out/156.0.8078.4/extension-linux/'}
        second = {**figure_of(1, agreement=0.92), 'figure': 'middleware/results/production-exam-2/held-out/156.0.8078.4/extension-linux/'}
        self.assertEqual(rnd.round_of(second), 4.6)
        once = rnd.fill_list(self.listing(), {'156.0.8078.4': {'extension-linux': first}})
        twice = rnd.fill_list(once, {'156.0.8078.4': {'extension-linux': second}})
        self.assertEqual([e['round'] for e in twice['builds'][0]['earlier']], [4.5, 1])
        self.assertEqual(twice['builds'][0]['earlier'][0]['measured']['extension-linux'], first)

    def test_a_figure_of_the_same_round_filled_again_is_replaced_and_not_kept_as_an_earlier_round(self):
        out = rnd.fill_list(self.listing(), {'156.0.8078.4': {'extension-linux': figure_of(1, agreement=0.85)}})
        self.assertEqual(out['builds'][0]['measured']['extension-linux']['agreement'], 0.85)
        self.assertNotIn('earlier', out['builds'][0])

    def test_a_replaced_figure_that_names_no_round_is_refused_and_not_dropped(self):
        listing = self.listing()
        listing['builds'][0]['measured']['extension-linux']['figure'] = 'old'
        with self.assertRaisesRegex(ValueError, 'names no agreement-round'): rnd.fill_list(listing, {'156.0.8078.4': {'extension-linux': figure_of(2)}})

    def test_a_figure_of_an_older_round_does_not_replace_a_newer_one(self):
        listing = self.listing()
        listing['builds'][0]['measured']['extension-linux'] = figure_of(3)
        with self.assertRaisesRegex(ValueError, r"\['extension-linux'\] would be replaced by a figure of an older round"): rnd.fill_list(listing, {'156.0.8078.4': {'extension-linux': figure_of(2)}})

    def test_a_reading_that_replaces_nothing_adds_no_record(self):
        out = rnd.fill_list(self.listing(), {'156.0.8078.4': {'devtools-linux': figure_of(2, 'devtools-linux')}})
        self.assertNotIn('earlier', out['builds'][0])

    def test_a_build_the_list_does_not_name_is_refused(self):
        with self.assertRaises(ValueError): rnd.fill_list(self.listing(), {'150.0.0.1': {}})

    def test_the_input_is_not_changed(self):
        before = self.listing()
        rnd.fill_list(before, {'156.0.8078.4': {'extension-linux': figure_of(2)}})
        self.assertEqual(before, self.listing())


class Refusals(unittest.TestCase):
    """A round that is missing something it needs is refused, and the list is left as it was."""

    def test_a_figure_with_no_ceiling_is_refused_and_does_not_divide_by_zero(self):
        r = rnd.rates_of(reading([row(GOV, 'stops', 0, 'a', 'a')]), [], True)
        self.assertEqual(r['ceiling']['units'], 0)
        with self.assertRaises(ValueError): rnd.list_entry(r, '2026-10-26', 'x')

    def test_a_unit_whose_words_have_no_shape_is_not_a_shape_of_the_list(self):
        rows = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(GOV, 'stops', 1, ',', ',', shape=()), row(GOV, 'stops', 1, ',', ',', 'fleet-vs-fleet', shape=())]
        e = rnd.list_entry(rnd.rates_of(reading(rows), [], True), '2026-10-26', 'x')
        self.assertEqual(list(e['shapes']), ['NAME + ROLE'])

    def test_a_refused_list_is_not_truncated(self):
        with tempfile.TemporaryDirectory() as root:
            listing = root + '/list.json'
            text = json.dumps({'builds': [{'chromium': '156.0.8078.4', 'playwright': ['1.64.1'], 'measured': {}}]})
            with open(listing, 'w') as f: f.write(text)
            rates = rnd.rates_of(reading([row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet')]), [], True)
            with self.assertRaises(ValueError): rnd.update_list(listing, {'held-out': {'150.0.0.1': {'extension-linux': rates}}}, {'150.0.0.1': '2026-10-26'})
            with open(listing) as f: self.assertEqual(f.read(), text)

    def test_a_reading_without_its_blocked_file_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(root + '/b/ext-linux')
            with self.assertRaises(FileNotFoundError): rnd.read_blocked(root, 'b', 'ext-linux')

    def test_a_reading_without_its_second_reading_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ('ext-linux', 'devtools-linux'): write(root + '/held-out/156.0.8078.4', name, [row(GOV, 'stops', 0, 'a', 'a')])
            with self.assertRaises(ValueError): rnd.attribute_set(root + '/held-out')

    def test_a_ceiling_over_other_units_than_the_figure_is_said_in_the_text(self):
        r = rnd.rates_of(reading([row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'b'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet')]), [], True)
        self.assertIn('NOTE the ceiling is over 1 units and the figure over 2', rnd.render_reading('extension-linux', r, None))


class PageState(unittest.TestCase):
    """What `measure.py` kept under the kind `page-state` is not in the figure, and what differs there is a miss of `page state`, never of the emulator: a whole page whose two sides had the cookie banner in
    different states (A11-583), and only the Tab stops of a page whose fleet walk started with disclosures left open (A11-595)."""

    def build(self, root, state=True):
        d = f'{root}/held-out/156.0.8078.4'
        kept = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'c', klass='unexplained'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(GOV, 'stops', 1, 'b', 'b', 'fleet-vs-fleet')]
        aside = [row(TFL, 'stops', 0, 'd', 'Accept cookies, button', 'page-state'), row(TFL, 'stops', 1, 'e', 'e', 'page-state')]
        for name in ('ext-linux', 'devtools-linux'):
            for directory in (name, name + '-second'):
                write(d, directory, kept + aside, pages=(GOV, TFL))
                path = f'{d}/{directory}/agreement.json'
                with open(path) as f: agreement_ = json.load(f)
                agreement_['status'][TFL] = {'status': 'other page state', 'unstable': [], 'reason': 'the banner was dismissed for the fleet and open for the passive browser', **({'bannerState': NO_BANNER} if state else {})}
                with open(path, 'w') as f: json.dump(agreement_, f)
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump([], f)

    def test_the_units_are_out_of_the_figure_and_the_ones_that_differ_are_page_state_misses(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            text, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual(r['headline'], {'agreed': 1, 'units': 2})
            self.assertEqual(r['pages'], 1)
            self.assertEqual(r['otherPageState'], {'units': 2, 'pages': 1})
            self.assertEqual(r['causes'], {'emulator': 1, 'page state': 1})
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/misses.json') as f: misses = json.load(f)['misses']
            aside = [m for m in misses if m['address'] == TFL]
            self.assertEqual([(m['cause'], m['reason'], m['expected']) for m in aside], [('page state', 'the banner was dismissed for the fleet and open for the passive browser', 'd')])
            self.assertIn('not in the figure: 2 units of 1 pages in another page state (a cookie banner open on one side only, disclosures the fleet\'s sweep left open, or a load that did not end)', text)

    def build_left_open(self, root):
        d = f'{root}/held-out/156.0.8078.4'
        kept = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'c', klass='unexplained'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(GOV, 'stops', 1, 'b', 'b', 'fleet-vs-fleet'),
                row(LEFT_OPEN_PAGE, 'headings', 0, 'h', 'h'), row(LEFT_OPEN_PAGE, 'headings', 0, 'h', 'h', 'fleet-vs-fleet')]
        aside = [row(LEFT_OPEN_PAGE, 'stops', 0, 'f', 'g', 'page-state'), row(LEFT_OPEN_PAGE, 'stops', 1, 'i', 'i', 'page-state')]
        left_open = {'status': 'comparable', 'unstable': [], 'bannerState': NO_BANNER, 'leftOpen': {'fleet': [[DISCLOSURE], [DISCLOSURE]]}, 'setAside': ['stops', 'field', 'typed', 'formFields', 'graphics', 'links', 'lists', 'frames'], 'reason': LEFT_OPEN_REASON}
        for name in ('ext-linux', 'devtools-linux'):
            for directory in (name, name + '-second'): write(d, directory, kept + aside, pages=(GOV, LEFT_OPEN_PAGE), statuses={LEFT_OPEN_PAGE: left_open})
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump([], f)

    def test_a_walk_left_open_keeps_the_pages_headings_in_the_figure(self):
        with tempfile.TemporaryDirectory() as root:
            self.build_left_open(root + '/work')
            text, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual(r['otherPageState'], {'units': 2, 'pages': 1})
            self.assertEqual(r['headline'], {'agreed': 2, 'units': 3})
            self.assertEqual(r['pages'], 2)
            self.assertEqual(r['causes'], {'emulator': 1, 'page state': 1})
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/misses.json') as f: misses = json.load(f)['misses']
            aside = [m for m in misses if m['address'] == LEFT_OPEN_PAGE]
            self.assertEqual([(m['cause'], m['reason'], m['expected']) for m in aside], [('page state', LEFT_OPEN_REASON, 'f')])
            self.assertIn('not in the figure: 2 units of 1 pages in another page state (a cookie banner open on one side only, disclosures the fleet\'s sweep left open, or a load that did not end); the ones that differ are the `page state` misses', text)

    def test_a_page_that_records_no_banner_state_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', state=False)
            with self.assertRaisesRegex(ValueError, 'records no banner state'): rnd.report(root + '/work', root + '/out')

    def test_page_state_is_in_the_closed_list_and_is_the_oracles_side(self):
        self.assertTrue(rnd.is_closed('page state'))
        self.assertIn('page state', rnd.ORACLE_CAUSES)
        self.assertFalse(rnd.low_confidence(40, 80, 0.8, ['page state'] * 40))


class Previous(unittest.TestCase):
    def test_the_headline_and_the_shapes_are_read_from_a_committed_figure(self):
        path = os.path.join(HERE, '..', 'results', 'playwright-versions', '156.0.8078.4', 'extension-linux', 'agreement.txt')
        with open(path) as f: agreed, units, shapes = rnd.parse_figure(f.read())
        self.assertEqual((agreed, units), (871, 1072))
        self.assertEqual(shapes['NAME + ROLE'], (265, 275))
        self.assertEqual(shapes['NAME + ROLE + STATE + STATE + POSITION'], (3, 35))
        self.assertEqual(len(shapes), 10)

    def test_the_movement_is_up_down_or_within_the_run_to_run_band(self):
        self.assertEqual(rnd.movement((800, 1000), (810, 1000)), 'up')
        self.assertEqual(rnd.movement((800, 1000), (790, 1000)), 'down')
        self.assertEqual(rnd.movement((800, 1000), (806, 1000)), 'within')      # exactly 0.6 points
        self.assertEqual(rnd.movement((800, 1000), (807, 1000)), 'up')
        self.assertEqual(rnd.movement((0, 0), (1, 1)), 'not compared')


class PressedOpen(unittest.TestCase):
    """A11-620 (the owner's decision, with its conditions): the lists a press set aside are counted for each reading, the figure is given with and without them, and the page stays a compared page."""
    PAGE = 'https://www.epa.gov/'
    LISTS = ['formFields', 'graphics', 'links', 'lists', 'frames']
    PRESSED = {'status': 'comparable', 'unstable': [], 'bannerState': NO_BANNER, 'leftOpen': {'fleet': [None, None]}, 'pressedOpen': {'fleet': [['About EPA, button, expanded'], None]}, 'setAside': LISTS,
               'reason': "the fleet's form-field sweep pressed 1 disclosure(s) open before it read its lists: About EPA, button, expanded"}

    def rows(self):
        kept = [row(self.PAGE, 'stops', 0, 'a', 'a'), row(self.PAGE, 'stops', 1, 'b', 'c', klass='unexplained'), row(self.PAGE, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(self.PAGE, 'stops', 1, 'b', 'b', 'fleet-vs-fleet')]
        aside = [row(self.PAGE, 'links', 0, 'x', 'x', 'page-state'), row(self.PAGE, 'links', 1, 'y', None, 'page-state', klass='no counterpart'), row(self.PAGE, 'graphics', 0, 'g', 'g', 'page-state')]
        return kept + aside

    def build(self, root):
        d = f'{root}/held-out/156.0.8078.4'
        for name in ('ext-linux', 'devtools-linux'):
            for directory in (name, name + '-second'): write(d, directory, self.rows(), pages=(self.PAGE,), statuses={self.PAGE: self.PRESSED})
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump([], f)

    def test_the_rates_count_the_units_set_aside_and_say_the_figure_with_them(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            _, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual(r['headline'], {'agreed': 1, 'units': 2})
            self.assertEqual(r['pressedOpen'], {'units': 3, 'agreed': 2, 'pages': 1})
            self.assertEqual(r['headlineWithPressedOpen'], {'agreed': 3, 'units': 5})

    def test_the_page_stays_a_compared_page(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            _, all_rates = rnd.report(root + '/work', root + '/out')
            self.assertEqual(all_rates['held-out']['156.0.8078.4']['extension-linux']['pages'], 1)

    def test_the_text_gives_both_figures(self):
        r = rnd.rates_of(reading([x for x in self.rows() if x['kind'] != 'page-state'], pages=(self.PAGE,)), [], True, pressed_open={'units': 3, 'agreed': 2, 'pages': 1})
        self.assertIn('of them 3 units of 1 pages are lists the fleet\'s probe pressed a control open before it read (the pages stay compared); with them counted: 3 of 5 = 60.0%', rnd.render_reading('x', r, None))
        self.assertIn('x: 1 of 2 units = 50.0%', rnd.render_reading('x', r, None))

    def test_a_reading_with_none_is_the_same_figure_twice_and_says_nothing(self):
        r = rnd.rates_of(reading(self.rows()[:4], pages=(self.PAGE,)), [], True)
        self.assertEqual((r['pressedOpen'], r['headlineWithPressedOpen']), ({'units': 0, 'agreed': 0, 'pages': 0}, r['headline']))
        self.assertNotIn('pressed a control open', rnd.render_reading('x', r, None))

    def test_the_movement_against_the_previous_figure_counts_the_lists_a_press_set_aside_as_that_figure_did(self):
        r = rnd.rates_of(reading([x for x in self.rows() if x['kind'] != 'page-state'], pages=(self.PAGE,)), [], True, pressed_open={'units': 3, 'agreed': 2, 'pages': 1})
        text = rnd.render_reading('x', r, {'headline': (3, 5), 'shapes': {'NAME + ROLE': (1, 2)}})
        self.assertIn('against the previous figure (3 of 5 = 60.0%), counting the units the fleet disagrees on in both and the lists a press set aside: +0.0 points', text)
        self.assertNotIn('   previous ', text)      # the shapes are counted without them, so there is no like-for-like previous rate where there are some

    def test_the_aside_misses_are_page_state_and_not_a_miss_of_the_figure(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            rnd.report(root + '/work', root + '/out')
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/misses.json') as f: misses = json.load(f)['misses']
            self.assertEqual([(m['cause'], m['channel']) for m in misses if m['cause'] == 'page state'], [('page state', 'links')])


class FleetDiffers(unittest.TestCase):
    """A11-621: the units `measure.py` kept under `fleet-differs` are in no figure and no miss class, are counted in `rates.json`, and the text gives the figure with them beside the one without."""
    DIFFER = {'units': 2, 'agreed': 1, 'pages': 1}

    def rows(self):
        kept = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'c', klass='unexplained'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(GOV, 'stops', 1, 'b', 'b', 'fleet-vs-fleet')]
        moved = [row(GOV, 'links', 0, 'x', 'x', 'fleet-differs'), row(GOV, 'links', 1, 'y', None, 'fleet-differs'), row(GOV, 'links', 0, 'x', 'x', 'fleet-vs-fleet'), row(GOV, 'links', 1, 'y', 'z', 'fleet-vs-fleet')]
        return kept + moved

    def build(self, root):
        d = f'{root}/held-out/156.0.8078.4'
        for name in ('ext-linux', 'devtools-linux'):
            for directory in (name, name + '-second'): write(d, directory, self.rows())
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump([], f)

    def test_the_rates_say_the_figure_without_them_and_the_figure_with_them(self):
        r = rnd.rates_of(reading([r for r in self.rows() if r['kind'] != 'fleet-differs']), [], True, fleet_differs=self.DIFFER)
        self.assertEqual((r['headline'], r['fleetDiffers'], r['headlineWithFleetDiffers']), ({'agreed': 1, 'units': 2}, self.DIFFER, {'agreed': 2, 'units': 4}))
        self.assertEqual(r['ceiling'], {'agreed': 3, 'units': 4})      # the fleet against itself is over every unit, and says how far the page moved

    def test_a_figure_with_none_of_them_is_the_same_figure_twice(self):
        r = rnd.rates_of(reading(self.rows()[:4]), [], True)
        self.assertEqual((r['fleetDiffers'], r['headlineWithFleetDiffers']), ({'units': 0, 'agreed': 0, 'pages': 0}, r['headline']))

    def test_the_text_gives_both_figures(self):
        r = rnd.rates_of(reading([r for r in self.rows() if r['kind'] != 'fleet-differs']), [], True, fleet_differs=self.DIFFER)
        self.assertIn("not in the figure: 2 units of 1 pages that the fleet's two captures disagree on (`fleet-differs`, the page's own state and no miss); with them counted: 2 of 4 = 50.0%", rnd.render_reading('x', r, None))
        self.assertIn('x: 1 of 2 units = 50.0%', rnd.render_reading('x', r, None))

    def test_the_ceiling_is_over_every_unit_so_the_units_set_aside_are_not_a_page_without_a_second_capture(self):
        r = rnd.rates_of(reading(self.rows()), [], True, fleet_differs=self.DIFFER)      # a figure of 2 units, and 2 more that the fleet disagrees on
        r['ceiling'] = {'agreed': 3, 'units': r['headline']['units'] + self.DIFFER['units']}      # the ceiling is over all 4
        self.assertNotIn('NOTE the ceiling', rnd.render_reading('x', r, None))
        r['ceiling']['units'] += 1      # a unit of the ceiling that is neither: a page whose second capture is missing counts in the figure and not in the ceiling, or the other way
        self.assertIn(f"NOTE the ceiling is over {r['ceiling']['units']} units and the figure over {r['headlineWithFleetDiffers']['units']}: a page lacks a second fleet capture, or a probe of ours failed in it", rnd.render_reading('x', r, None))

    def test_the_previous_figure_is_read_from_the_line_without_them_and_not_the_line_with_them(self):
        text = "all channels: 2202 of 3435 units agreed = 64.1%\nwith the 410 units the fleet's two captures disagree on counted too (fleet-differs, in no figure): 2210 of 3845 units agreed = 57.5%\n"
        self.assertEqual(rnd.parse_figure(text)[:2], (2202, 3435))

    def previous(self, root, text):
        os.makedirs(root + '/156/devtools-linux')
        with open(root + '/156/devtools-linux/agreement.txt', 'w') as f: f.write(text)
        return rnd.previous_of(root, '156', 'devtools-linux')

    def test_the_previous_figure_counts_every_unit_so_the_movement_is_the_predictions_and_not_the_rules(self):
        shapes = 'agreement by shape\n    1 / 5    20.0% |    5 / 5   100.0% |    5 / 5   100.0%  NAME + ROLE\n'
        with tempfile.TemporaryDirectory() as root:
            before_the_rule = self.previous(root + '/a', 'all channels: 2210 of 3845 units agreed = 57.5%\n' + shapes)
            after = self.previous(root + '/b', "all channels: 2202 of 3435 units agreed = 64.1%\nwith the 410 units the fleet's two captures disagree on counted too (fleet-differs, in no figure): 2210 of 3845 units agreed = 57.5%\n" + shapes)
        self.assertEqual((before_the_rule['headline'], after['headline']), ((2210, 3845), (2210, 3845)))
        r = rnd.rates_of(reading([r for r in self.rows() if r['kind'] != 'fleet-differs']), [], False, fleet_differs=self.DIFFER)      # 1 of 2 without them, 2 of 4 with
        text = rnd.render_reading('x', r, {'headline': (2, 4), 'shapes': {'NAME + ROLE': (1, 5)}})
        self.assertIn('against the previous figure (2 of 4 = 50.0%), counting the units the fleet disagrees on in both: +0.0 points, within', text)
        self.assertNotIn('previous 20.0%', text)      # the shapes are counted without them: no like-for-like previous rate
        none = rnd.rates_of(reading(self.rows()[:4]), [], False)
        self.assertIn('previous 20.0%', rnd.render_reading('x', none, {'headline': (2, 4), 'shapes': {'NAME + ROLE': (1, 5)}}))

    def test_a_rates_file_made_before_the_rule_is_still_rendered(self):
        r = rnd.rates_of(reading(self.rows()[:4]), [], True)
        old = {k: v for k, v in r.items() if k not in ('fleetDiffers', 'headlineWithFleetDiffers')}
        self.assertNotIn('fleet-differs', rnd.render_reading('x', old, None))

    def test_report_leaves_them_out_of_the_figure_and_of_every_miss_class_and_counts_them(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            text, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual((r['headline'], r['fleetDiffers'], r['headlineWithFleetDiffers']), ({'agreed': 1, 'units': 2}, self.DIFFER, {'agreed': 2, 'units': 4}))
            self.assertEqual(r['causes'], {'emulator': 1})
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/rates.json') as f: written = json.load(f)
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/misses.json') as f: misses = json.load(f)['misses']
            self.assertEqual((written['fleetDiffers'], written['headlineWithFleetDiffers']), (self.DIFFER, {'agreed': 2, 'units': 4}))
            self.assertEqual([(m['channel'], m['expected']) for m in misses], [('stops', 'b')])
            self.assertIn('with them counted: 2 of 4 = 50.0%', text)
            self.assertEqual(rnd.list_entry(r, '2026-12-15', 'x')['agreement'], 0.5)      # the list is filled from the figure without them
            self.assertEqual(rnd.list_entry(r, '2026-12-15', 'x')['units'], 2)

    def test_a_committed_round_has_none_and_is_read_as_before(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            for name in ('ext-linux', 'devtools-linux'):      # the readings of a round made before the rule: no such row
                for directory in (name, name + '-second'): write(f'{root}/work/held-out/156.0.8078.4', directory, [r for r in self.rows() if r['kind'] != 'fleet-differs'])
            _, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual((r['fleetDiffers']['units'], r['headlineWithFleetDiffers'], r['headline']), (0, {'agreed': 1, 'units': 2}, {'agreed': 1, 'units': 2}))


class Whole(unittest.TestCase):
    """The held-out set and the fitted set of one build, two readings each, through `report`."""

    def build(self, root, set_name, blocked=()):
        d = f'{root}/{set_name}/156.0.8078.4'
        typed = [row(TFL, 'typed', 0, '1', None, shape=('NAME',)), row(TFL, 'typed', 1, '2', None, shape=('NAME',))]
        stops = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'c', klass='unexplained')]
        fleet = [row(a, c, i, e, e, 'fleet-vs-fleet') for a, c, i, e in [(TFL, 'typed', 0, '1'), (TFL, 'typed', 1, '2'), (GOV, 'stops', 0, 'a'), (GOV, 'stops', 1, 'b')]]
        for name in ('ext-linux', 'devtools-linux'):
            write(d, name, typed + stops + fleet, pages=(TFL, GOV))
            write(d, name + '-second', typed + stops + fleet, pages=(TFL, GOV))
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump(list(blocked), f)

    def test_every_miss_has_one_cause_of_the_closed_list_and_the_typed_units_of_a_blocked_page_are_test_blocked(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'held-out', blocked=[TFL])
            text, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual(r['causes'].get('test blocked'), 2)
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/misses.json') as f: misses = json.load(f)['misses']
            self.assertEqual(len(misses), 3)
            self.assertTrue(all(rnd.is_closed(m['cause']) for m in misses))
            self.assertEqual({m['cause'] for m in misses if m['channel'] == 'typed'}, {'test blocked'})
            self.assertIn('held-out pages (chosen and frozen before they were read)', text)

    def test_the_directory_of_a_figure_has_the_agreement_the_misses_and_the_rates(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'held-out')
            rnd.report(root + '/work', root + '/out')
            self.assertEqual(sorted(os.listdir(f'{root}/out/held-out/156.0.8078.4/devtools-linux')), ['agreement-second.txt', 'agreement.txt', 'misses.json', 'rates.json'])

    def test_the_fitted_set_is_labelled_not_held_out_and_its_rates_say_so(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'fitted')
            text, all_rates = rnd.report(root + '/work', root + '/out')
            self.assertFalse(all_rates['fitted']['156.0.8078.4']['devtools-linux']['heldOut'])
            self.assertIn('NOT held out', text)
            self.assertNotIn('held-out', all_rates)

    def test_only_the_held_out_figures_fill_the_list(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'held-out')
            self.build(root + '/work', 'fitted')
            _, all_rates = rnd.report(root + '/work', root + '/out')
            listing = root + '/list.json'
            with open(listing, 'w') as f: json.dump({'builds': [{'chromium': '156.0.8078.4', 'playwright': ['1.64.1'], 'measured': {}}]}, f)
            rnd.update_list(listing, all_rates, {'156.0.8078.4': '2026-10-26'})
            with open(listing) as f: got = json.load(f)['builds'][0]['measured']
            self.assertEqual(sorted(got), ['devtools-linux', 'extension-linux'])      # the control and macOS (no reading here) are not listed
            e = got['extension-linux']
            self.assertEqual(e['figure'], 'middleware/results/agreement-round-1/held-out/156.0.8078.4/extension-linux/')
            self.assertTrue(e['population']['heldOut'])
            self.assertEqual(e['date'], '2026-10-26')

    def test_a_round_fills_the_list_with_its_own_figure_directory_and_round_ones_is_the_default(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'held-out')
            listing = root + '/list.json'
            with open(listing, 'w') as f: json.dump({'builds': [{'chromium': '156.0.8078.4', 'playwright': ['1.64.1'], 'measured': {}}]}, f)
            figure = 'middleware/results/agreement-round-2/{set}/{build}/{key}/'
            argv = ['report', '--work', root + '/work', '--out', root + '/out', '--list', listing, '--dates', '156.0.8078.4=2026-12-14']
            def listed():
                with open(listing) as f: return json.load(f)['builds'][0]['measured']['devtools-linux']['figure']
            with contextlib.redirect_stdout(io.StringIO()): rnd.main(argv + ['--figure', figure])
            self.assertEqual(listed(), 'middleware/results/agreement-round-2/held-out/156.0.8078.4/devtools-linux/')
            with open(listing, 'w') as f: json.dump({'builds': [{'chromium': '156.0.8078.4', 'playwright': ['1.64.1'], 'measured': {}}]}, f)      # a later round's figure is not replaced by an older round's
            with contextlib.redirect_stdout(io.StringIO()): rnd.main(argv)
            self.assertEqual(listed(), 'middleware/results/agreement-round-1/held-out/156.0.8078.4/devtools-linux/')

    def test_a_build_read_with_devtools_alone_is_reported(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'held-out')
            for name in ('ext-linux', 'ext-linux-second'): shutil.rmtree(f'{root}/work/held-out/156.0.8078.4/{name}')
            _, all_rates = rnd.report(root + '/work', root + '/out')
            self.assertEqual(list(all_rates['held-out']['156.0.8078.4']), ['devtools-linux'])

    def test_the_comparison_with_the_previous_figures_says_up_down_or_within(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work', 'fitted')
            prev = root + '/prev/156.0.8078.4/extension-linux'
            os.makedirs(prev)
            with open(prev + '/agreement.txt', 'w') as f:
                f.write('all channels: 1 of 5 units agreed = 20.0%\nagreement by shape (the 10 commonest)\n    1 / 5    20.0% |    5 / 5   100.0% |    5 / 5   100.0%  NAME + ROLE\n')
            text, _ = rnd.report(root + '/work', root + '/out', previous=root + '/prev')
            self.assertIn('against the previous figure (1 of 5 = 20.0%)', text)
            self.assertIn('up', text)


class LeftOutStops(unittest.TestCase):
    """A11-681: the Tab stops `measure.py` keeps out of every figure under `second-lap` and `outside-page` (A11-610) are listed beside `page state`, are no miss, and a figure made without that rule is not moved against."""
    LEFT_OUT = {'second-lap': {'units': 3, 'pages': 2}, 'outside-page': {'units': 1, 'pages': 1}}
    NONE = {'second-lap': {'units': 0, 'pages': 0}, 'outside-page': {'units': 0, 'pages': 0}}
    SHAPES = 'agreement by shape\n    1 / 5    20.0% |    5 / 5   100.0% |    5 / 5   100.0%  NAME + ROLE\n'
    LINE = "  stops out of the figure on https://example.com/: 1 outside the page (the browser's own UI), 2 after the walk's first lap\n"

    def rows(self):
        kept = [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'c', klass='unexplained'), row(GOV, 'stops', 0, 'a', 'a', 'fleet-vs-fleet'), row(GOV, 'stops', 1, 'b', 'b', 'fleet-vs-fleet')]
        out = [row(GOV, 'stops', 5, 'x', None, 'second-lap'), row(GOV, 'stops', 6, 'y', None, 'second-lap'), row(TFL, 'stops', 7, 'z', None, 'second-lap'), row(TFL, 'stops', 8, 'w', None, 'outside-page')]
        return kept + out

    def build(self, root):
        d = f'{root}/held-out/156.0.8078.4'
        for name in ('ext-linux', 'devtools-linux'):
            for directory in (name, name + '-second'): write(d, directory, self.rows(), pages=(GOV, TFL))
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump([], f)

    def test_report_counts_them_by_kind_and_leaves_them_out_of_the_figure_and_every_miss_class(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            text, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual(r['leftOutStops'], self.LEFT_OUT)
            self.assertEqual((r['headline'], r['causes']), ({'agreed': 1, 'units': 2}, {'emulator': 1}))
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/rates.json') as f: self.assertEqual(json.load(f)['leftOutStops'], self.LEFT_OUT)
            with open(f'{root}/out/held-out/156.0.8078.4/extension-linux/misses.json') as f: self.assertEqual([m['expected'] for m in json.load(f)['misses']], ['b'])
            self.assertIn("not in the figure: 3 stops of 2 pages after the walk's first lap, and 1 stops of 1 pages outside the page (the browser's own UI)", text)

    def test_a_reading_made_before_the_rule_has_none_and_prints_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            for name in ('ext-linux', 'devtools-linux'):
                for directory in (name, name + '-second'): write(f'{root}/work/held-out/156.0.8078.4', directory, self.rows()[:4], pages=(GOV, TFL))
            text, all_rates = rnd.report(root + '/work', root + '/out')
            self.assertEqual(all_rates['held-out']['156.0.8078.4']['extension-linux']['leftOutStops'], self.NONE)
            self.assertNotIn('after the walk', text)

    def test_a_rates_file_made_before_the_rule_is_still_rendered(self):
        r = rnd.rates_of(reading(self.rows()[:4]), [], True)
        old = {k: v for k, v in r.items() if k != 'leftOutStops'}
        self.assertNotIn('after the walk', rnd.render_reading('x', old, None))

    def test_the_previous_text_says_whether_it_was_made_with_the_rule(self):
        self.assertTrue(rnd.has_left_out_stops('all channels: 1 of 2 units agreed\n' + self.LINE))
        self.assertFalse(rnd.has_left_out_stops('all channels: 1 of 2 units agreed\n'))
        self.assertFalse(rnd.has_left_out_stops(self.LINE.replace(': 1 outside', ': 0 outside').replace(', 2 after', ', 0 after')))      # a page with only stops the test did not reach

    def figures(self, root, text):
        os.makedirs(root + '/156/devtools-linux')
        with open(root + '/156/devtools-linux/agreement.txt', 'w') as f: f.write(text)
        return rnd.previous_of(root, '156', 'devtools-linux')

    def test_a_figure_made_with_the_rule_is_not_moved_against_one_made_without_it(self):
        with_rule = rnd.rates_of(reading(self.rows()[:4]), [], False, left_out=self.LEFT_OUT)    
        with tempfile.TemporaryDirectory() as root:
            without = self.figures(root, 'all channels: 63 of 100 units agreed = 63.0%\n' + self.SHAPES)
        text = rnd.render_reading('x', with_rule, without)
        self.assertIn("NOTE the previous figure lists no stops left out of it", text)
        self.assertNotIn('points,', text)
        self.assertNotIn('previous 20.0%', text)

    def test_a_figure_made_without_the_rule_is_not_moved_against_one_made_with_it(self):
        none = rnd.rates_of(reading(self.rows()[:4]), [], False)
        with tempfile.TemporaryDirectory() as root:
            made_with = self.figures(root, 'all channels: 1 of 2 units agreed = 50.0%\n' + self.LINE + self.SHAPES)
        text = rnd.render_reading('x', none, made_with)
        self.assertIn("NOTE the previous figure lists stops left out of it", text)
        self.assertNotIn('points,', text)

    def test_two_figures_made_the_same_way_are_still_compared(self):
        with tempfile.TemporaryDirectory() as root:
            with_rule = self.figures(root + '/a', 'all channels: 1 of 2 units agreed = 50.0%\n' + self.LINE + self.SHAPES)
            without = self.figures(root + '/b', 'all channels: 1 of 2 units agreed = 50.0%\n' + self.SHAPES)
        counted = rnd.rates_of(reading(self.rows()[:4]), [], False, left_out=self.LEFT_OUT)
        none = rnd.rates_of(reading(self.rows()[:4]), [], False)
        self.assertIn('against the previous figure (1 of 2 = 50.0%)', rnd.render_reading('x', counted, with_rule))
        self.assertIn('against the previous figure (1 of 2 = 50.0%)', rnd.render_reading('x', none, without))
        self.assertNotIn('NOTE the previous', rnd.render_reading('x', counted, with_rule) + rnd.render_reading('x', none, without))


if __name__ == '__main__': unittest.main()


class FailedProbes(unittest.TestCase):
    """A11-1122: the units `measure.py` kept under `probe-failed` are in no figure and no miss class, are counted in `rates.json`, and the text gives the figure with them."""

    def rows(self):
        return [row(GOV, 'stops', 0, 'a', 'a'), row(GOV, 'stops', 1, 'b', 'c', klass='unexplained'), row(GOV, 'links', 0, 'x', 'x', 'probe-failed'), row(GOV, 'links', 1, 'y', None, 'probe-failed', klass='no counterpart')]

    def test_they_are_counted_from_the_reading_and_said_beside_the_figure(self):
        with tempfile.TemporaryDirectory() as root:
            write(root, 'devtools-linux', self.rows())
            found = rnd.failed_probes_of(root, '', 'devtools-linux')
        self.assertEqual(found, {'units': 2, 'agreed': 1, 'pages': 1})
        rates = rnd.rates_of(reading(self.rows()[:2]), [], False, failed_probes=found)
        self.assertEqual((rates['failedProbes'], rates['headlineWithFailedProbes']), (found, {'agreed': 2, 'units': 4}))
        text = rnd.render_reading('devtools-linux', rates, None)
        self.assertIn('2 units of 1 pages are of channels a probe of ours failed on (`probe-failed`; the pages stay compared and the units are no miss); with them counted: 2 of 4 = 50.0%', text)


class UnfinishedSweeps(unittest.TestCase):
    """A11-712: the units `measure.py` kept under `unfinished-sweep` are in no figure and no miss class, are counted in `rates.json`, and the text gives the figure with them beside the one without."""
    PAGE = 'https://www.costco.com/'
    UNFINISHED = {'units': 3, 'agreed': 2, 'pages': 1}
    STATUS = {'status': 'comparable', 'unstable': [], 'bannerState': NO_BANNER, 'leftOpen': {'fleet': [None, None]}, 'unfinishedSweeps': {'formFields': {'prev': 'cap', 'next': 'cap'}, 'links': {'prev': 'deadline', 'next': 'deadline'}}}

    def rows(self):
        kept = [row(self.PAGE, 'stops', 0, 'a', 'a'), row(self.PAGE, 'stops', 1, 'b', 'c', klass='unexplained')]
        aside = [row(self.PAGE, 'formFields', 0, 'x', 'x', 'unfinished-sweep'), row(self.PAGE, 'formFields', 1, 'y', None, 'unfinished-sweep', klass='no counterpart'), row(self.PAGE, 'graphics', 0, 'g', 'g', 'unfinished-sweep')]
        return kept + aside

    def build(self, root):
        d = f'{root}/held-out/156.0.8078.4'
        for name in ('ext-linux', 'devtools-linux'):
            for directory in (name, name + '-second'): write(d, directory, self.rows(), pages=(self.PAGE,), statuses={self.PAGE: self.STATUS})
            with open(f'{d}/{name}/blocked.json', 'w') as f: json.dump([], f)

    def test_the_rates_count_the_units_and_say_the_figure_with_them(self):
        with tempfile.TemporaryDirectory() as root:
            self.build(root + '/work')
            _, all_rates = rnd.report(root + '/work', root + '/out')
            r = all_rates['held-out']['156.0.8078.4']['extension-linux']
            self.assertEqual(r['headline'], {'agreed': 1, 'units': 2})
            self.assertEqual(r['unfinishedSweeps'], self.UNFINISHED)
            self.assertEqual(r['headlineWithUnfinishedSweeps'], {'agreed': 3, 'units': 5})
            self.assertEqual(r['pages'], 1)      # the page stays compared
            self.assertEqual(sum(r['causes'].values()), 1)      # the one miss of the figure; the unit of formFields that no prediction matched is no miss

    def test_the_text_gives_both_figures(self):
        r = rnd.rates_of(reading(self.rows()[:2], pages=(self.PAGE,)), [], True, unfinished_sweeps=self.UNFINISHED)
        text = rnd.render_reading('x', r, None)
        self.assertIn("3 units of 1 pages are lists the fleet's sweep did not finish (`unfinished-sweep`, ended on `cap` or `deadline`; the pages stay compared and the units are no miss); with them counted: 3 of 5 = 60.0%", text)
        self.assertIn('x: 1 of 2 units = 50.0%', text)

    def test_a_reading_with_none_is_the_same_figure_twice_and_says_nothing(self):
        r = rnd.rates_of(reading(self.rows()[:2], pages=(self.PAGE,)), [], True)
        self.assertEqual((r['unfinishedSweeps'], r['headlineWithUnfinishedSweeps']), ({'units': 0, 'agreed': 0, 'pages': 0}, r['headline']))
        self.assertNotIn('did not finish', rnd.render_reading('x', r, None))

    def test_the_movement_against_the_previous_figure_counts_them_as_that_figure_did(self):
        r = rnd.rates_of(reading(self.rows()[:2], pages=(self.PAGE,)), [], True, unfinished_sweeps=self.UNFINISHED)
        text = rnd.render_reading('x', r, {'headline': (3, 5), 'shapes': {'NAME + ROLE': (1, 2)}})
        self.assertIn("counting the units the fleet disagrees on in both and the lists the fleet's sweep did not finish: +0.0 points", text)
        self.assertNotIn('   previous ', text)      # the shapes are counted without them, so there is no like-for-like previous rate where there are some

    def test_the_previous_figure_is_read_from_the_line_without_them(self):
        text = "all channels: 2202 of 3435 units agreed = 64.1%\nfigure with the 410 units of lists the fleet's sweep did not finish (unfinished-sweep, in no figure) counted too: 2210 of 3845 units agreed = 57.5%\n"
        self.assertEqual(rnd.parse_figure(text)[:2], (2202, 3435))
