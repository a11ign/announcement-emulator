"""A11-1299: strict agreement and the lines beside it, on rows made up for the purpose and on exam 8's committed counts.

    cd middleware/agreement && python3 -m unittest test_strict_agreement"""
import contextlib, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring          # noqa: E402,F401
import dev_loop                  # noqa: E402
import lost_pages                # noqa: E402
import measure                   # noqa: E402
import strict_agreement as strict      # noqa: E402
from paths import DOWNLOADS      # noqa: E402  (runtime-nvda picks its modules by this line, where NVDA's source is and no test may skip)

EXAM_8 = os.path.join(HERE, '..', 'results', 'production-exam-8')
BUILD, LINUX = '160.0.8195.19', 'devtools-linux'
NO_MADE_UP = os.path.join(HERE, 'no such figure.json')
HAVE = (DOWNLOADS / 'nvda-src' / 'source').is_dir()


def page(n): return f'http://capture-host:{n}/'


def unit(n=1, channel='links', i=0, ok=True, kind='fleet-vs-passive', expected='Home, link', predicted=None, **extra):
    return {'address': page(n), 'channel': channel, 'i': i, 'ok': ok, 'kind': kind, 'expected': expected, 'predicted': expected if ok and predicted is None else predicted, **extra}


def compared(**extra): return {'status': lost_pages.COMPARED, 'extra': {}, **extra}


def reading(rows, status=None):
    return {'rows': rows, 'status': status if status is not None else {r['address']: compared() for r in rows}}


def blocks(*agreements, label='development'):
    return strict.blocks_of([(f'round-{n}', label, {BUILD: {LINUX: strict.count_reading(a)}}) for n, a in enumerate(agreements)])


def text(agreement): return strict.report('', blocks(agreement))


def load(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as f: return json.load(f)


class Exam8(unittest.TestCase):
    """The exam's committed files: each page's units and matches (page-counts.json) and the units kept out of the figure (coverage.json). The rows are made up to have those counts; their words are not the exam's."""

    def counted(self, build):
        pages = load(EXAM_8, 'held-out', build, LINUX, 'page-counts.json')
        coverage = load(EXAM_8, 'coverage.json')
        rows = [{'address': a, 'channel': 'links', 'i': i, 'ok': i < c['agreed'], 'kind': 'fleet-vs-passive', 'expected': 'x', 'predicted': 'x' if i < c['agreed'] else None} for a, c in pages.items() for i in range(c['units'])]
        rows += [{'address': g['page'], 'channel': g['channel'], 'i': -1 - n, 'ok': False, 'kind': g['kind'], 'expected': 'x', 'predicted': None}
                 for g in coverage['groups'] if g['reading'] == build for n in range(g['units'])]
        return strict.count_reading(reading(rows))

    def test_build_160_has_99_compared_misses_21_of_44_pages_without_one_and_98_2_percent_strict(self):
        c = self.counted(BUILD)
        self.assertEqual((c['compared'] - c['matched'], c['pagesNoMiss'], c['pages'], c['pagesNoMissWhole']), (99, 21, 44, 18))
        lines = '\n'.join(strict.figure_lines(c, False))
        self.assertIn('strict agreement: 8488 of 8643 = 98.2% (99 missed, 56 not compared, 4 of them disputed)', lines)
        self.assertIn('pages with no miss: 21 of 44 (18 with everything compared)', lines)

    def test_build_159_has_98_0_percent_strict(self):
        self.assertIn('strict agreement: 8467 of 8643 = 98.0%', '\n'.join(strict.figure_lines(self.counted('159.0.8154.6'), False)))


class Lines(unittest.TestCase):
    def test_nothing_compared_is_0_of_all_and_no_page_or_walk_is_without_a_miss(self):
        c = strict.count_reading(reading([unit(i=i, kind='page-state', ok=True) for i in range(3)]))
        self.assertEqual((c['pagesNoMiss'], c['walksNoMiss'], c['pages'], c['walks']), (0, 0, 1, 1))
        lines = '\n'.join(strict.figure_lines(c, False))
        self.assertIn('exact agreement: 0 of 0 = n/a', lines)
        self.assertIn('strict agreement: 0 of 3 = 0.0%', lines)
        empty = '\n'.join(strict.figure_lines(strict.count_reading(reading([], {})), False))
        self.assertIn('strict agreement: 0 of 0 = n/a', empty)

    def test_two_passes_of_equal_agreement_and_different_coverage_differ_in_strict_alone(self):
        whole = reading([unit(i=0), unit(i=1, ok=False)])
        part = reading([*whole['rows'], unit(i=2, kind='unfinished-sweep'), unit(i=3, kind='unfinished-sweep')])
        first, second = text(whole), text(part)
        for one in (first, second): self.assertIn('exact agreement: 1 of 2 = 50.0%', one)
        self.assertIn('strict agreement: 1 of 2 = 50.0%', first)
        self.assertIn('strict agreement: 1 of 4 = 25.0%', second)
        self.assertIn('coverage: 2 of 4 = 50.0%', second)

    def test_a_disputed_unit_is_in_the_strict_count_as_not_matched_and_said_apart(self):
        out = text(reading([unit(i=0), unit(i=1, kind='fleet-differs', ok=True)]))
        self.assertIn('strict agreement: 1 of 2 = 50.0% (0 missed, 1 not compared, 1 of them disputed)', out)

    def test_a_page_with_one_missed_link_has_its_other_walks_without_a_miss(self):
        c = strict.count_reading(reading([unit(channel='links', ok=False), unit(channel='headings'), unit(channel='stops'), unit(channel='stops', i=1, kind='outside-page'), unit(channel='title')]))
        self.assertEqual((c['walks'], c['walksNoMiss'], c['walksNoMissWhole'], c['pagesNoMiss']), (3, 2, 1, 0))

    def test_one_wrong_word_is_one_word_missing_and_one_not_expected(self):
        out = text(reading([unit(ok=False, expected='Home page, link', predicted='Home pane, link'), unit(i=1, ok=False, expected='About us, link')]))
        self.assertIn('words missing: 4 (2 phrases)', out)
        self.assertIn('words not expected: 1 (1 phrases)', out)

    @unittest.skipUnless(HAVE, "needs NVDA's source (setup.sh)")
    def test_a_stand_in_that_a_moved_stop_is_paired_with_is_not_counted_against_a_second_unit(self):
        rows = measure.compare('stops', ['q, link', 'm, link', 'b, link'], ['b, link', 'm, link', 'z, link'])
        self.assertEqual([r.get('order') for r in rows], [None, None, 0])
        rows = [{**r, 'address': page(1), 'kind': 'fleet-vs-passive'} for r in rows]
        self.assertEqual(strict.missed_words(rows), {'wordsMissing': 2, 'phrasesMissing': 1, 'wordsNotExpected': 0, 'phrasesNotExpected': 0})

    def test_an_agreed_unit_gives_no_words_though_its_two_strings_differ(self):
        rows = [unit(expected='Home, link', predicted='Home, visited, link')]
        self.assertEqual(strict.missed_words(rows), {'wordsMissing': 0, 'phrasesMissing': 0, 'wordsNotExpected': 0, 'phrasesNotExpected': 0})

    def test_the_phrase_a_moved_stop_took_stands_against_no_other_miss(self):
        rows = [unit(channel='stops', i=0, ok=False, expected='b, link', predicted='b, link', order=0), unit(channel='stops', i=1, ok=False, expected='z, link', predicted='b, link')]
        self.assertEqual(strict.missed_words(rows), {'wordsMissing': 2, 'phrasesMissing': 1, 'wordsNotExpected': 0, 'phrasesNotExpected': 0})

    def test_a_disputed_unit_that_differs_gives_its_words(self):
        c = strict.count_reading(reading([unit(ok=False, kind='fleet-differs', expected='Home, link', predicted='Away, link')]))
        self.assertEqual((c['wordsMissing'], c['wordsNotExpected']), (1, 1))

    def test_extra_speech_is_words_not_expected_and_changes_no_share(self):
        rows = [unit()]
        quiet, loud = reading(rows), reading(rows, {page(1): compared(extra={'links': {'words': 4, 'phrases': 2, 'wordsUnasked': 3, 'phrasesUnasked': 1}})})
        line = 'words not expected: 4 (2 phrases), 3 of the words where NVDA was not asked'
        self.assertIn(line, text(loud))
        self.assertEqual(text(loud).replace(line, 'words not expected: 0 (0 phrases), 0 of the words where NVDA was not asked'), text(quiet))

    def test_what_a_pass_scored_before_this_lacks_is_not_recorded(self):
        old = reading([unit()], {page(1): {'status': lost_pages.COMPARED}, page(2): {'status': 'no passive reading'}})
        out = text(old)
        self.assertIn('words not expected: not recorded', out)
        self.assertIn('strict agreement: not recorded', out)
        self.assertIn('coverage: not recorded', out)
        self.assertNotIn('words not expected: 0', out)

    def test_a_round_with_no_counts_makes_its_set_not_recorded(self):
        counted = {BUILD: {LINUX: strict.count_reading(reading([unit()]))}}
        found = strict.blocks_of([('new', 'development', counted), ('old', 'development', None)])
        self.assertIn('strict agreement: not recorded', strict.report('', found))

    def test_a_round_with_no_counts_beside_a_missing_page_is_still_said(self):
        counted = {BUILD: {LINUX: strict.count_reading(reading([unit()], {page(1): compared(), page(2): {'status': 'not comparable', 'unitsNotRead': 1, 'walksNotRead': 1}}))}}
        out = strict.report('', strict.blocks_of([('new', 'development', counted), ('old', 'development', None)]))
        self.assertTrue(out.startswith('INCOMPLETE: 1 page missing, 0 cut short of 2\n'), out)
        self.assertIn('INCOMPLETE strict agreement: not recorded', out)

    def test_the_walks_of_a_page_with_no_rows_are_among_the_walks(self):
        c = strict.count_reading(reading([unit()], {page(1): compared(), page(2): {'status': 'not comparable', 'unitsNotRead': 9, 'walksNotRead': 5}}))
        self.assertEqual((c['walks'], c['walksNoMiss']), (6, 1))

    def test_the_sets_are_apart(self):
        found = strict.blocks_of([('a', 'development', {BUILD: {LINUX: strict.count_reading(reading([unit()]))}}), ('b', 'learning', {BUILD: {LINUX: strict.count_reading(reading([unit(2, ok=False)]))}})])
        self.assertEqual([(b['set'], b['counts']['matched'], b['counts']['units']) for b in found], [('development', 1, 1), ('learning', 0, 1)])

    def test_made_up_cases_are_a_section_of_their_own_and_no_number_holds_both(self):
        with tempfile.TemporaryDirectory() as d:
            figure = os.path.join(d, 'figure.json')
            with open(figure, 'w') as f: json.dump({'date': '2027-01-02', 'families': {'geometry': {BUILD: {'cases': 162, 'agree': 150, 'differ': 12}}}}, f)
            out = strict.text_of(blocks(reading([unit()])), figure)
        real, made_up = out.split('Made-up pages')
        self.assertIn('strict agreement: 1 of 1', real)
        self.assertNotIn('162', real)
        self.assertIn(f'families geometry {BUILD}: cases 162, agree 150, differ 12', made_up)
        self.assertNotIn('163', out)
        self.assertIn('Made-up pages: none read yet', strict.text_of([], NO_MADE_UP))


class Incomplete(unittest.TestCase):
    PLAIN = f'{BUILD} {LINUX}: 1 of 1 units = 100.0% against 93%: met; 1 of the fleet\'s 2 units = 50.0% in the figure\n  by round: a 100.0% (1/1), combined 100.0%'

    def report(self, **status):
        return strict.report(self.PLAIN, blocks(reading([unit()], {page(1): compared(), page(2): status})))

    def assert_no_plain_figure(self, out):
        for percent in ('100.0%', '50.0%'): self.assertNotIn(percent, out)
        for line in out.split('\n'):
            if 'agreement:' in line or 'with no miss:' in line or '(1/1)' in line or 'units =' in line: self.assertTrue(line.lstrip().startswith('INCOMPLETE '), line)

    def test_a_missing_page_is_said_first_and_no_plain_figure_is_printed(self):
        out = self.report(status='no passive reading', unitsNotRead=1, walksNotRead=1)
        self.assertEqual(out.split('\n')[:2], ['INCOMPLETE: 1 page missing, 0 cut short of 2', f'  {BUILD} {LINUX}, development: 2 (no passive reading)'])
        self.assertIn('INCOMPLETE strict agreement: 1 of 2 (0 missed, 1 not compared, 0 of them disputed)', out)
        self.assert_no_plain_figure(out)

    def test_every_form_of_a_figure_is_marked_and_the_share_of_a_class_is_not(self):
        figures = '  figure: 1 of 2 units = 50.0% against 90%: met\n  spread: first run 98.8%, second run 98.9% (1 of 2)\n  counted too: 1 of 2 = 50.0% (without them)'
        shares = '  class: 0 classes above 2% of 2 units; largest class `x`, 1 units = 0.7% of the units\n    over 1.5%: `x` 1 units = 1.6%, on a\n        7   0.7%  unexplained, on a'
        marked = strict.mark(f'{figures}\n{shares}')
        self.assertTrue(all(line.startswith('INCOMPLETE ') and '.' not in line.split('INCOMPLETE ', 1)[1].replace('without them', '') for line in marked.split('\n')[:3]), marked)
        self.assertTrue(marked.endswith(shares), marked)

    def test_a_page_with_no_fleet_reading_has_units_nobody_knows_so_strict_is_at_most(self):
        out = self.report(status='no fleet reading')
        self.assertIn('INCOMPLETE strict agreement: at most 1 of 1', out)

    def test_a_page_served_by_different_code_is_missing(self):
        status = {page(1): compared(), page(2): {'status': measure.SERVED_DIFFERENTLY, 'unitsNotRead': 1, 'walksNotRead': 1}}
        self.assertTrue(text(reading([unit()], status)).startswith('INCOMPLETE: 1 page missing, 0 cut short of 2\n'))

    def test_a_page_cut_short_is_said_first_too(self):
        out = self.report(status=lost_pages.COMPARED, extra={}, finished=False)
        self.assertTrue(out.startswith('INCOMPLETE: 0 pages missing, 1 cut short of 2\n'), out)
        self.assert_no_plain_figure(out)

    def test_a_page_set_aside_by_a_rule_is_not_missing(self):
        out = self.report(status=measure.banner_state.OTHER_PAGE_STATE, extra={})
        self.assertNotIn('INCOMPLETE', out)
        self.assertIn('100.0%', out)


class Against(unittest.TestCase):
    def table(self, folder, units):
        os.makedirs(os.path.join(folder, 'units'), exist_ok=True)
        with open(os.path.join(folder, 'units', 'units.jsonl'), 'w') as f:
            for i, (compared_, agreed, words) in units.items():
                f.write(json.dumps({'round': 'round-0', 'build': BUILD, 'reading': LINUX, 'address': page(1), 'channel': 'links', 'i': i, 'in_figure': compared_, 'verdict': 'agree' if agreed else 'miss', 'fleet_text_1': words}) + '\n')

    def test_one_unit_of_each_kind_of_move(self):
        with tempfile.TemporaryDirectory() as d:
            before, after = os.path.join(d, 'owner-19'), os.path.join(d, 'owner-20')
            self.table(before, {0: (True, False, 'a'), 1: (True, True, 'b'), 2: (False, False, 'c'), 3: (True, True, 'd'), 4: (True, True, 'e'), 5: (True, True, 'same')})
            self.table(after, {0: (True, True, 'a'), 1: (True, False, 'b'), 2: (True, True, 'c'), 3: (False, False, 'd'), 4: (True, False, 'E'), 5: (True, True, 'same')})
            strict.write_json(os.path.join(after, 'strict.json'), {'blocks': blocks(reading([unit()]))})
            with open(os.path.join(after, 'dev-figure.txt'), 'w') as f: f.write('the figure\n')
            with contextlib.redirect_stdout(io.StringIO()): strict.main(['against', after, '--before', before])
            with open(os.path.join(after, 'dev-figure.txt')) as f: out = f.read()
        self.assertTrue(out.startswith('the figure\n'))
        self.assertIn("against owner-19, 160.0.8195.19 devtools-linux, development: won 1, lost 1, newly compared 1, no longer compared 1, NVDA's words changed 1", out)

    def test_a_round_that_one_pass_alone_read_is_not_compared(self):
        found = blocks(reading([unit()]), reading([unit()]))
        unit_of = lambda round_name: {(round_name, BUILD, LINUX, page(1), 'links', 0): (True, True, 'a')}
        (_, counts), = strict.against_blocks(found, unit_of('round-0'), {**unit_of('round-0'), **unit_of('round-1')})
        self.assertEqual((counts['newlyCompared'], counts['noLongerCompared']), (0, 0))

    def test_with_no_pass_before_or_the_pass_itself_one_line_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            strict.write_json(os.path.join(d, 'strict.json'), {'blocks': []})
            for before in (None, d):
                self.assertEqual(strict.against_lines(d, before)[0], ['against the pass before: no earlier pass is named, so nothing is compared'])

    def test_a_pass_before_with_no_table_is_not_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            strict.write_json(os.path.join(d, 'strict.json'), {'blocks': []})
            self.assertEqual(strict.against_lines(d, os.path.join(d, 'gone'))[0], ['against gone: not recorded, that pass has no table of units'])


class ThroughTheLoop(unittest.TestCase):
    def test_a_scored_round_gives_the_figure_its_strict_lines_and_strict_json(self):
        with tempfile.TemporaryDirectory() as d:
            held = os.path.join(d, 'work', BUILD, LINUX)
            os.makedirs(held); strict.write_json(os.path.join(held, 'agreement.json'), reading([unit(), unit(i=1, kind='fleet-differs')]))
            with contextlib.redirect_stdout(io.StringIO()): dev_loop.main(['units', os.path.join(d, 'work'), os.path.join(d, 'all-units.json')])
            found = dev_loop.strict_blocks([('a', d), ('b', d)], secondary=['b'])
        self.assertEqual([(x['set'], x['counts']['matched'], x['counts']['units']) for x in found], [('development', 1, 2), ('development, secondary', 1, 2)])

    def test_an_exam_keeps_strict_txt_and_json_and_marks_its_bars_where_a_page_is_missing(self):
        with tempfile.TemporaryDirectory() as d:
            held = os.path.join(d, 'score', 'frozen', 'work', 'held-out', BUILD, LINUX)
            results = os.path.join(d, 'results'); os.makedirs(held); os.makedirs(results)
            strict.write_json(os.path.join(held, 'agreement.json'), reading([unit()], {page(1): compared(), page(2): {'status': 'not comparable', 'unitsNotRead': 3}}))
            with open(os.path.join(results, 'bars.txt'), 'w') as f: f.write('  figure: 1 of 1 units = 100.0% against 90%: met\n')
            with contextlib.redirect_stdout(io.StringIO()): strict.main(['exam', os.path.join(d, 'score'), results, 'production-exam-9', 'frozen'])
            with open(os.path.join(results, 'strict.txt')) as f: out = f.read()
            with open(os.path.join(results, 'bars.txt')) as f: bars = f.read()
            kept = load(results, 'strict.json')
        self.assertTrue(out.startswith('INCOMPLETE: 1 page missing'), out)
        self.assertIn('INCOMPLETE strict agreement: 1 of 4', out)
        self.assertTrue(bars.startswith('INCOMPLETE: 1 page missing'), bars)
        self.assertNotIn('100.0%', bars)
        self.assertEqual(kept['blocks'][0]['set'], 'production-exam-9, frozen pages')


if __name__ == '__main__': unittest.main()
