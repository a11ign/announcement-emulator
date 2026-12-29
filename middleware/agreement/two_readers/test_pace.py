"""A11-1126: each row of the answer table and what takes an answer away, on small made-up captures."""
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


def captured(reader, transcript, box='w1', paced=False, stop_reason='end', **mark):
    body = {'screenReaderBackend': reader, **({'ownPace': {}} if paced else {})}
    capture = a_capture(reader, box, body=body, transcript=transcript)
    capture.record['capture']['diagnostics'] += [{'event': 'pageSettled', 'atMs': 3000, 'waitedMs': 1000}, {'event': 'readThrough', 'atMs': 14000, 'stopReason': stop_reason}]
    if paced: capture.record['capture']['diagnostics'].append({'event': 'ownPace', 'checkpoints': mark.get('checkpoints', []), 'missing': mark.get('missing', [])})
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


if __name__ == '__main__': unittest.main()
