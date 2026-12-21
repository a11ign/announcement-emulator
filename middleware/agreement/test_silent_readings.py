"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)"""
import base64, io, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import silent_readings as sr


def attach(name, body): return {'name': name, 'contentType': 'application/json', 'body': base64.b64encode(json.dumps(body).encode()).decode()}


def spec(port, moves, focus=0, from_page=None, lost=0, other=1, status='passed', build='160.0.8195.19', title=None, stops=None):
    """One page reading as the report holds it: a walk of `moves` distinct stops over `stops` Tabs (as many as the moves, by default); `focus` focus utterances (`from_page` of them with focusGeometry, all by default), `lost` lost focus moves, `other` utterances that are no focus move."""
    from_page = focus if from_page is None else from_page
    speech = [{'cause': 'load', 'text': f'page {port}'}] * other + [{'cause': 'focus', 'text': 'x', **({'focusGeometry': {}} if i < from_page else {})} for i in range(focus)]
    spoken = {'predictedSpeech': speech, 'lostEvents': [{'cause': 'no-node', 'count': lost, 'byKind': {'focusin': lost, 'keydown': 3}}] if lost else [], 'agreement': {'chromium': build}, 'port': port}
    result = {'status': status, 'attachments': [attach('test-walk.json', {'stops': [f'A#:x{i % moves}' for i in range(stops or moves)]}), attach('predicted-nvda-speech.json', spoken)]}
    return {'title': title or f'keyboard walk of http://192.168.1.108:{port}/', 'tests': [{'projectName': 'corpus', 'results': [result]}]}


def write(specs, directory, name='report.json'):
    path = os.path.join(directory, name)
    with open(path, 'w') as f: json.dump({'suites': [{'specs': specs[:1], 'suites': [{'specs': specs[1:]}]}]}, f)
    return path


class Listing(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)

    def listed(self, *specs, **more):
        found, read, repeats = sr.silent_readings(write(list(specs), self.dir.name), **more)
        return found, read, repeats

    def test_a_walk_of_160_moves_with_2_utterances_is_listed_with_its_counts(self):
        found, read, _ = self.listed(spec(18626, 160, focus=1))
        self.assertEqual(read, 1)
        self.assertEqual([(r['page'], r['build'], r['stops'], r['moves'], r['focus'], r['fromPage'], r['lostFocus'], r['utterances'], r['status']) for r in found], [(18626, '160.0.8195.19', 160, 160, 1, 1, 0, 2, 'passed')])

    def test_a_page_that_told_most_of_its_moves_is_not_listed(self):
        self.assertEqual(self.listed(spec(18712, 160, focus=159))[0], [])

    def test_lost_focus_moves_count_as_told_and_other_lost_events_do_not(self):
        self.assertEqual(self.listed(spec(18538, 100, focus=5, lost=45))[0], [])
        self.assertEqual(len(self.listed(spec(18538, 100, focus=5, lost=44))[0]), 1)

    def test_exactly_half_told_is_not_listed_and_just_under_is(self):
        self.assertEqual(self.listed(spec(1, 20, focus=10))[0], [])
        self.assertEqual(len(self.listed(spec(1, 20, focus=9))[0]), 1)

    def test_a_walk_that_goes_round_a_few_elements_and_is_told_once_for_each_is_not_listed(self):
        """160 Tabs over 13 elements, 14 told (a recorded page): the walk's moves are its distinct stops."""
        self.assertEqual(self.listed(spec(18140, 13, focus=14, stops=160))[0], [])
        found = self.listed(spec(18140, 13, focus=0, other=0, stops=160))[0]
        self.assertEqual((found[0]['stops'], found[0]['moves']), (160, 13))

    def test_a_walk_of_under_10_moves_says_too_little(self):
        self.assertEqual(self.listed(spec(1, 9))[0], [])
        self.assertEqual(len(self.listed(spec(1, 10))[0]), 1)

    def test_focus_utterances_that_the_tree_made_are_told_apart_from_those_the_page_told(self):
        found = self.listed(spec(18626, 160, focus=3, from_page=1))[0]
        self.assertEqual((found[0]['focus'], found[0]['fromPage']), (3, 1))

    def test_a_page_with_no_speech_at_all_is_listed(self):
        found = self.listed(spec(18506, 160, focus=0, other=0, status='failed'))[0]
        self.assertEqual((found[0]['utterances'], found[0]['status']), (0, 'failed'))

    def test_a_result_with_no_walk_or_no_speech_is_not_a_reading(self):
        result = {'status': 'passed', 'attachments': [attach('test-field.json', {})]}
        path = write([{'title': 'field', 'tests': [{'projectName': 'corpus', 'results': [result]}]}], self.dir.name)
        self.assertEqual(sr.silent_readings(path), ([], 0, 0))

    def test_a_reading_is_counted_once_however_many_reports_hold_it(self):
        one = spec(18626, 160, focus=1)
        first, second = write([one], self.dir.name, 'a.json'), write([one], self.dir.name, 'b.json')
        out = io.StringIO()
        rows = sr.main([first, second], out)
        self.assertEqual(len(rows), 1)
        self.assertIn('# 1 of 1 page readings', out.getvalue())
        self.assertIn('1 more were copies', out.getvalue())

    def test_the_page_is_the_port_of_the_title(self):
        self.assertEqual((sr.page_of('keyboard walk of http://192.168.1.108:18626/'), sr.page_of('keyboard walk of https://nvcc.edu/'), sr.page_of('x http://h:8080')), (18626, None, 8080))

    def test_the_table_has_a_header_and_never_the_page_s_speech(self):
        out = io.StringIO()
        sr.main([write([spec(18626, 160, focus=1)], self.dir.name)], out)
        lines = out.getvalue().splitlines()
        self.assertEqual(lines[0], '\t'.join(sr.COLUMNS))
        self.assertNotIn('page 18626', out.getvalue())
        self.assertEqual(lines[1].split('\t')[1:], ['18626', '160.0.8195.19', '160', '160', '1', '1', '0', '2', 'passed'])


if __name__ == '__main__': unittest.main()
