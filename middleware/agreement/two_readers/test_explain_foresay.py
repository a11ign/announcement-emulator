"""A11-1137: `explain --foresay`. Every text here is made up: no captured page is committed.

`OnARecordedPage` replays a generated page of runtime/fixtures/a11-1137 and skips without NVDA's source and the emulator's virtualenv."""
import contextlib, io, json, os, subprocess, sys, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
import test_why
import why
from two_readers import explain
from two_readers.design import GUIDEPUP, OWN
from two_readers.test_explain import PORT, Case, a_record, home

MISSING_ROW = {'n': 1, 'outcome': {'outcome': 'dropped', 'by': 'a made up cause'}}


def units_row(build=test_why.BUILD, round_='made-up', port=PORT, reading='devtools-linux', channel='links', i=0, said='Made up, link'):
    return test_why.unit(i, None if said is None else 0, said, channel=channel, build=build, round_=round_, port=port, reading=reading)


class Foreseen(Case):
    """The pass's replay is stood in for: its records, its prediction and its history are made here."""
    SAID = ['Offer, link']

    def pass_(self, rows=None):
        out = os.path.join(self.folder, 'pass')
        test_why.table(out, [units_row()] if rows is None else rows)
        return out

    def replay(self, sweeper=(), said=None, failure=None):
        records = [{'kind': 'sweep', 'trigger': 'load', 'page': 1, 't': 100}]
        prediction = {'predictedSpeech': [], 'sweeps': [{'trigger': 'load', 'runtimeMs': 0, 'lists': {'links': self.SAID if said is None else said}, 'census': {'links': 1}}]}
        replayed = mock.Mock(return_value=(records, prediction, {'runtime': [], 'sweeper': list(sweeper)}), side_effect=failure)
        patches = [mock.patch.object(why, 'readings_of', return_value='readings'), mock.patch.object(why, 'replayed_page', replayed), mock.patch.object(why.reading_turn, 'wait_while_alone')]
        for patch in patches: patch.start(); self.addCleanup(patch.stop)
        return replayed

    def differing(self, *links):
        """Readers that differ: guidepup lists `links`, ours nothing."""
        self.set_of([a_record(links=list(links or ['Offer, link']))] * 3, [a_record()] * 3)

    SWEPT = [{**test_why.row(1, 'sweep:link', ['Offer', 'link'], {'walk': 'link', 'action': 1}), 'read': []}]

    def swept_rows(self):
        rows = [dict(self.SWEPT[0])]
        rows[0]['parts'] = [{**part, 'function': 'getPropertiesSpeech', 'file': 'speech/speech.py', 'line': 2051, 'element': None, 'askedBy': None} for part in rows[0]['parts']]
        return rows

    def asked(self, *args, **pass_):
        return self.run_explain('links', '0', '--foresay', self.pass_(**pass_), *args)


class AtAUnit(Foreseen):
    def test_what_foresay_says_there_and_its_history_are_added(self):
        self.differing(); self.replay(self.swept_rows())
        result, full, summary = self.asked()
        found = result['units'][0]['foresay']
        self.assertEqual((found['said'], [row['n'] for row in found['rows']], found['notes']), ('Offer, link', [1], [why.OTHER_ANSWER]))      # the table had other words
        self.assertIn('getPropertiesSpeech speech/speech.py:2051', full)
        self.assertIn("'Offer, link'", full.split('6. What Foresay says')[1])
        self.assertIn('said at this place; 1 rows of history\n  spoken: getPropertiesSpeech speech/speech.py:2051', summary)
        self.assertNotIn('Offer', summary.split('6. What Foresay says')[1].split(self.folder)[0])

    def test_a_tree_that_answers_as_the_pass_did_has_no_note(self):
        self.differing(); self.replay(self.swept_rows())
        result, _, _ = self.asked(rows=[units_row(said='Offer, link')])
        self.assertEqual(result['units'][0]['foresay']['notes'], [])

    def test_a_unit_foresay_says_nothing_of_has_what_was_dropped_near_it(self):
        self.differing(); self.replay([{**test_why.row(1, 'sweep:link', [], outcome='dropped'), 'read': []}], said=[])
        result, full, summary = self.asked(rows=[units_row(said=None)])
        found = result['units'][0]['foresay']
        self.assertEqual((found['said'], [row['n'] for row in found['rows']], found['notes']), (None, [1], [why.NOT_SAID, why.UNBOUNDED]))
        self.assertIn(why.UNBOUNDED, full)
        self.assertIn('nothing said at this place; 1 rows of history\n  dropped: ', summary)

    def test_the_words_are_placed_as_the_measure_places_them(self):
        """Foresay's list has one entry the captures have not before the unit's: its own place there is the second."""
        self.differing('First, link', 'Offer, link'); self.replay(said=['Before, link', 'First, link', 'Offer, link'])
        result, _, _ = self.run_explain('links', '1', '--foresay', self.pass_())
        self.assertEqual(result['units'][0]['foresay']['said'], 'Offer, link')

    def test_a_stop_of_the_same_words_that_moved_is_placed_where_it_moved_to(self):
        self.set_of([a_record(stops=['A, link', 'B, link', 'C, link'])] * 3, [a_record()] * 3)
        records = [test_why.record('focus', 100 + n, word) for n, word in enumerate(('B, link', 'C, link', 'A, link'))]
        prediction = {'predictedSpeech': [test_why.speech('focus', r['utterances'][0], n, n) for n, r in enumerate(records)], 'sweeps': []}
        self.replay().return_value = (records, prediction, {'runtime': [], 'sweeper': []})
        result, _, _ = self.run_explain('stops', '0', '--foresay', self.pass_())
        self.assertEqual(result['units'][0]['foresay']['said'], 'A, link')

    def test_the_newest_build_that_has_the_page_is_replayed_from_its_own_rows(self):
        self.differing(); replayed = self.replay()
        older = units_row(build=test_why.OLDER, said='Old words, link')
        rows = [older, units_row(said='Offer, link'), units_row(build='161.0.0.0', port=PORT + 1), units_row(build='162.0.0.0', reading='devtools-macos')]
        result, _, _ = self.asked(rows=rows)
        self.assertEqual(replayed.call_args.args[2]['build'], test_why.BUILD)
        self.assertNotIn(why.OTHER_ANSWER, result['units'][0]['foresay']['notes'])

    def test_a_channel_foresay_has_no_list_for_is_missing_and_nothing_is_replayed(self):
        self.set_of([a_record(transcript=['A page'])] * 3, [a_record(transcript=['Another page'])] * 3)
        replayed = self.replay()
        result, full, summary = self.run_explain('transcript', '0', '--foresay', self.pass_())
        self.assertEqual(result['units'][0]['foresay'], {'missing': explain.NO_LIST})
        for text in (full, summary): self.assertIn(f'missing: {explain.NO_LIST}', text)
        replayed.assert_not_called()

    def test_a_unit_with_no_phrase_has_no_place(self):
        self.assertEqual(explain.Foresay('nowhere', PORT).at('links', None), {'missing': explain.NO_PLACE})

    def test_a_page_the_pass_does_not_hold_is_said(self):
        self.differing(); self.replay()
        result, full, summary = self.asked(rows=[units_row(port=PORT + 1)])
        self.assertRegex(result['units'][0]['foresay']['missing'], f'holds no page on port {PORT}')
        for text in (full, summary): self.assertIn(f'missing: the table of units holds no page on port {PORT}', text)

    def test_a_table_that_is_not_there_is_said(self):
        self.differing()
        result, _, _ = self.run_explain('links', '0', '--foresay', os.path.join(self.folder, 'nowhere'))
        self.assertIn('the table of units cannot be read', result['units'][0]['foresay']['missing'])

    def test_a_replay_that_fails_is_tried_once_and_told_of_each_unit_without_its_message_on_the_terminal(self):
        self.differing('Offer, link', 'Other, link'); replayed = self.replay(failure=ValueError('quoted page words'))
        result, full, summary = self.run_explain('--foresay', self.pass_())
        self.assertEqual([u['foresay'] for u in result['units']], [{'missing': 'ValueError: quoted page words', 'shown': 'ValueError'}] * 2)
        self.assertEqual(replayed.call_count, 1)
        self.assertIn('quoted page words', full)
        self.assertNotIn('quoted page words', summary)
        self.assertIn('missing: ValueError, the full output says why\n', summary)

    def test_an_error_no_one_foresaw_costs_the_unit_nothing_and_is_not_tried_again(self):
        self.differing('Offer, link', 'Other, link'); replayed = self.replay(failure=KeyError('builds'))
        result, _, _ = self.run_explain('--foresay', self.pass_())
        self.assertEqual([('error' in u, u['foresay']['missing'], len(u['captures'])) for u in result['units']], [(False, "KeyError: 'builds'", 6)] * 2)
        self.assertEqual(replayed.call_count, 1)

    def test_an_error_after_the_replay_costs_the_unit_nothing_either(self):
        self.differing(); self.replay()
        with mock.patch.object(why, 'answer', side_effect=KeyError('rows')): result, _, _ = self.asked()
        self.assertEqual(result['units'][0]['foresay'], {'missing': "KeyError: 'rows'", 'shown': 'KeyError'})
        self.assertEqual(len(result['units'][0]['captures']), 6)


class OffByDefault(Case):
    def test_without_the_option_nothing_of_foresay_is_said_or_imported(self):
        self.set_of([a_record(links=['Offer, link'])] * 3, [a_record()] * 3)
        with mock.patch.dict(sys.modules, {'why': None}):      # an import of it would raise
            result, full, summary = self.run_explain()
        self.assertNotIn('foresay', result['units'][0])
        for text in (full, summary): self.assertNotIn('Foresay', text)


@unittest.skipUnless(test_why.HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class OnARecordedPage(Case):
    def test_the_history_of_a_stop_the_readers_differ_on(self):
        said = 'Read the news, heading, level 2, same page, link'
        with mock.patch.object(test_why, 'PORT', PORT): out, bundle = test_why.pass_of(os.path.realpath(self.folder), 'heading-link')
        test_why.table(out, [units_row(channel='stops', said=said)])
        self.set_of([a_record(stops=[said])] * 3, [a_record()] * 3)
        store = mock.MagicMock(); store.take.return_value = (bundle, 'hash')
        held = mock.MagicMock(); held.return_value.__enter__.return_value = store
        with mock.patch.object(why.bundle_store, 'held', held), mock.patch.object(why.reading_turn, 'wait_while_alone'):
            result, _, summary = self.run_explain('stops', '0', '--foresay', out)
        found = result['units'][0]['foresay']
        self.assertEqual((found['said'], found['notes']), (said, []))
        self.assertEqual([p['function'] for p in found['rows'][0]['parts']], ['getTextInfoSpeech', 'getPropertiesSpeech', 'getPropertiesSpeech', 'processAndLabelStates', 'getPropertiesSpeech'])
        self.assertNotIn('Read the news', summary)


if __name__ == '__main__': unittest.main()
