"""A11-1037: level_history.py over made-up jobs, so that its rule is held without the fleet's records."""
import contextlib
import io
import json
import pathlib
import tempfile
import unittest

import level_history

FIRST = 'level 1, made up words, list item'
LAST = 'made up words, list item, level 1'
STARTED = {'event': 'nvdaStart', 'reused': False}
REUSED = {'event': 'nvdaStart', 'reused': True}


def capture(walk=(), marks=(REUSED,), page_text=(), **reports):
    return {'interaction': {'focusOrder': list(walk), **reports}, 'diagnostics': list(marks),
            'transcript': list(page_text)}


def probe(stops):
    return {'event': 'focusContext', 'stops': stops}


def run(*captures):
    """The exit code and the lines for one box's captures, finished in the order given."""
    with tempfile.TemporaryDirectory() as folder:
        job = pathlib.Path(folder, 'fj-made-up')
        job.mkdir()
        entries = []
        for number, record in enumerate(captures):
            (job / f'{number}.json').write_text(json.dumps({'capture': record}))
            entries.append({'box': 'box', 'page': f'http://host:{18000 + number}/a/path', 'pass': 1, 'file': f'{number}.json',
                            'finishedAt': f'2026-01-01T00:{number:02}:00Z'})
        # Listed backwards: the order is by time, not by the manifest.
        (job / 'manifest.json').write_text(json.dumps({'captures': entries[::-1]}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = level_history.main(folder)
    return code, out.getvalue().splitlines()


class LevelHistory(unittest.TestCase):
    def test_first_where_nothing_had_said_it(self):
        code, lines = run(capture(['a link', FIRST], [STARTED]))
        self.assertEqual(0, code)
        self.assertIn('stop 1 first | said before by: nothing', lines[0])
        self.assertEqual('1 as expected, 0 not', lines[-1])

    def test_last_where_the_probe_reaches_the_stop_and_first_where_it_stops_short(self):
        self.assertEqual(0, run(capture(['a link', LAST], [STARTED, probe(2)]))[0])
        self.assertEqual(1, run(capture(['a link', LAST], [STARTED, probe(1)]))[0])

    def test_last_where_an_earlier_capture_reported_it_of_a_focused_object(self):
        for reports in ({'focusContext': {'control': LAST}}, {'routeChange': {'nextFocusAfter': LAST}}):
            code, lines = run(capture(marks=[STARTED], **reports), capture([LAST]))
            self.assertEqual(0, code, reports)
            self.assertIn('said before by: 18000 at 00:00:00', lines[0])
        self.assertEqual(0, run(capture([FIRST], [STARTED]), capture([LAST]))[0])

    def test_a_level_in_page_text_has_set_nothing(self):
        self.assertEqual(0, run(capture(marks=[STARTED], page_text=[LAST]), capture([FIRST]))[0])

    def test_a_new_nvda_has_said_nothing(self):
        self.assertEqual(0, run(capture([FIRST], [STARTED]), capture([FIRST], [STARTED]))[0])

    def test_an_adopted_or_failed_nvda_is_not_a_new_one(self):
        for mark in ({**STARTED, 'adopted': True}, {**STARTED, 'ok': False}):
            code, lines = run(capture([FIRST], [mark]))
            self.assertEqual(1, code, mark)
            self.assertIn('said before by: not known', lines[0])

    def test_another_level_said_before_does_not_count(self):
        earlier = capture(['list item, level 2'], [STARTED])
        self.assertIn('stop 0 first | said before by: nothing', run(earlier, capture([FIRST]))[1][-2])

    def test_a_level_that_is_not_a_list_items_does_not_count(self):
        earlier = capture(['heading, level 1'], [STARTED])
        self.assertEqual(0, run(earlier, capture([FIRST]))[0])

    def test_a_stop_that_is_not_a_list_item_is_passed_over(self):
        code, lines = run(capture(['heading, level 1', FIRST], [STARTED]))
        self.assertEqual(0, code)
        self.assertIn('stop 1 first', lines[0])

    def test_a_capture_that_says_no_level_leaves_what_was_said(self):
        silent = capture(['a link'])
        earlier = capture(marks=[STARTED], focusContext={'control': LAST})
        self.assertEqual(0, run(earlier, silent, capture([LAST]))[0])

    def test_a_failed_capture_with_no_walk_and_a_skipped_probe_are_read(self):
        skipped = {'event': 'focusContext', 'skipped': 'deadline'}
        self.assertEqual(0, run({'interaction': None, 'diagnostics': None}, capture([FIRST], [STARTED, skipped]))[0])

    def test_one_capture_that_does_not_fit_fails_the_run(self):
        code, lines = run(capture([FIRST], [STARTED]), capture([FIRST]))
        self.assertEqual(1, code)
        self.assertEqual('1 as expected, 1 not', lines[-1])

    def test_nothing_is_not_said_of_an_nvda_not_seen_to_start(self):
        code, lines = run(capture([FIRST]))
        self.assertEqual(1, code)
        self.assertTrue(lines[0].startswith('BAD'))
        self.assertIn('said before by: not known', lines[0])

    def test_no_capture_with_such_a_stop_is_not_a_pass(self):
        self.assertEqual((1, ['0 as expected, 0 not']), run(capture(['a link'], [STARTED])))

    def test_page_text_is_not_printed(self):
        self.assertNotIn('made up words', '\n'.join(run(capture([FIRST], [STARTED]))[1]))


if __name__ == '__main__':
    unittest.main()
