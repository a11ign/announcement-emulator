"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_diff.py'   (from the repository root)

A11-740: the tool that says which pages and classes two readings of the same pages differ in, and the cause of each page's difference. Built from two tiny readings: a table of units each, and the records of a worker each."""
import contextlib, io, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reading_diff as rd

BUILD = '160.0.8195.19'


def unit(port, i, cls, channel='stops', in_figure=True, words='a', build=BUILD):
    return {'round': 'r', 'build': build, 'port': port, 'channel': channel, 'i': i, 'class': cls, 'in_figure': in_figure, 'foresay_text': words, 'fleet_text_1': 'a', 'fleet_text_2': 'a'}


def table(rows): return {(r['round'], r['build'], r['port'], r['channel'], r['i']): r for r in rows}


def write_units(out, rows):
    os.makedirs(os.path.join(out, 'units'))
    with open(os.path.join(out, rd.UNITS), 'w', encoding='utf-8') as f:
        for row in rows: f.write(json.dumps(row) + '\n')
    return out


def write_records(readings, batch, worker, records):
    folder = os.path.join(readings, BUILD, 'batches', batch); os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f'records-{worker}.json'), 'w', encoding='utf-8') as f: json.dump(records, f)


def sweep(url, ended_by='quiet', nodes=100, tree_at=0, marks=('exhausted', 'exhausted'), **more):
    return {'kind': 'sweep', 'url': url, 't': 0, 'treeAt': tree_at, 'trigger': 'load', 'endedBy': ended_by, 'tree': {'nodes': nodes, 'content': nodes}, 'lists': {'links': ['x']}, 'stops': {'link': list(marks)}, **more}


def focus(url, name, text, repeat='a', stays=False):
    return {'kind': 'speech', 'cause': 'focus', 'url': url, 'text': text, 'node': {'role': 'link', 'name': name}, 'repeatFocus': repeat, 'focusGeometry': {'staysOffScreen': stays}}


URL = 'http://192.168.1.108:18111/'


class TheUnits(unittest.TestCase):
    def setUp(self):
        self.a = table([unit(18111, 0, 'agree'), unit(18111, 1, 'chromium build, stops', words='x'), unit(18111, 2, 'agree'), unit(18112, 0, 'agree'), unit(18112, 1, 'agree', in_figure=False)])
        self.b = table([unit(18111, 0, 'agree'), unit(18111, 1, 'agree'), unit(18111, 2, 'unexplained, stops'), unit(18112, 0, 'agree'), unit(18112, 1, 'unexplained, stops', in_figure=False)])

    def test_only_a_page_with_a_unit_that_changed_class_is_listed(self):
        self.assertEqual(sorted(rd.compare_units(self.a, self.b)), [18111])

    def test_each_unit_that_moved_is_counted_from_its_class_to_its_class(self):
        page = rd.compare_units(self.a, self.b)[18111]
        self.assertEqual(dict(page['moved']), {('chromium build, stops', 'agree'): 1, ('agree', 'unexplained, stops'): 1})

    def test_the_classes_of_a_page_on_each_side_count_the_units_in_the_figure_only(self):
        page = rd.compare_units(self.a, self.b)[18111]
        self.assertEqual((dict(page['a']), dict(page['b'])), ({'agree': 2, 'chromium build, stops': 1}, {'agree': 2, 'unexplained, stops': 1}))

    def test_a_unit_that_moved_and_says_other_words_is_counted_apart(self):
        self.assertEqual(rd.compare_units(self.a, self.b)[18111]['words'], 1)

    def test_a_unit_that_is_in_the_figure_on_one_side_only_has_moved(self):
        a, b = table([unit(18111, 0, 'agree')]), table([unit(18111, 0, 'agree', in_figure=False)])
        self.assertEqual(dict(rd.compare_units(a, b)[18111]['moved']), {('agree', rd.NO_CLASS): 1})

    def test_the_report_gives_the_figure_of_each_side_and_the_pages_by_the_units_that_moved(self):
        lines = rd.units_report(self.a, self.b)
        self.assertEqual(lines[:2], ['A: 3 of 4 units agree = 75.0%', 'B: 3 of 4 units agree = 75.0%'])
        self.assertEqual(lines[4], '2 units changed class, on 1 pages')
        self.assertIn('  page 18111: 2 units moved (1 with other words on one side)', lines)

    def test_the_report_prints_no_words_of_a_page(self):
        a, b = table([unit(18111, 0, 'agree', words='a third party speaks')]), table([unit(18111, 0, 'unexplained, stops', words='and another speaks')])
        self.assertNotRegex('\n'.join(rd.units_report(a, b)), 'speaks')      # counts and classes only: the unit's words are in no line (ADR 0047)

    def test_a_page_that_is_left_out_and_is_in_the_figure_is_said(self):
        a, b = table([unit(18143, 0, 'agree'), unit(18321, 0, 'agree', in_figure=False)]), table([unit(18111, 0, 'agree')])
        lines = rd.units_report(a, b)
        self.assertIn('A: pages 18143, 18321, 18115 left out: NOT left out, in the figure: 18143', lines)
        self.assertIn('B: pages 18143, 18321, 18115 left out: none of them is in the figure', lines)

    def test_the_units_of_a_build_are_read_from_the_table_of_an_out_dir(self):
        with tempfile.TemporaryDirectory() as d:
            write_units(d, [unit(18111, 0, 'agree'), unit(18111, 0, 'agree', build='159.0.8154.6')])
            self.assertEqual(len(rd.read_units(d)), 2)
            self.assertEqual([k[1] for k in rd.read_units(d, BUILD)], [BUILD])


class TheCause(unittest.TestCase):
    def cause(self, a, b): return rd.cause_of(a, b)
    def detail(self, a, b): return rd.detail_of(a, b)

    def test_a_sweep_that_ended_at_a_deadline_in_either_reading_is_a_sweep_deadline(self):
        self.assertEqual(self.cause([sweep(URL)], [sweep(URL, marks=('exhausted', 'deadline'))]), 'sweep deadline')

    def test_a_reading_that_ran_out_of_time_in_either_reading_is_the_cause_before_the_sweeps_it_took_with_it(self):
        ran_out = sweep(URL, marks=('deadline', 'deadline'), readThrough={'stop': 'deadline', 'steps': 90})
        self.assertEqual(self.cause([sweep(URL)], [ran_out]), 'read-through deadline')
        self.assertEqual(self.cause([ran_out], [sweep(URL)]), 'read-through deadline')

    def test_the_reading_of_a_planned_sweep_that_ran_out_of_time_is_a_read_through_deadline(self):
        self.assertEqual(self.cause([sweep(URL)], [sweep(URL, planned={'readThrough': {'stop': 'deadline', 'steps': 90}})]), 'read-through deadline')

    def test_a_walk_of_a_planned_sweep_that_ended_at_a_deadline_is_a_sweep_deadline(self):
        cut = sweep(URL, planned={'walks': {'link': {'prevStop': 'deadline', 'nextStop': 'exhausted'}}})
        self.assertEqual(self.cause([sweep(URL)], [cut]), 'sweep deadline')

    def test_a_reading_that_ended_on_its_steps_is_no_deadline(self):
        self.assertEqual(self.cause([sweep(URL, readThrough={'stop': 'maxSteps', 'steps': 600})], [sweep(URL, marks=('exhausted', 'deadline'))]), 'sweep deadline')

    def test_a_state_that_ended_by_the_quiet_in_one_reading_and_at_the_end_in_the_other_is_the_state_quiet(self):
        self.assertEqual(self.cause([sweep(URL, 'quiet')], [sweep(URL, 'finish')]), 'state quiet')

    def test_a_page_swept_a_different_number_of_times_is_the_state_quiet(self):
        self.assertEqual(self.cause([sweep(URL), sweep(URL, late={'quietNodes': 3})], [sweep(URL)]), 'state quiet')

    def test_a_state_swept_from_a_tree_of_other_content_when_it_ended_the_same_way_is_the_tree_s_content(self):
        self.assertEqual(self.cause([sweep(URL, nodes=100)], [sweep(URL, nodes=101)]), 'tree content')

    def test_a_state_swept_from_a_tree_that_was_read_much_later_is_the_state_quiet(self):
        self.assertEqual(self.cause([sweep(URL, nodes=100, tree_at=0)], [sweep(URL, nodes=101, tree_at=22000)]), 'state quiet')

    def test_the_same_tree_that_listed_other_things_is_other(self):
        self.assertEqual(self.cause([sweep(URL)], [{**sweep(URL), 'lists': {'links': ['y']}}]), 'other')

    def test_a_sweep_nobody_waited_for_is_the_sweep_wait(self):
        waiting = {'kind': 'error', 'message': 'no sweep result came within 300 s: the sweeper is ended'}
        self.assertEqual(self.cause([sweep(URL), waiting], [sweep(URL)]), 'sweep wait')

    def test_focus_moves_to_other_elements_are_the_page_s_behaviour_and_not_foresay_s(self):
        a = [sweep(URL), focus(URL, 'One', 'One, link'), focus(URL, 'Two', 'Two, link')]
        b = [sweep(URL), focus(URL, 'One', 'One, link'), focus(URL, 'Three', 'Three, link')]
        self.assertEqual((self.cause(a, b), self.detail(a, b)), ('other', 'page behaviour'))
        self.assertIn(self.detail(a, b), rd.BROWSER_PAGE)

    def test_the_same_elements_said_in_other_words_are_the_settling_of_a_focus_move(self):
        a = [sweep(URL), focus(URL, 'One', 'One, link')]
        b = [sweep(URL), focus(URL, 'One', 'One, link, off screen')]
        self.assertEqual(self.cause(a, b), 'settle / await / late focus')

    def test_the_same_words_and_a_tree_that_said_the_element_stays_off_the_screen_are_the_tree_in_force(self):
        a = [sweep(URL), focus(URL, 'One', 'One, link', stays=False)]
        b = [sweep(URL), focus(URL, 'One', 'One, link', stays=True)]
        self.assertEqual((self.cause(a, b), self.detail(a, b)), ('other', 'tree in force'))

    def test_an_event_that_got_no_node_in_one_reading_is_a_lost_snapshot(self):
        lost = {'kind': 'lost', 'cause': 'no-node', 'event': 'focusin', 'url': URL}
        self.assertEqual(self.cause([sweep(URL), lost], [sweep(URL)]), 'lost snapshot')

    def test_an_event_the_browser_called_ignored_in_one_reading_only_is_the_page_s_behaviour(self):
        ignored = {'kind': 'lost', 'cause': 'ignored', 'event': 'focusin', 'url': URL}
        self.assertEqual((self.cause([sweep(URL), ignored], [sweep(URL)]), self.detail([sweep(URL), ignored], [sweep(URL)])), ('other', 'ignored element'))

    def test_two_readings_that_say_the_same_have_no_cause_but_other(self):
        self.assertEqual(self.cause([sweep(URL), focus(URL, 'One', 'One, link')], [sweep(URL), focus(URL, 'One', 'One, link')]), 'other')

    def test_every_cause_it_names_is_of_the_plans_closed_list(self):
        self.assertEqual(rd.CAUSES, ('sweep deadline', 'read-through deadline', 'state quiet', 'settle / await / late focus', 'drain limit', 'sweep wait', 'tree content', 'event order', 'lost snapshot', 'other'))
        self.assertEqual(set(rd.BROWSER_PAGE) - set(rd.CAUSES), {'page behaviour', 'tree in force', 'ignored element'})      # these are details beside an `other`, never causes
        scenarios = [([sweep(URL)], [sweep(URL, marks=('exhausted', 'deadline'))]), ([sweep(URL)], []),
                     ([sweep(URL), focus(URL, 'One', 'One, link')], [sweep(URL), focus(URL, 'Two', 'Two, link')]),
                     ([sweep(URL), focus(URL, 'One', 'One, link', stays=False)], [sweep(URL), focus(URL, 'One', 'One, link', stays=True)]),
                     ([sweep(URL), focus(URL, 'One', 'One, link')], [sweep(URL), focus(URL, 'One', 'One, link, off screen')]),
                     ([sweep(URL), {'kind': 'lost', 'cause': 'no-node', 'event': 'focusin', 'url': URL}], [sweep(URL)]),
                     ([sweep(URL), {'kind': 'lost', 'cause': 'ignored', 'event': 'focusin', 'url': URL}], [sweep(URL)]), ([sweep(URL)], [sweep(URL)])]
        self.assertTrue({self.cause(a, b) for a, b in scenarios} <= set(rd.CAUSES))


class TheCommand(unittest.TestCase):
    def test_records_of_every_worker_are_grouped_by_the_page_they_name(self):
        with tempfile.TemporaryDirectory() as d:
            write_records(d, 'pages-000', 0, [sweep(URL), {'kind': 'sweep', 'url': 'http://192.168.1.108:18112/'}, {'kind': 'start'}])
            write_records(d, 'pages-001', 1, [focus(URL, 'One', 'One, link')])
            records = rd.read_records(d, BUILD)
            self.assertEqual({port: len(found) for port, found in records.items()}, {18111: 2, 18112: 1})

    def test_the_causes_command_names_a_cause_for_each_page_that_moved(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, 'a'), os.path.join(d, 'b')
            write_units(os.path.join(a, 'out'), [unit(18111, 0, 'chromium build, stops')]); write_units(os.path.join(b, 'out'), [unit(18111, 0, 'agree')])
            write_records(os.path.join(a, 'readings'), 'pages-000', 0, [sweep(URL, 'finish')]); write_records(os.path.join(b, 'readings'), 'pages-000', 0, [sweep(URL, 'quiet')])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(rd.main(['causes', os.path.join(a, 'out'), os.path.join(a, 'readings'), os.path.join(b, 'out'), os.path.join(b, 'readings'), '--build', BUILD]), 0)
            self.assertIn('page 18111:    1 units moved, cause: state quiet', out.getvalue())
            self.assertIn('     1  state quiet', out.getvalue())


def said(text, cause='focus', repeat=None):
    return {'kind': 'speech', 'cause': cause, 'url': URL, 'text': text, 'node': {'role': 'link', 'name': 'n'}, **({} if repeat is None else {'repeatFocus': repeat})}


def swept(*links, trigger='load'): return sweep(URL, trigger=trigger) | {'trigger': trigger, 'lists': {'links': list(links), 'frames': []}}


def heard(*lines): return [said(line) for line in lines]


def verdict_of(*readings):
    """The verdict of one page from the records of two readings, or of two of each side."""
    sides = [('before', list(readings[:2]))] + ([('after', list(readings[2:]))] if readings[2:] else [])
    return rd.judge(sides)[0]


class Spoken(unittest.TestCase):
    def test_four_alike_are_the_same(self):
        one = heard('a', 'b') + [swept('x')]
        self.assertEqual(verdict_of(one, one, one, one), 'same')

    def test_a_line_that_both_readings_of_a_side_hold_and_neither_of_the_other_differs(self):
        self.assertEqual(verdict_of(heard('a'), heard('a'), heard('b'), heard('b')), 'differs')

    def test_a_change_is_told_beside_a_line_that_comes_and_goes(self):
        self.assertEqual(verdict_of(heard('old', 'noise'), heard('old'), heard('new', 'noise'), heard('new')), 'differs')

    def test_a_page_that_says_another_line_in_each_reading_is_unsteady(self):
        self.assertEqual(verdict_of(heard('a', '1'), heard('a', '2'), heard('a', '3'), heard('a', '4')), 'unsteady')

    def test_a_side_that_differs_from_itself_and_once_reads_as_the_other_is_unsteady(self):
        self.assertEqual(verdict_of(heard('a'), heard('b'), heard('a'), heard('a')), 'unsteady')
        self.assertEqual(verdict_of(heard('a'), heard('a'), heard('a'), heard('b')), 'unsteady')

    def test_the_same_lines_in_another_order_differ_only_where_each_side_reads_alike(self):
        ab, ba = heard('a', 'b'), heard('b', 'a')
        self.assertEqual(verdict_of(ab, ab, ba, ba), 'differs')
        self.assertEqual(verdict_of(ab, ba, ba, ba), 'unsteady')
        self.assertEqual(verdict_of(ab, ab, ab, ba), 'unsteady')

    def test_how_often_a_line_is_said_counts(self):
        self.assertEqual(verdict_of(heard('a'), heard('a'), heard('a', 'a'), heard('a', 'a')), 'differs')

    def test_what_nvda_tab_says_is_a_told_line(self):
        x, y = [said('a', repeat='level 1')], [said('a', repeat='level 2')]
        self.assertEqual(verdict_of(x, x, y, y), 'differs')

    def test_a_cause_of_speech_is_its_own_kind(self):
        self.assertEqual(rd.told_lines([said('a', 'live'), said('b', 'typed')]), {'live': ['a'], 'typed': ['b'], 'order': ['live', 'typed']})

    def test_the_order_in_which_causes_followed_each_other_is_told(self):
        first, second = [said('a'), said('b', 'live')], [said('b', 'live'), said('a')]
        self.assertEqual(verdict_of(first, first, second, second), 'differs')
        self.assertEqual(verdict_of(first, second), 'unsteady')

    def test_the_lists_are_those_of_the_last_load_sweep(self):
        records = [swept('first'), swept('second'), swept('of a state', trigger='state')]
        self.assertEqual(rd.told_lines(records), {rd.SWEPT: ['made'], 'links': ['second'], 'frames': []})

    def test_a_reading_without_the_load_sweep_is_not_alike_with_empty_lists(self):
        empty = heard('a') + [swept()]
        self.assertEqual(verdict_of(empty, heard('a')), 'unsteady')

    def test_a_page_missing_from_a_reading_is_named_and_never_the_same(self):
        verdict, lines = rd.judge([('before', [heard('a'), heard('a')]), ('after', [heard('a'), []])])
        self.assertEqual((verdict, lines), ('missing', ['not in: after 2']))

    def test_records_that_told_nothing_are_a_missing_page(self):
        lost = [{'kind': 'lost', 'url': URL}]
        self.assertEqual(verdict_of(lost, lost), 'missing')

    def test_two_readings_of_one_code_are_the_same_or_unsteady(self):
        self.assertEqual(verdict_of(heard('a'), heard('a')), 'same')
        verdict, lines = rd.judge([('before', [heard('a'), heard('b')])])
        self.assertEqual(verdict, 'unsteady')
        self.assertEqual(lines, ['before 1 against 2: focus 1; cause: settle / await / late focus'])

    def test_the_lines_of_either_reading_are_counted(self):
        self.assertEqual(rd.lines_differing(['a'], ['a', 'b', 'c']), 2)
        self.assertEqual(rd.lines_differing(['a', 'b', 'c'], ['a']), 2)

    def test_a_cause_with_a_detail_is_named_with_it(self):
        other = [focus(URL, 'another element', 'b')]
        _, lines = rd.judge([('before', [[focus(URL, 'one element', 'a')], other])])
        self.assertTrue(lines[0].endswith('cause: other (page behaviour)'), lines[0])

    def test_a_silent_move_to_another_element_is_the_pages_and_not_the_tree_in_force(self):
        button, document = [focus(URL, 'a button', '', repeat='button')], [focus(URL, 'the document', '', repeat='document')]
        self.assertEqual(rd.diagnosis(button, document), ('other', 'page behaviour'))

    def test_two_readings_with_no_after_side_cannot_differ(self):
        self.assertEqual(verdict_of(heard('a'), heard('b')), 'unsteady')

    def test_an_unsteady_side_is_named_with_its_kinds_and_cause(self):
        both = heard('a') + [swept('x', 'y')]
        _, lines = rd.judge([('before', [both, both]), ('after', [both, heard('a') + [swept('x')]])])
        self.assertEqual(lines, ['after 1 against 2: links 1; cause: other'])

    def test_a_page_that_differs_is_named_with_what_tells_the_sides_apart(self):
        _, lines = rd.judge([('before', [heard('a'), heard('a')]), ('after', [heard('b'), heard('b')])])
        self.assertEqual(lines, ['before against after: focus 2; cause: settle / await / late focus'])


class SpokenCommand(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup); self.root = temporary.name

    def reading(self, name, pages):
        """A readings folder of pages {port: lines said}."""
        folder = os.path.join(self.root, name)
        for port, lines in pages.items():
            url = f'http://192.168.1.108:{port}/'
            write_records(folder, f'pages-{port}', 0, [said(line) | {'url': url} for line in lines])
        return folder

    def run_spoken(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(rd.main(['spoken', *args, '--build', BUILD]), 0)
        return out.getvalue().splitlines()

    def test_every_page_gets_its_verdict_and_no_word_of_a_page_is_printed(self):
        before = {18111: ['Secret words'], 18112: ['Old words'], 18113: ['One'], 18114: ['Here']}
        after = {18111: ['Secret words'], 18112: ['New words'], 18113: ['Two']}
        lines = self.run_spoken('--before', self.reading('b1', before), self.reading('b2', before), '--after', self.reading('a1', after), self.reading('a2', after | {18113: ['One']}))
        self.assertEqual([line for line in lines if line.startswith('page ')], ['page 18111: same', 'page 18112: differs', 'page 18113: unsteady', 'page 18114: missing'])
        self.assertEqual(lines[-1], '4 pages: 1 same, 1 unsteady, 1 differs, 1 missing')
        for word in ('Secret', 'Old', 'New', 'One', 'Two', 'Here'): self.assertNotIn(word, '\n'.join(lines))

    def test_before_alone_reports_two_readings_of_one_code(self):
        lines = self.run_spoken('--before', self.reading('b1', {18111: ['a']}), self.reading('b2', {18111: ['b']}))
        self.assertEqual(lines[0], 'page 18111: unsteady')
        self.assertEqual(lines[-1], '1 pages: 0 same, 1 unsteady, 0 differs, 0 missing')

    def test_spoken_needs_a_before_side(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as ended: rd.main(['spoken', '--build', BUILD])
        self.assertEqual(ended.exception.code, 2)

    def test_a_folder_given_twice_ends_the_run(self):
        read = self.reading('b1', {18111: ['a']})
        with self.assertRaises(SystemExit) as ended: rd.main(['spoken', '--before', read, os.path.join(read, '.'), '--build', BUILD])
        self.assertIn('twice', str(ended.exception.code))

    def test_what_is_said_at_another_address_belongs_to_the_port_of_its_page(self):
        here, gone = {'url': 'http://192.168.1.108:18149/', 'page': 7}, {'url': 'https://example.org/', 'page': 7}
        for name, after_leaving in (('b1', 'one'), ('b2', 'two')): write_records(os.path.join(self.root, name), 'pages-0', 0, [said('a') | here, said(after_leaving) | gone])
        lines = self.run_spoken('--before', os.path.join(self.root, 'b1'), os.path.join(self.root, 'b2'))
        self.assertEqual(lines[0], 'page 18149: unsteady')

    def test_speech_that_no_port_can_be_given_to_is_named(self):
        for name in ('b1', 'b2'):
            write_records(os.path.join(self.root, name), 'pages-0', 0, [said('a') | {'page': 1}, said('words') | {'url': 'https://example.org/', 'page': 2}, {'kind': 'observe', 'url': '', 'page': 3}])
        lines = self.run_spoken('--before', os.path.join(self.root, 'b1'), os.path.join(self.root, 'b2'))
        named = [line for line in lines if line.startswith('not compared: page 2 of ')]
        self.assertEqual(len(named), 2)
        self.assertEqual([line for line in lines if line.startswith('not compared: page 3 ')], [])
        self.assertNotIn('words', '\n'.join(lines))

    def test_a_folder_with_no_page_of_the_build_ends_the_run(self):
        read = self.reading('b1', {18111: ['a']}); empty = os.path.join(self.root, 'none')
        with self.assertRaises(SystemExit) as ended: rd.main(['spoken', '--before', read, empty, '--build', BUILD])
        self.assertIn(empty, str(ended.exception.code))

if __name__ == '__main__': unittest.main()
