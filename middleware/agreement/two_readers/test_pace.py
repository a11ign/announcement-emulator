"""A11-1126: each row of the answer table and what takes an answer away, on small made-up captures."""
import os
import tempfile
import unittest
from unittest import mock

from two_readers import pace
from two_readers.design import GUIDEPUP, OWN
from two_readers.test_two_readers import a_capture

YES, NO = 'present', 'absent'


def values(guidepup=YES, own=NO, fresh_guidepup=None, fresh_own=None, paced=(YES, YES)):
    """{group: [value]} of a unit; unless said otherwise the fresh captures agree with the kept ones."""
    return {'kept guidepup': [guidepup] * 6, 'kept own': [own] * 6, GUIDEPUP: [fresh_guidepup or guidepup], OWN: [fresh_own or own], 'paced': list(paced)}


def answered(**kwargs):
    return pace.judge(values(**kwargs))[0]


class Judged(unittest.TestCase):
    def test_paced_as_guidepup_is_the_pages_time(self):
        self.assertEqual(answered(), pace.TIME)
        self.assertEqual(answered(guidepup=NO, own=YES, paced=(NO, NO)), pace.TIME)

    def test_paced_as_unpaced_is_the_reader(self):
        self.assertEqual(pace.judge(values(paced=(NO, NO))), (pace.READER, None, None))

    def test_paced_captures_that_disagree_are_neither(self):
        self.assertEqual(answered(paced=(YES, NO)), pace.NEITHER)

    def test_fresh_captures_that_no_longer_differ_are_neither(self):
        self.assertEqual(answered(fresh_guidepup=NO, paced=()), pace.NEITHER)

    def test_a_fresh_capture_that_disagrees_stands_alone(self):
        verdict, _, note = pace.judge(values(fresh_guidepup=NO, fresh_own=YES, paced=(NO, NO)))
        self.assertEqual(verdict, pace.TIME)
        self.assertIn('guidepup and own', note)

    def test_unpaced_that_now_agrees_with_guidepup_is_the_key_and_needs_no_paced_capture(self):
        self.assertEqual(pace.judge(values(fresh_own=YES, paced=())), (pace.READER, pace.KEY_CAUSE, None))

    def test_one_paced_capture_is_not_enough(self):
        self.assertEqual(answered(paced=(YES,)), pace.NO_ANSWER)

    def test_no_fresh_capture_is_no_answer(self):
        found = values()
        found[OWN] = []
        self.assertEqual(pace.judge(found)[0], pace.NO_ANSWER)

    def test_a_moved_stop_is_not_the_units_being_there(self):
        self.assertEqual(answered(guidepup='in place', paced=('moved', 'moved')), pace.READER)


class ThirdThing(unittest.TestCase):
    PHRASES = (['top', 'ad, 1', 'end'], 1)

    def test_another_value_where_the_lacking_side_is_constant(self):
        self.assertTrue(pace.third_thing(self.PHRASES, [['top', 'video', 'end']] * 3, [['top', 'popup', 'end']]))

    def test_the_lacking_sides_own_value_is_not_a_third(self):
        self.assertFalse(pace.third_thing(self.PHRASES, [['top', 'video', 'end']] * 3, [['top', 'video', 'end']]))

    def test_a_running_clock_has_no_third_value(self):
        self.assertFalse(pace.third_thing(self.PHRASES, [['top', 'ad, 7', 'end'], ['top', 'ad, 9', 'end']], [['top', 'ad, 30', 'end']]))


PACE = [{'event': 'pageSettled', 'nth': 1, 'ageMs': 1000, 'spanMs': 2000, 'keys': 2}, {'event': 'done', 'nth': 1, 'ageMs': 60000, 'spanMs': 0, 'keys': 0}]      # the last one holds nothing      # keys 0 and 1 are due at page ages 1 s and 2 s, the page loading at 2000


def keys(phrases, late_ms=()):
    """Our key record of these phrases, one key each, sent when PACE made it due, and `late_ms[i]` after that."""
    steps = [{'key': 'downarrow', 'sentAtEpochMs': 3000 + min(i, 2) * 1000 + sum(late_ms[:i + 1]), 'utterances': [{'phrase': phrase} for phrase in [phrase] if phrase]}
             for i, phrase in enumerate([*phrases, None])]      # a read-through presses once more, to find the end
    return [{'event': 'walkPresses', 'atMs': 20000, 'walkEndedAtMs': 20000}, {'event': 'ownNvdaRecord', 'atMs': 20000, 'steps': steps}]


def captured(reader, transcript, box='w1', paced=False, stop_reason='end', late_ms=(), record=True, **mark):
    body = {'screenReaderBackend': reader, **({'ownPace': {'checkpoints': PACE}} if paced else {})}
    capture = a_capture(reader, box, body=body, transcript=transcript)
    capture.record['capture']['diagnostics'] += [{'event': 'pageSettled', 'atMs': 3000, 'waitedMs': 1000}, {'event': 'readThrough', 'atMs': 14000, 'stopReason': stop_reason}]
    if paced: capture.record['capture']['diagnostics'].append({'event': 'ownPace', 'checkpoints': mark.get('checkpoints', []), 'missing': mark.get('missing', [])})
    if paced and record: capture.record['capture']['diagnostics'] += keys(transcript, late_ms)
    return capture


def page(fresh_paced=('A', 'B'), **paced):
    """Kept and fresh captures of one page where only guidepup says `B`."""
    kept = {18176: {GUIDEPUP: [captured(GUIDEPUP, ['A', 'B'], f'w{i}') for i in range(6)], OWN: [captured(OWN, ['A'], f'w{i}') for i in range(6)]}}
    fresh = {18176: {GUIDEPUP: [captured(GUIDEPUP, ['A', 'B'])], OWN: [captured(OWN, ['A']), *(captured(OWN, list(fresh_paced), paced=True, **paced) for _ in range(2))]}}
    return kept, fresh


class LackingSide(unittest.TestCase):
    READ = {GUIDEPUP: ['fresh'], OWN: ['ours'], 'kept guidepup': ['kept'], 'kept own': ['kept ours']}

    def test_the_kept_captures_stand_with_fresh_ones_that_agree(self):
        self.assertEqual(pace.lacking_words(values(guidepup=NO, own=YES), self.READ, OWN), ['fresh', 'kept'])

    def test_replaced_kept_captures_are_left_out(self):
        self.assertEqual(pace.lacking_words(values(guidepup=NO, own=YES, fresh_guidepup=YES), self.READ, OWN), ['fresh'])


class Reported(unittest.TestCase):
    def test_the_unit_its_answer_its_counts_and_the_pages_age(self):
        result, words = pace.report(*page())
        [row] = result['units']
        self.assertEqual((row['port'], row['channel'], row['number'], row['answer']), (18176, 'transcript', 1, pace.TIME))
        self.assertEqual(row['captures']['paced'], {'has': 2, 'of': 2})
        self.assertEqual(row['age']['paced'], [12.0, 12.0])
        self.assertEqual(words['18176/transcript/1']['unit'], 'B')
        self.assertNotIn('B', str(result['units']))

    def test_a_channel_the_clock_cut_has_no_answer(self):
        self.assertEqual(pace.report(*page(stop_reason='deadline'))[0]['units'][0]['answer'], pace.NO_ANSWER)

    def test_a_paced_part_that_its_budget_ended_has_no_answer(self):
        row = pace.report(*page(stop_reason='budget'))[0]['units'][0]
        self.assertEqual(row['answer'], pace.NO_ANSWER)
        self.assertIn('budget', row['note'])

    def test_a_budget_ended_paced_part_has_no_answer_where_paced_captures_disagree(self):
        kept, fresh = page(stop_reason='budget')
        fresh[18176][OWN][2] = captured(OWN, ['A'], paced=True)
        self.assertEqual(pace.report(kept, fresh)[0]['units'][0]['answer'], pace.NO_ANSWER)

    def test_a_budget_that_ended_guidepup_too_withholds_nothing(self):
        kept, fresh = page(stop_reason='budget')
        fresh[18176][GUIDEPUP] = [captured(GUIDEPUP, ['A', 'B'], stop_reason='budget')]
        self.assertEqual(pace.report(kept, fresh)[0]['units'][0]['answer'], pace.TIME)

    def test_the_unit_already_explained_is_not_one_of_them(self):
        kept, _ = page()
        with mock.patch.object(pace, 'EXPLAINED', {(18176, 'transcript', 1)}): self.assertEqual(pace.unexplained(kept), [])

    def test_a_paced_third_value_is_neither(self):
        self.assertEqual(pace.report(*page(fresh_paced=('A', 'C')))[0]['units'][0]['answer'], pace.NEITHER)

    def test_paced_that_says_nothing_there_is_the_reader(self):
        self.assertEqual(pace.report(*page(fresh_paced=('A',)))[0]['units'][0]['answer'], pace.READER)

    def test_a_pace_that_did_not_hold_is_named(self):
        late = {'event': 'sweep', 'type': 'link', 'nth': 1, 'askedAgeMs': 1000, 'ageMs': 7000}
        result, _ = pace.report(*page(checkpoints=[late], missing=[{'event': 'readThrough', 'nth': 1}]))
        self.assertEqual(list(result['pace not held'].values())[0], ['missing readThrough  1', 'sweep link 1 was 6.0 s late'])

    def test_five_seconds_late_is_held(self):
        point = {'event': 'sweep', 'nth': 1, 'askedAgeMs': 1000, 'ageMs': 6000}
        self.assertEqual(pace.report(*page(checkpoints=[point]))[0]['pace not held'], {})

    def test_it_is_unfinished_without_34_answers(self):
        result, _ = pace.report(*page())
        self.assertEqual(pace.unfinished(result), ['1 units, not 34'])
        result['units'][0]['answer'] = pace.NO_ANSWER
        with mock.patch.object(pace, 'UNITS', 1): self.assertEqual(len(pace.unfinished(result)), 1)


def answer_of(**paced):
    return pace.report(*page(**paced))[0]['units'][0]


class LateKey(unittest.TestCase):
    def test_a_key_sent_late_withholds_the_answer_and_says_how_late(self):
        row = answer_of(late_ms=(0, 8600))
        self.assertEqual(row['answer'], pace.NO_ANSWER)
        self.assertIn('8.6 s late', row['note'])

    def test_five_seconds_late_is_on_time(self):
        self.assertEqual(answer_of(late_ms=(0, 5000))['answer'], pace.TIME)

    def test_a_later_keys_lateness_withholds_nothing(self):
        self.assertEqual(answer_of(late_ms=(0, 0, 8600))['answer'], pace.TIME)

    def test_where_the_paced_capture_has_nothing_the_next_key_is_the_one(self):
        self.assertEqual(answer_of(fresh_paced=('A', 'C'), late_ms=(0, 8600))['answer'], pace.NO_ANSWER)
        self.assertEqual(answer_of(fresh_paced=('A',), late_ms=(0, 8600))['answer'], pace.NO_ANSWER)

    def test_a_late_key_that_said_nothing_where_the_unit_would_be_is_not_passed_over(self):
        kept, fresh = page()
        kept[18176][GUIDEPUP] = [captured(GUIDEPUP, ['A', 'B', 'C'], f'w{i}') for i in range(6)]
        kept[18176][OWN] = [captured(OWN, ['A', 'C'], f'w{i}') for i in range(6)]
        silent = captured(OWN, ['A', '', 'C'], paced=True, late_ms=(0, 5500, -900))
        silent.record['capture']['transcript'] = ['A', 'C']
        self.assertEqual(pace.unit_keys(silent.capture, 'transcript', ['A', 'C'], ['A', 'B', 'C'], 1), [1])

    def test_a_capture_with_no_key_record_places_nothing(self):
        row = answer_of(record=False)
        self.assertEqual(row['answer'], pace.NO_ANSWER)
        self.assertIn('no paced key', row['note'])

    def test_one_late_capture_of_two_is_enough(self):
        kept, fresh = page()
        fresh[18176][OWN][2] = captured(OWN, ['A', 'B'], paced=True, late_ms=(0, 8600))
        self.assertEqual(pace.report(kept, fresh)[0]['units'][0]['answer'], pace.NO_ANSWER)


class KeyLateness(unittest.TestCase):
    def late(self, steps, checkpoints=PACE, marks=()):
        capture = {'diagnostics': [{'event': 'pageSettled', 'atMs': 3000, 'waitedMs': 1000}, *marks, {'event': 'walkPresses', 'atMs': 1, 'walkEndedAtMs': 1},
                                   {'event': 'ownNvdaRecord', 'atMs': 0, 'steps': [{'key': key, 'sentAtEpochMs': at} for key, at in steps]}]}
        return pace.key_lateness(capture, checkpoints)

    def test_each_key_is_due_its_share_of_the_span(self):
        self.assertEqual(self.late([('h', 3000), ('h', 4100), ('h', 5000), ('h', 5000)]), [0, 100, 0, 0])

    def test_a_run_of_typed_characters_is_one_key_call(self):
        self.assertEqual(self.late([('typed', 3000), ('typed', 3100), ('h', 4000)]), [0, 0, 0])

    def test_a_key_before_any_checkpoint_after_the_last_or_after_a_reload_is_not_placed(self):
        self.assertEqual(self.late([('h', 2500), ('h', 3000)]), [None, 0])
        self.assertEqual(self.late([('h', 62000)], PACE, [{'event': 'done', 'atMs': 5000}]), [None])
        self.assertEqual(self.late([('h', 7000)], marks=[{'event': 'pageSettled', 'atMs': 6000}]), [None])

    def test_the_checkpoint_of_a_sweep_is_found_by_its_type_and_count(self):
        points = [{'event': 'sweep', 'type': 'link', 'nth': 2, 'ageMs': 9000, 'spanMs': 0, 'keys': 0}, {'event': 'done', 'nth': 1, 'ageMs': 9500, 'spanMs': 0, 'keys': 0}]
        marks = [{'event': 'sweep', 'type': 'link', 'atMs': 4000}, {'event': 'sweep', 'type': 'heading', 'atMs': 4500}, {'event': 'sweep', 'type': 'link', 'atMs': 5000}]
        self.assertEqual(self.late([('k', 4700), ('k', 11000)], points, marks), [None, 0])


class UnitKeys(unittest.TestCase):
    def capture(self, event='readThrough'):
        return {'diagnostics': [{'event': 'pageSettled', 'atMs': 0}, {'event': 'afterPressReload', 'atMs': 500}, {'event': 'keyboardReturn', 'atMs': 3500}, {'event': event, 'atMs': 9000},
                                {'event': 'walkPresses', 'atMs': 1, 'walkEndedAtMs': 1},
                                {'event': 'ownNvdaRecord', 'atMs': 0, 'steps': [{'key': 'k', 'sentAtEpochMs': at, 'utterances': [{'phrase': p}]} for at, p in ((1000, 'a'), (2000, 'b'), (4000, 'a'), (10000, 'c'))]}]}

    def test_the_second_time_words_are_said_is_the_second_key_that_said_them(self):
        self.assertEqual(pace.unit_keys(self.capture(), 'transcript', ['a', 'b', 'a'], ['a', 'b', 'a'], 2), [2])

    def test_a_key_after_the_part_ended_is_not_in_it(self):
        self.assertEqual(pace.unit_keys(self.capture(), 'transcript', ['a', 'b', 'a'], ['a', 'b', 'a', 'c'], 3), [])

    def test_a_probes_unit_rests_on_every_key_of_its_part(self):
        self.assertEqual(pace.unit_keys(self.capture('dialogEscape'), 'escape', ['after: "x"'], ['after: "y"'], 0), [2])
        self.assertEqual(pace.unit_keys(self.capture('routeChange'), 'routeChange', [], [], 0), [0, 1, 2])

    def test_a_probes_part_begins_at_the_latest_of_its_start_marks(self):
        capture = self.capture('dialogEscape')
        capture['diagnostics'][2] = {'event': 'focusEventLog', 'atMs': 1500}
        self.assertEqual(pace.unit_keys(capture, 'escape', [], [], 0), [1, 2])

    def test_a_probe_with_no_start_mark_is_not_placed(self):
        self.assertEqual(pace.unit_keys(self.capture('focusContext'), 'focusContext', [], [], 0), [])

    def test_nothing_there_and_no_key_after_is_not_placed(self):
        self.assertEqual(pace.unit_keys(self.capture('dialogWatch'), 'transcript', ['a'], ['a'], 0), [])
        self.assertEqual(pace.unit_keys(self.capture(), 'transcript', ['a', 'b', 'a'], ['a', 'b', 'a', 'z'], 3), [])

    def test_without_the_parts_mark_nothing_is_placed(self):
        self.assertEqual(pace.unit_keys(self.capture('other'), 'transcript', ['a'], ['a'], 0), [])


class KeysWithoutAWalk(unittest.TestCase):
    def test_our_keys_are_tied_to_the_marks_by_when_the_capture_ended(self):
        capture = {'capturedAt': '1970-01-01T00:00:12.000Z', 'diagnostics': [{'event': 'done', 'atMs': 10000}, {'event': 'ownNvdaRecord', 'atMs': 10000, 'steps': [{'key': 'h', 'sentAtEpochMs': 5000}]}]}
        self.assertEqual(pace.key_records(capture), [(3000.0, 'h', [])])


class Named(unittest.TestCase):
    def test_a_file_that_names_no_unit_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'none.csv')
            with open(path, 'w') as f: f.write('port,channel,number\n')
            with self.assertRaisesRegex(SystemExit, 'names no unit'): pace.units_in(path)

    def test_the_units_of_a_file_are_the_ones_judged(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'units.csv')
            with open(path, 'w', encoding='utf-8') as f: f.write('port,channel,number,answer\n18176,transcript,0,not explained\n')
            wanted = pace.units_in(path)
        self.assertEqual(wanted, {(18176, 'transcript', 0)})
        result, _ = pace.report(*page(), wanted)
        self.assertEqual([(row['port'], row['number']) for row in result['units']], [(18176, 0)])
        self.assertEqual(pace.unfinished(result, 1), [])
        self.assertEqual(pace.unfinished(result, 2), ['1 units, not 2'])

    def test_a_page_outside_the_nine_can_be_named(self):
        kept, _ = page()
        other = {18657: kept[18176]}
        self.assertEqual([(port, number) for port, number, _ in pace.unexplained(other, {(18657, 'transcript', 1)})], [(18657, 1)])
        self.assertEqual(pace.unexplained(other), [])

    def test_the_age_of_a_route_change_is_printed(self):
        capture = {'diagnostics': [{'event': 'pageSettled', 'atMs': 1000}, {'event': 'routeChange', 'atMs': 8000}]}
        self.assertEqual(pace.age_at(capture, 'routeChange'), 7.0)


if __name__ == '__main__': unittest.main()
