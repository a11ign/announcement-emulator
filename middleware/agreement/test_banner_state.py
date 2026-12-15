"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-583: the banner state of each reading, and the measurement that records it. measure.py reads shape names from NVDA's source (q3/shapes.py), which the banner state does not depend on, so it is imported here
with a stand-in for that module and these run wherever the others do."""
import base64, importlib.util, json, os, sys, types, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import banner_state

CASELAW = 'https://caselaw.nationalarchives.gov.uk/search?query='
PLAIN = 'https://x.test/p'


def stops(*units): return {'title': ['Accept cookies, button'], 'typed': [], 'stops': list(units)}


def state(channels, **given): return banner_state.read(channels, 'speech', **given)['state']


class State(unittest.TestCase):
    def test_a_consent_choice_in_any_list_is_an_open_banner_and_is_quoted(self):
        got = banner_state.read({'stops': ['Home, link'], 'formFields': ['Cookies on Find Case Law, region, Reject cookies, button']}, 'tree')
        self.assertEqual(got, {'state': 'open', 'how': 'tree', 'evidence': 'Cookies on Find Case Law, region, Reject cookies, button'})

    def test_the_buttons_the_pages_of_round_one_offer_are_each_a_choice(self):
        for said in ('Accept cookies, button', 'Reject cookies, button', 'Accept all cookies, button, focused', 'Accept only essential cookies, button', 'Use essential cookies only, button',
                     'Accept analytics cookies, button', 'Close Cookie Control, button, focused', 'Accept all, button', 'Reject all, button', 'I accept cookies, button'):
            self.assertEqual(state(stops(said)), 'open', said)

    def test_a_dialog_about_cookies_is_an_open_banner(self):
        self.assertEqual(state(stops('Your cookie choices, dialog')), 'open')

    def test_a_cookie_link_a_settings_button_and_a_heading_are_not_a_choice(self):
        for said in ('View cookies, link', 'Cookies, link, focused', 'Accept cookies, link', 'Cookie settings, button', 'Manage cookies, button', 'Set cookie preferences, link',
                     'Find out more about how nidirect uses cookies, button', 'How nidirect uses cookies, heading, level 2', 'Accept, button'):
            self.assertEqual(state(stops(said)), 'none', said)

    def test_the_title_and_the_typed_characters_are_not_controls_of_the_page(self):
        self.assertEqual(state(stops('Home, link')), 'none')

    def test_a_banners_region_with_no_choice_left_is_a_dismissed_banner(self):
        got = banner_state.read({'landmarks': ['Cookie preferences, region']}, 'speech')
        self.assertEqual((got['state'], got['evidence']), ('dismissed', 'Cookie preferences, region'))

    def test_a_page_that_shows_a_banner_and_holds_no_trace_of_it_has_it_dismissed(self):
        got = banner_state.read(stops('Home, link'), 'speech', has_banner=True)
        self.assertEqual((got['state'], got['how']), ('dismissed', 'speech'))
        self.assertIn('no consent choice among 1 units', got['evidence'])

    def test_the_tests_own_dismissal_is_how_a_dismissed_banner_is_told(self):
        got = banner_state.read(stops('Home, link'), 'tree', dismissed_by='Reject cookies')
        self.assertEqual(got, {'state': 'dismissed', 'how': 'test', 'evidence': 'the test pressed "Reject cookies"'})

    def test_a_choice_that_is_still_there_outweighs_the_test_saying_it_pressed(self):
        self.assertEqual(state(stops('Accept cookies, button'), dismissed_by='Reject cookies'), 'open')

    def test_a_reading_with_no_unit_has_no_state(self):
        self.assertIsNone(banner_state.read({'title': ['A page'], 'stops': []}, 'speech')['state'])

    def test_the_banner_is_on_the_screen_or_not_dismissed_and_none_are_one_page(self):
        of = lambda s: {'state': s}      # noqa: E731
        self.assertTrue(banner_state.differ(of('open'), of('dismissed')))
        self.assertTrue(banner_state.differ(of('none'), of('open')))
        self.assertFalse(banner_state.differ(of('dismissed'), of('none')))
        self.assertFalse(banner_state.differ(of('open'), of('open')))
        self.assertFalse(banner_state.differ(of('open'), None))

    def test_a_reading_of_a_page_another_reading_met_the_banner_on_is_dismissed_not_none(self):
        got = banner_state.of_page(PLAIN, [stops('Home, link'), None], [stops('Accept cookies, button'), None])
        self.assertEqual([s and s['state'] for s in got['fleet'] + got['passive']], ['dismissed', None, 'open', None])


# The units about cookies that the fleet's captures of 2026-12-14 held (fleet job fj-20261214T185227Z-1fbced, Edge 156.0.4314.42, NVDA 2026.1.1), quoted with the first stop of each page. Round one's own records
# were never committed. The captures hold third parties' pages and are not committed either: these are the units the state is read from.
NIDIRECT = 'https://www.nidirect.gov.uk/information-and-services/motoring/mot-and-vehicle-testing'
SHEFFIELD = 'https://sheffield.ac.uk/postgraduate/taught/courses/2027'
MYGOV = 'https://www.mygov.scot/scottish-child-payment'
TFL = 'https://tfl.gov.uk/plan-a-journey/'
FLEET_MET = {
    CASELAW: ('open', {'stops': ['Accept cookies, button, focused', 'Reject cookies, button, focused', 'Set cookie preferences, link, focused, linked'],
                       'headings': ['Cookies on Find Case Law, region, This website uses cookies, heading, level 2'], 'formFields': ['Cookies on Find Case Law, region, Reject cookies, button', 'Accept cookies, button']}),
    SHEFFIELD: ('dismissed', {'stops': ['Skip to main content, link, focused, linked, same page', 'Home, link, focused, linked'], 'landmarks': ['Cookie preferences, region']}),
    NIDIRECT: ('open', {'stops': ['Skip to main content, link, focused, linked, same page', 'Cookies, link, focused, linked', 'Cookie settings, button, focused'], 'headings': ['How nidirect uses cookies, heading, level 2'],
                        'formFields': ['Cookie settings, button', 'Find out more about how nidirect uses cookies, button', 'Accept cookies, button', 'Reject cookies, button']}),
    MYGOV: ('open', {'stops': ['cookies, link, focused, linked', 'Accept all cookies, button, focused', 'Use essential cookies only, button, focused'], 'formFields': ['clickable, Use essential cookies only, button']}),
    TFL: ('open', {'stops': ['use of cookies on our websites, link, focused, linked', 'Manage cookies, button, focused', 'Accept only essential cookies, button, focused'], 'headings': ['Your cookie settings, heading, level 2']}),
}


class TheFleetsReadings(unittest.TestCase):
    def test_each_page_of_round_one_with_cookie_controls_is_told_as_the_fleet_met_it(self):
        self.assertEqual(sorted(FLEET_MET), sorted(banner_state.BANNER_PAGES))
        for address, (expected, channels) in FLEET_MET.items():
            got = banner_state.of_page(address, [channels], [None])['fleet'][0]
            self.assertEqual((got['state'], got['how']), (expected, 'speech'), address)


class Required(unittest.TestCase):
    def status(self, **page): return {CASELAW: {'status': 'comparable', 'unstable': [], **page}}

    def test_a_compared_page_that_lacks_either_sides_state_is_refused(self):
        recorded = {'state': 'none', 'how': 'speech', 'evidence': ''}
        banner_state.require(self.status(bannerState={'fleet': [recorded], 'passive': [recorded]}))
        for lacking in ({}, {'bannerState': {'fleet': [recorded]}}, {'bannerState': {'passive': [recorded]}}, {'bannerState': {'fleet': [None], 'passive': [recorded]}},
                        {'bannerState': {'fleet': [{'state': 'shut'}], 'passive': [recorded]}}):
            with self.assertRaisesRegex(ValueError, 'records no banner state', msg=lacking): banner_state.require(self.status(**lacking))
        with self.assertRaises(ValueError): banner_state.require({CASELAW: {'status': 'other page state'}})

    def test_a_second_fleet_reading_that_records_no_state_is_refused_too(self):
        recorded, unread = {'state': 'none', 'how': 'speech', 'evidence': ''}, {'state': None, 'how': 'speech', 'evidence': ''}
        with self.assertRaisesRegex(ValueError, 'fleet reading 2 records no banner state'):
            banner_state.require(self.status(bannerState={'fleet': [recorded, unread], 'passive': [recorded]}))
        with self.assertRaisesRegex(ValueError, 'passive reading 2 records no banner state'):
            banner_state.require(self.status(bannerState={'fleet': [recorded], 'passive': [recorded, {'state': 'shut'}]}))
        banner_state.require(self.status(bannerState={'fleet': [recorded, None], 'passive': [recorded, None]}))      # there is no second reading

    def test_a_second_passive_run_that_recorded_no_unit_is_accepted_and_listed(self):
        recorded, unread = {'state': 'none', 'how': 'tree', 'evidence': ''}, {'state': None, 'how': 'tree', 'evidence': 'the reading has no unit'}
        status = {CASELAW: {'status': 'comparable', 'bannerState': {'fleet': [recorded], 'passive': [recorded, unread]}},
                  PLAIN: {'status': 'other page state', 'bannerState': {'fleet': [recorded], 'passive': [recorded, unread]}},
                  NIDIRECT: {'status': 'comparable', 'bannerState': {'fleet': [recorded], 'passive': [recorded, recorded]}},
                  MYGOV: {'status': 'no passive reading', 'bannerState': {'fleet': [recorded], 'passive': [unread, recorded]}}}
        banner_state.require(status)
        self.assertEqual(banner_state.second_without_unit(status), sorted([CASELAW, PLAIN]))

    def test_a_first_passive_run_that_recorded_no_unit_is_still_refused(self):
        recorded, unread = {'state': 'none', 'how': 'tree', 'evidence': ''}, {'state': None, 'how': 'tree', 'evidence': ''}
        with self.assertRaisesRegex(ValueError, 'passive reading 1 records no banner state'):
            banner_state.require(self.status(bannerState={'fleet': [recorded], 'passive': [unread, recorded]}))
        self.assertEqual(banner_state.second_without_unit(self.status(bannerState={'fleet': [recorded], 'passive': [unread, recorded]})), [])

    def test_a_page_that_was_not_compared_has_nothing_to_record(self):
        banner_state.require({CASELAW: {'status': 'no fleet reading'}, PLAIN: {'status': 'not comparable'}})


class Measured(unittest.TestCase):
    """measure.py's records and rows, for a fleet that met the page with the banner dismissed."""

    def setUp(self):
        patch = mock.patch.dict(sys.modules, {'shapes': types.SimpleNamespace(shape_of=lambda text: ('NAME',))}); patch.start(); self.addCleanup(patch.stop)
        spec = importlib.util.spec_from_file_location('agreement_measure', os.path.join(HERE, 'measure.py'))      # by path: q3 has a measure.py too
        self.measure = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.measure)

    def fleet(self, *focus):
        return {'status': 200, 'capture': {'structure': {**{c: [] for c in self.measure.LISTS}}, 'interaction': {'focusOrder': list(focus)}, 'diagnostics': [{'event': 'documentReady', 'title': 'Cases'}]}}

    def passive(self, *focus, pressed=None):
        speech = [{'cause': 'load', 'text': 'Cases, document', 'utterances': ['Cases, document']}] + [{'cause': 'focus', 'text': s, 'repeatFocus': s} for s in focus]
        return {'predictedSpeech': speech, 'sweeps': [], **({'bannerDismissed': pressed} if pressed else {})}

    def run_measure(self, fleet, passive):
        return self.measure.measure([CASELAW], {self.measure.slug(CASELAW): [fleet, fleet]}, [{CASELAW: passive}, {CASELAW: passive}])

    def test_every_reading_records_its_banner_state(self):
        _, status = self.run_measure(self.fleet('Home, link'), self.passive('Accept cookies, button', 'Home, link'))
        got = status[CASELAW]['bannerState']
        self.assertEqual({side: [(s['state'], s['how']) for s in readings] for side, readings in got.items()},
                         {'fleet': [('dismissed', 'speech')] * 2, 'passive': [('open', 'tree')] * 2})
        banner_state.require(status)

    def test_readings_of_a_page_that_is_not_compared_record_their_state_too(self):
        _, status = self.run_measure(self.fleet('Home, link'), {**self.passive('Accept cookies, button'), 'predictedSpeech': [{'cause': 'load', 'text': 'Other, document', 'utterances': ['Other, document']}, {'cause': 'focus', 'text': 'Accept cookies, button'}]})
        self.assertEqual(status[CASELAW]['status'], 'not comparable')
        self.assertEqual({side: [s['state'] for s in readings] for side, readings in status[CASELAW]['bannerState'].items()}, {'fleet': ['dismissed'] * 2, 'passive': ['open'] * 2})
        _, status = self.measure.measure([CASELAW], {}, [{CASELAW: self.passive('Home, link')}])
        self.assertEqual((status[CASELAW]['status'], [s['state'] for s in status[CASELAW]['bannerState']['passive']]), ('no fleet reading', ['dismissed']))

    def test_sides_in_different_states_are_not_scored_and_the_reason_says_both(self):
        rows, status = self.run_measure(self.fleet('Home, link', 'Search, edit'), self.passive('Accept cookies, button', 'Home, link'))
        self.assertEqual((status[CASELAW]['status'], status[CASELAW]['reason']), ('other page state', 'the banner was dismissed for the fleet and open for the passive browser'))
        self.assertEqual({r['kind'] for r in rows}, {'page-state'})
        self.assertEqual([(r['expected'], r['ok']) for r in rows if r['channel'] == 'stops'], [('Home, link', True), ('Search, edit', False)])
        text = self.measure.report(rows, status)
        self.assertIn('all channels: 0 of 0 units agreed', text)
        self.assertIn(f'other page state: {CASELAW}: the banner was dismissed for the fleet and open for the passive browser: 3 units not compared', text)

    def test_the_same_page_with_the_banner_held_dismissed_is_scored(self):
        rows, status = self.run_measure(self.fleet('Home, link'), self.passive('Home, link', pressed='Reject cookies'))
        self.assertEqual(status[CASELAW]['status'], 'comparable')
        self.assertEqual(status[CASELAW]['bannerState']['passive'][0]['how'], 'test')
        self.assertEqual([r['ok'] for r in rows if r['kind'] == 'fleet-vs-passive' and r['channel'] == 'stops'], [True])

    def test_an_empty_document_that_loads_before_the_page_is_not_the_page(self):
        empty = {'trigger': 'load', 'lists': {}, 'census': {'heading': 0, 'link': 0}}
        walked = {'trigger': 'load', 'lists': {'headings': ['Cases, heading, level 1']}, 'census': {'heading': 1, 'link': 0}}
        prediction = self.passive('Home, link')
        prediction['predictedSpeech'].insert(0, {'cause': 'load', 'text': 'document | blank', 'utterances': ['document', 'blank']})
        prediction['sweeps'] = [empty, walked]
        channels, census = self.measure.passive_channels(prediction)
        self.assertEqual((channels['title'], channels['headings'], census), (['Cases'], ['Cases, heading, level 1'], {'heading': 1, 'link': 0}))

    def test_a_page_with_nothing_to_count_keeps_its_only_sweep(self):
        prediction = self.passive('Home, link')
        prediction['sweeps'] = [{'trigger': 'load', 'lists': {'lists': ['list, with 0 items']}, 'census': {'heading': 0, 'link': 0}}]
        self.assertEqual(self.measure.passive_channels(prediction)[0]['lists'], ['list, with 0 items'])

    def test_captures_that_differ_in_the_banner_keep_the_fleet_against_itself(self):
        rows, status = self.measure.measure([CASELAW], {self.measure.slug(CASELAW): [self.fleet('Accept cookies, button', 'Home, link'), self.fleet('Home, link')]}, [{CASELAW: self.passive('Accept cookies, button', 'Home, link')}], include_unstable=True)
        self.assertEqual(status[CASELAW]['status'], 'comparable')
        self.assertEqual([(r['expected'], r['ok']) for r in rows if r['kind'] == 'fleet-vs-fleet' and r['channel'] == 'stops'], [('Accept cookies, button', False), ('Home, link', True)])

    def test_a_second_run_that_recorded_nothing_is_measured_and_then_accepted(self):
        nothing = {'predictedSpeech': [], 'sweeps': []}
        rows, status = self.measure.measure([CASELAW], {self.measure.slug(CASELAW): [self.fleet('Home, link')] * 2}, [{CASELAW: self.passive('Home, link')}, {CASELAW: nothing}])
        self.assertEqual((status[CASELAW]['status'], status[CASELAW]['bannerState']['passive'][1]['state']), ('comparable', None))
        banner_state.require(status)
        self.assertEqual(banner_state.second_without_unit(status), [CASELAW])

    def test_a_first_reading_that_says_nothing_is_not_another_page_state(self):
        _, status = self.run_measure(self.fleet('Accept cookies, button'), self.passive())
        self.assertEqual(status[CASELAW]['status'], 'comparable')      # nothing to tell the two apart by: it is refused, not set aside

    def test_a_compared_reading_that_says_nothing_of_the_banner_is_measured_and_then_refused(self):
        _, status = self.run_measure(self.fleet('Home, link'), self.passive())
        with self.assertRaisesRegex(ValueError, 'passive reading 1 records no banner state'): banner_state.require(status)

    def test_a_page_that_only_ever_loaded_empty_keeps_its_title(self):
        prediction = {'predictedSpeech': [{'cause': 'load', 'text': 'document | blank', 'utterances': ['document', 'blank']}], 'sweeps': []}
        self.assertEqual(self.measure.passive_channels(prediction)[0]['title'], ['document'])

    def walks(self, *attached):
        def attachment(name, body): return {'name': name, 'body': base64.b64encode(json.dumps(body).encode()).decode()}
        tests = [{'results': [{'attachments': [attachment(*a) for a in each]}]} for each in attached]
        return {'suites': [{'specs': [{'title': f'keyboard walk of {CASELAW}', 'tests': [t]} for t in tests]}]}

    def test_a_report_that_walks_a_page_both_ways_is_refused(self):
        walk = ('predicted-nvda-speech.json', self.passive('Home, link'))
        with self.assertRaisesRegex(ValueError, 'walked both with its banner dismissed and without'):
            self.measure.passive_predictions(self.walks([walk], [walk, ('banner-dismissed.json', {'button': 'Reject cookies'})]))

    def test_the_dismissal_is_read_from_the_walks_attachment(self):
        report = self.walks([('banner-dismissed.json', {'button': 'Reject cookies'}), ('predicted-nvda-speech.json', self.passive('Home, link'))])
        self.assertEqual(self.measure.passive_predictions(report)[CASELAW]['bannerDismissed'], 'Reject cookies')


if __name__ == '__main__': unittest.main()
