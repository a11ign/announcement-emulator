"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-805: the step plan of the walk the fleet made, read from its record (and only the plan: never what the walk found), and what became of the fleet's units between two scorings."""
import contextlib, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sweep_plans


def record(caps=None, marks=(), from_census=True, plan=True):
    """A capture's diagnostics as the worker writes them: the `sweepStepPlan` mark, and a `sweep` mark for each type given as `(type, prevStop, forward)`."""
    diagnostics = [{'event': 'documentReady', 'title': 'x'}]
    if plan: diagnostics.append({'event': 'sweepStepPlan', 'fromCensus': from_census, 'caps': {'heading': 23, 'link': 49, 'list': 6} if caps is None else caps, 'demand': {'link': 150}, 'totalSteps': 166})
    diagnostics += [{'event': 'sweep', 'type': t, 'prevStop': stop, 'nextStop': 'exhausted', 'forward': forward, 'found': 55, 'prevCount': 49, 'prevStopPhrase': 'x, link', 'nextStopPhrase': 'y, link', 'phrases': ['a', 'b'], 'prevTrips': 99} for t, stop, forward in marks]
    return {'status': 200, 'capture': {'diagnostics': diagnostics}}


MARKS = (('heading', 'budget', 'fromHere'), ('link', 'budget', 'fromTop'), ('list', 'exhausted', 'fromHere'), ('graphic', 'exhausted', 'tail'))


class TheStepPlanOfARecord(unittest.TestCase):
    def test_it_is_the_caps_of_the_plan_and_where_each_walk_that_stopped_on_budget_went_on(self):
        self.assertEqual(sweep_plans.step_plan(record(marks=MARKS)), {'caps': {'heading': 23, 'link': 49, 'list': 6}, 'forward': {'heading': 'fromHere', 'link': 'fromTop'}})

    def test_a_walk_that_did_not_stop_on_budget_has_no_forward_in_the_plan(self):
        self.assertEqual(sweep_plans.step_plan(record(marks=(('list', 'exhausted', 'fromHere'), ('graphic', 'cap', 'fromTop'))))['forward'], {})

    def test_a_mark_with_a_head_says_so_whatever_it_found_and_whatever_stop_sent_it_to_the_top(self):
        older = sweep_plans.step_plan(record(marks=MARKS))
        self.assertNotIn('head', older)
        for head in ('read', 'notFirst', 'unknown'):
            given = record(marks=MARKS)
            for mark in given['capture']['diagnostics']:
                if mark.get('type') in ('link', 'graphic'): mark['head'] = head
            self.assertEqual(sweep_plans.step_plan(given), {**older, 'head': {'link': True, 'graphic': True}}, head)

    def test_a_mark_with_a_meeting_says_so_with_the_pages_count_of_the_type_and_never_what_the_walks_found(self):
        given = record(marks=MARKS)
        for mark in given['capture']['diagnostics']:
            if mark['event'] == 'sweepStepPlan': mark['census'] = {'heading': 40, 'link': 181, 'formField': 4}
            if mark.get('type') in ('link', 'graphic'): mark['meeting'] = {'met': True, 'run': 10, 'rowsRemoved': 3, 'maybeRepeated': []}
        self.assertEqual(sweep_plans.step_plan(given), {**sweep_plans.step_plan(record(marks=MARKS)), 'meet': {'link': 181, 'graphic': None}})

    def test_a_record_with_no_plan_from_the_census_has_none(self):
        for missing in (record(plan=False), record(from_census=False), record(caps={}), {}, None, {'capture': None}, {'capture': {'diagnostics': None}}): self.assertIsNone(sweep_plans.step_plan(missing), missing)

    def test_it_is_the_same_when_every_phrase_step_and_count_in_the_record_is_changed(self):
        base = sweep_plans.step_plan(record(marks=MARKS))
        changed = record(marks=MARKS)
        for mark in changed['capture']['diagnostics']:
            if mark['event'] == 'sweep': mark.update(found=1, prevCount=2, prevStopPhrase='other, link', nextStopPhrase='', phrases=[], prevTrips=7, nextSteps=3, prevSteps=1)
            if mark['event'] == 'sweepStepPlan': mark.update(demand={}, totalSteps=1, census={'link': 1})
        changed['capture']['structure'] = {'links': ['a, link']}
        self.assertEqual(sweep_plans.step_plan(changed), base)

    def test_a_cap_that_is_no_whole_number_is_not_a_cap(self):
        self.assertEqual(sweep_plans.step_plan(record(caps={'link': 49, 'list': '6', 'heading': True, 'frame': -1, 'graphic': 2.5}))['caps'], {'link': 49})

    def test_a_forward_the_record_does_not_say_is_not_made_up(self):
        self.assertEqual(sweep_plans.step_plan(record(marks=(('link', 'budget', None),)))['forward'], {})

    def test_a_mark_whose_type_is_no_name_is_left_out(self):
        odd = record(marks=(('link', 'budget', 'fromHere'),)); odd['capture']['diagnostics'].append({'event': 'sweep', 'type': ['link'], 'prevStop': 'budget', 'forward': 'fromTop'})
        self.assertEqual(sweep_plans.step_plan(odd)['forward'], {'link': 'fromHere'})

    def test_the_first_mark_of_a_type_decides(self):
        self.assertEqual(sweep_plans.step_plan(record(marks=(('link', 'budget', 'fromHere'), ('link', 'budget', 'fromTop'))))['forward'], {'link': 'fromHere'})


class WhetherTheModelMakesTheWalk(unittest.TestCase):
    PLAN = {'caps': {'link': 3}, 'forward': {'link': 'fromTop', 'heading': 'fromBottom'}}

    def test_a_walk_the_record_names_and_the_model_makes_is_followed(self):
        self.assertTrue(sweep_plans.walks_forward(self.PLAN, 'links', {'prev': 'budget', 'next': 'exhausted'}))
        self.assertTrue(sweep_plans.walks_forward({'caps': {}, 'forward': {'link': 'fromHere'}}, 'links', {'prev': 'budget', 'next': 'x'}))

    def test_a_walk_the_model_does_not_make_is_not(self):
        self.assertFalse(sweep_plans.walks_forward(self.PLAN, 'headings', {'prev': 'budget', 'next': 'exhausted'}))

    def test_a_record_that_says_nothing_of_the_walk_after_a_budget_stop_is_not_followed(self):
        self.assertFalse(sweep_plans.walks_forward(self.PLAN, 'graphics', {'prev': 'budget', 'next': 'exhausted'}))

    def test_a_list_that_did_not_stop_on_budget_going_back_has_no_forward_walk_to_know(self):
        self.assertTrue(sweep_plans.walks_forward(self.PLAN, 'graphics', {'prev': 'exhausted', 'next': 'budget'}))


class ThePlansOfAPagesFile(unittest.TestCase):
    def test_each_page_with_a_plan_is_keyed_by_the_address_the_browser_opens_and_the_first_record_with_one_is_taken(self):
        pages = {'sample': [{'url': 'http://10.0.0.1:18600/', 'address': 'http://capture-host:18600/'}, {'address': 'http://10.0.0.1:18601/'}, {'url': 'http://10.0.0.1:18602/', 'address': 'x'}]}
        records = {'http://10.0.0.1:18600/': [record(plan=False), record(caps={'link': 5}), record(caps={'link': 6})], 'http://10.0.0.1:18601/': [record(caps={'link': 7})], 'http://10.0.0.1:18602/': [record(plan=False)]}
        found = sweep_plans.plans_for(pages, lambda page: records[page.get('url') or page['address']])
        self.assertEqual(found, {'http://10.0.0.1:18600/': {'caps': {'link': 5}, 'forward': {}}, 'http://10.0.0.1:18601/': {'caps': {'link': 7}, 'forward': {}}})


def unit(address, channel, i, kind='fleet-vs-passive', ok=True): return {'address': address, 'channel': channel, 'i': i, 'kind': kind, 'ok': ok}


class WhatBecameOfTheUnits(unittest.TestCase):
    A = 'http://x/a'

    def counts(self, before, after): return sweep_plans.moves({'rows': before}, {'rows': after})[0]

    def test_each_outcome_is_counted_for_its_channel(self):
        before = [unit(self.A, 'links', 0, ok=False), unit(self.A, 'links', 1, ok=False), unit(self.A, 'links', 2, ok=True), unit(self.A, 'links', 3, ok=True), unit(self.A, 'links', 4, ok=False), unit(self.A, 'links', 5, ok=True),
                  unit(self.A, 'headings', 0, ok=True)]
        after = [unit(self.A, 'links', 0, ok=True), unit(self.A, 'links', 1, ok=False), unit(self.A, 'links', 2, ok=True), unit(self.A, 'links', 3, ok=False), unit(self.A, 'links', 4, 'unfinished-sweep', ok=False),
                 unit(self.A, 'links', 5, 'unfinished-sweep', ok=True), unit(self.A, 'headings', 0, ok=True)]
        found = self.counts(before, after)
        self.assertEqual(dict(found['links']), {'became agreed': 1, 'stayed missed': 1, 'stayed agreed': 1, 'became missed': 1, 'left the comparison, was missed': 1, 'left the comparison, was agreed': 1})
        self.assertEqual(dict(found['headings']), {'stayed agreed': 1})

    def test_a_unit_that_joined_the_comparison_is_counted_and_one_that_was_in_neither_is_not(self):
        before = [unit(self.A, 'links', 0, 'unfinished-sweep', ok=False), unit(self.A, 'links', 1, 'unfinished-sweep'), unit(self.A, 'links', 2, 'page-state')]
        after = [unit(self.A, 'links', 0, ok=True), unit(self.A, 'links', 1, ok=False), unit(self.A, 'links', 2, 'page-state')]
        self.assertEqual(dict(self.counts(before, after)['links']), {'joined the comparison, agreed': 1, 'joined the comparison, missed': 1})

    def test_rows_of_the_other_kinds_are_not_units_and_a_unit_is_matched_by_page_channel_and_index(self):
        before = [unit(self.A, 'links', 0, ok=False), unit('http://x/b', 'links', 0, ok=True), unit(self.A, 'links', 0, 'fleet-vs-fleet', ok=True), unit(self.A, 'links', 1, 'passive-vs-passive', ok=True)]
        after = [unit(self.A, 'links', 0, ok=True), unit('http://x/b', 'links', 0, ok=True)]
        self.assertEqual(dict(self.counts(before, after)['links']), {'became agreed': 1, 'stayed agreed': 1})

    def test_the_figure_before_and_after_is_given_with_every_unit_that_left_counted_as_missed(self):
        before = {'rows': [unit(self.A, 'links', i, ok=ok) for i, ok in enumerate((False, False, True, True))]}
        after = {'rows': [unit(self.A, 'links', 0, 'unfinished-sweep', ok=True), unit(self.A, 'links', 1, 'unfinished-sweep', ok=True), unit(self.A, 'links', 2, ok=True), unit(self.A, 'links', 3, ok=True)]}
        self.assertEqual((sweep_plans.figure(before, False), sweep_plans.figure(after, False)), ((2, 4), (2, 2)))      # as measured: 50.0% before, 100.0% after, by leaving two units out
        self.assertEqual((sweep_plans.figure(before, True), sweep_plans.figure(after, True)), ((2, 4), (2, 4)))      # with those two counted as missed: the same
        text = sweep_plans.counts_text(before, after)
        self.assertIn('left the comparison, was missed 2', text)
        self.assertIn('figure as measured: 2 of 4 = 50.0% -> 2 of 2 = 100.0%', text)
        self.assertIn('figure with every unit that left the comparison counted as missed: 2 of 4 = 50.0% -> 2 of 4 = 50.0%', text)

    def test_a_page_with_a_unit_that_became_missed_is_named(self):
        text = sweep_plans.counts_text({'rows': [unit(self.A, 'links', 0, ok=True)]}, {'rows': [unit(self.A, 'links', 0, ok=False)]})
        self.assertIn('became missed 1', text); self.assertIn(f'pages with a unit that became missed or left the comparison agreed: 1: {self.A}', text)

    def test_two_scorings_that_agree_say_that_nothing_moved(self):
        rows = {'rows': [unit(self.A, 'links', 0, ok=False), unit(self.A, 'links', 1, 'unfinished-sweep')]}
        text = sweep_plans.counts_text(rows, rows)
        self.assertIn('all channels: stayed missed 1', text); self.assertIn('pages with a unit that became missed or left the comparison agreed: 0', text)

    def test_the_command_reads_two_agreement_files(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for name, rows in (('before.json', [unit(self.A, 'links', 0, ok=False)]), ('after.json', [unit(self.A, 'links', 0, ok=True)])):
                paths.append(os.path.join(d, name))
                with open(paths[-1], 'w') as f: json.dump({'status': {}, 'rows': rows}, f)
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(sweep_plans.main(['counts', *paths]), 0)
        self.assertIn('all channels: became agreed 1', out.getvalue())


if __name__ == '__main__': unittest.main()
