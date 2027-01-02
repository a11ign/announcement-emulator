"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'   (from the repository root)"""
import contextlib, fcntl, hashlib, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
import production_exam as pe
import reading_turn
import round2_records as records
import round as round_mod
from test_dev_loop import path_without_atomaut

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'production_exam.sh')
GIB = 1024 ** 3


def page(n, category='news'): return {'url': f'https://p{n}.example/', 'address': f'https://p{n}.example/', 'candidate': f'https://p{n}.example/', 'category': category}


def no_password_fields(selection): return {p['address']: False for p in selection['sample']}


def bar(build='160', reading='devtools-linux', figure=True, pages=21, over=()):
    return {'build': build, 'reading': reading, 'figureMet': figure, 'pages': pages, 'pagesMet': pages >= 20, 'over': list(over), 'classMet': not over}


def both(reading='devtools-linux', **changed): return [bar('160', reading, **changed), bar('159', reading)]


class Login(unittest.TestCase):
    def test_a_login_like_path_is_a_login(self):
        for address in ('https://a.example/login', 'https://a.example/log-in/', 'https://a.example/x/SignIn?next=1', 'https://a.example/sign-in', 'https://a.example/auth/start', 'https://a.example/account?x=1'):
            self.assertTrue(pe.login_path(address), address)

    def test_a_word_that_only_begins_like_one_is_not(self):
        for address in ('https://a.example/', 'https://a.example/authors', 'https://a.example/accounting/', 'https://a.example/blog/logins-explained', 'https://account.example/'):
            self.assertFalse(pe.login_path(address), address)


class TwoBoxes(unittest.TestCase):
    def test_keeps_only_what_both_boxes_end_on_and_says_why_for_the_rest(self):
        listed = [{'url': u, 'category': 'gov'} for u in ('https://same.example/', 'https://differs.example/', 'https://silent.example/', 'https://wall.example/')]
        first = {'https://same.example/': 'https://same.example/', 'https://differs.example/': 'https://differs.example/us', 'https://silent.example/': 'https://silent.example/', 'https://wall.example/': 'https://wall.example/login'}
        second = {**first, 'https://differs.example/': 'https://differs.example/ie', 'https://silent.example/': None}
        kept, resolved, dropped = pe.two_boxes(listed, first, second)
        self.assertEqual([c['url'] for c in kept], ['https://same.example/'])
        self.assertEqual(resolved, {'https://same.example/': 'https://same.example/'})
        self.assertEqual({d['url']: d['why'].split(':')[0] for d in dropped},
                         {'https://differs.example/': 'differs between boxes', 'https://silent.example/': 'not resolved from two boxes', 'https://wall.example/': 'needs a login'})


class TakeFirst(unittest.TestCase):
    def test_the_first_thirty_that_pass_in_the_selections_order(self):
        sample = [page(n) for n in range(40)]
        gate = {'kept': [p['address'] for p in sample if p not in (sample[2], sample[5])], 'dropped': [{'address': sample[2]['address'], 'reason': 'another title'}]}
        taken = pe.take_first_passing({'sample': sample, 'rejected': []}, gate, {**{p['address']: False for p in sample}, sample[0]['address']: True, sample[1]['address']: None})
        self.assertEqual([p['address'] for p in taken['sample']], [sample[n]['address'] for n in [3, 4, *range(6, 34)]])
        why = {r['url']: r['why'] for r in taken['rejected']}
        self.assertEqual(why[sample[0]['url']], 'needs a login: a visible password field')
        self.assertEqual(why[sample[1]['url']], 'not checked for a password field: the page did not load')
        self.assertEqual(why[sample[2]['url']], 'the frozen gate: another title')
        self.assertEqual(why[sample[5]['url']], 'the frozen gate did not read it')
        self.assertEqual(why[sample[34]['url']], 'passed, after the first 30')
        self.assertEqual(len(why) + len(taken['sample']), 40)


class PasswordCheckJoin(unittest.TestCase):
    """A11-1168: `logins` is run on the frozen pages, so its keys are the copies' served addresses, and `take` reads the live ones."""
    def test_take_drops_a_page_whose_copy_shows_a_password_field(self):
        sample = [page(n) for n in range(pe.FEWEST_FROZEN + 1)]
        frozen = [{'address': f'http://capture-host:{18100 + n}/', 'live': p['address']} for n, p in enumerate(sample)]
        def answers(addresses, chrome, partial=''): return {a: a == frozen[0]['address'] for a in addresses}
        with tempfile.TemporaryDirectory() as folder:
            paths = {name: os.path.join(folder, f'{name}.json') for name in ('selection', 'gate', 'logins', 'frozen', 'dropped', 'out')}
            for name, value in (('selection', {'sample': sample, 'rejected': []}), ('gate', {'kept': [p['address'] for p in sample], 'dropped': []}), ('frozen', {'sample': frozen}), ('dropped', [])):
                pe.write_json(paths[name], value)
            with mock.patch.object(pe, 'password_fields', answers), contextlib.redirect_stdout(io.StringIO()):
                pe.main(['logins', paths['frozen'], 'chrome', paths['logins']])
                self.assertEqual(pe.main(['take', *paths.values()]), 0)
            taken = pe.load(paths['out'])
        self.assertEqual([p['address'] for p in taken['sample']], [p['address'] for p in sample[1:]])
        self.assertEqual([(r['url'], r['why']) for r in taken['rejected']], [(sample[0]['url'], 'needs a login: a visible password field')])

    def test_answers_keyed_by_live_address_are_still_read(self):
        frozen = {'sample': [{'address': 'http://capture-host:18100/', 'live': page(1)['address']}]}
        logins = {page(1)['address']: True, page(2)['address']: None}
        self.assertEqual(pe.by_live_address(logins, frozen), logins)

    def take(self, sample, gate, logins): return pe.take_first_passing({'sample': sample, 'rejected': []}, gate, logins)

    def test_a_page_nobody_asked_about_stops_the_take_and_names_no_address(self):
        sample = [page(1), page(2)]
        with self.assertRaises(ValueError) as stopped:
            self.take(sample, {'kept': [p['address'] for p in sample], 'dropped': []}, {'http://capture-host:18100/': True, 'http://capture-host:18101/': False})
        self.assertIn('2 pages the gate kept have no answer', str(stopped.exception))
        self.assertNotIn('example', str(stopped.exception))

    def test_a_page_that_could_not_be_loaded_is_refused_and_the_gates_own_reason_comes_first(self):
        sample = [page(1), page(2), page(3), page(4)]
        gate = {'kept': [sample[0]['address'], sample[3]['address']], 'dropped': [{'address': sample[1]['address'], 'reason': 'x'}]}
        taken = self.take(sample, gate, {sample[0]['address']: None, sample[1]['address']: None, sample[3]['address']: False})
        self.assertEqual([p['address'] for p in taken['sample']], [sample[3]['address']])
        self.assertEqual([r['why'] for r in taken['rejected']], ['not checked for a password field: the page did not load', 'the frozen gate: x', 'the frozen gate did not read it'])


class TakeInTurn(unittest.TestCase):
    """A11-739: exam 4 takes the categories one after the other in turn, each in its own order, and skips one that has run out."""
    CATEGORIES = ('gov', 'education', 'commerce', 'news', 'app-like')

    def selection(self, counts):
        sample, n = [], 0
        for category in self.CATEGORIES:      # the selection lists a category after a category, as select_round_pages.py does
            for _ in range(counts.get(category, 0)): sample.append(page(n, category)); n += 1
        return {'sample': sample, 'rejected': []}

    def take(self, counts, most, **more):
        selection = self.selection(counts)
        gate = {'kept': [p['address'] for p in selection['sample']], 'dropped': []}
        return pe.take_first_passing(selection, gate, no_password_fields(selection), most=most, **more), selection

    def test_one_of_each_category_in_turn_each_in_its_own_order_and_a_category_that_runs_out_is_skipped(self):
        taken, selection = self.take({'gov': 3, 'education': 3, 'commerce': 1, 'news': 3, 'app-like': 2}, most=9, interleave=True)
        order = [(p['category'], p['address']) for p in taken['sample']]
        by = {c: [p['address'] for p in selection['sample'] if p['category'] == c] for c in self.CATEGORIES}
        self.assertEqual([c for c, _ in order], ['gov', 'education', 'commerce', 'news', 'app-like', 'gov', 'education', 'news', 'app-like'])
        for category in self.CATEGORIES: self.assertEqual([a for c, a in order if c == category], by[category][:len([1 for c, _ in order if c == category])])
        self.assertEqual({r['why'] for r in taken['rejected']}, {'passed, after the first 9'})
        self.assertEqual(sorted(r['url'] for r in taken['rejected']), sorted([by['gov'][2], by['education'][2], by['news'][2]]))

    def test_without_it_the_selections_order_is_kept(self):
        taken, selection = self.take({'gov': 3, 'education': 3, 'commerce': 1, 'news': 3, 'app-like': 2}, most=9, interleave=False)
        self.assertEqual([p['address'] for p in taken['sample']], [p['address'] for p in selection['sample'][:9]])

    def test_the_rejected_are_listed_in_the_selections_order_whether_the_gate_or_the_cut_turned_them_away(self):
        selection = self.selection({'gov': 3})
        out = selection['sample'][2]['address']
        gate = {'kept': [p['address'] for p in selection['sample'] if p['address'] != out], 'dropped': [{'address': out, 'reason': 'x'}]}
        for interleave in (False, True):
            taken = pe.take_first_passing(selection, gate, no_password_fields(selection), most=1, interleave=interleave)
            self.assertEqual([r['url'] for r in taken['rejected']], [selection['sample'][1]['url'], selection['sample'][2]['url']], interleave)

    def test_a_page_the_gate_drops_leaves_its_turn_to_the_next_of_its_category(self):
        selection = self.selection({'gov': 3, 'education': 2})
        out = selection['sample'][0]['address']
        gate = {'kept': [p['address'] for p in selection['sample'] if p['address'] != out], 'dropped': [{'address': out, 'reason': 'opens a JavaScript dialog on load (confirm)'}]}
        taken = pe.take_first_passing(selection, gate, no_password_fields(selection), most=4, interleave=True)
        self.assertEqual([(p['category'], p['address']) for p in taken['sample']], [('gov', selection['sample'][1]['address']), ('education', selection['sample'][3]['address']), ('gov', selection['sample'][2]['address']), ('education', selection['sample'][4]['address'])])
        self.assertEqual([r['why'] for r in taken['rejected']], ['the frozen gate: opens a JavaScript dialog on load (confirm)'])

    def run_exam(self, exam, code):
        clean = {k: v for k, v in os.environ.items() if k != 'EXAM'}
        done = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=HERE, env={**clean, 'EXAM': exam})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def test_only_the_fourth_exam_is_taken_in_turn(self):
        for exam, expected in (('production-exam', 'False'), ('production-exam-2', 'False'), ('production-exam-3', 'False'), ('production-exam-4', 'True')):
            self.assertEqual(self.run_exam(exam, "import production_exam as pe, inspect; print(inspect.signature(pe.take_first_passing).parameters['interleave'].default)"), expected, exam)


class Sizing(unittest.TestCase):
    def test_eight_gib_stay_free_and_a_worker_has_four(self):
        self.assertEqual(pe.sizing(40 * GIB), (32 * GIB, 8))
        self.assertEqual(pe.sizing(14 * GIB), (6 * GIB, 1))
        self.assertEqual(pe.sizing(64 * GIB), (56 * GIB, 8))
        self.assertEqual(pe.sizing(9 * GIB), (1 * GIB, 1))

    def test_a_host_with_nothing_to_give_is_refused(self):
        with self.assertRaises(ValueError): pe.sizing(8 * GIB)

    def test_available_memory_is_read_from_meminfo(self):
        self.assertEqual(pe.mem_available('MemTotal: 100 kB\nMemAvailable:    14680064 kB\n'), 14 * GIB)

    def test_browsers_restart_every_25_pages(self):
        found = pe.batches_of(list(range(60)))
        self.assertEqual([len(b) for b in found], [25, 25, 10])
        self.assertEqual(sum(found, []), list(range(60)))


class Differing(unittest.TestCase):
    def test_a_page_whose_two_captures_show_another_title_is_out(self):
        with tempfile.TemporaryDirectory() as folder:
            def capture(address, k, title, status=200, error=None):
                taken = {'url': address, 'structure': {}, 'diagnostics': [{'event': 'documentReady', 'title': title}]} if not error else {'error': error}
                with open(os.path.join(folder, records.names_of(address)[k]), 'w') as f: json.dump({'status': status, 'capture': taken}, f)
            for k, title in enumerate(('One', 'Two')): capture('https://two.example/', k, title)
            for k in (0, 1): capture('https://one.example/', k, 'One')
            capture('https://half.example/', 0, 'One'); capture('https://half.example/', 1, 'x', status=500, error='timed out')
            capture('https://moved.example/', 0, 'One'); capture('https://moved.example/', 1, 'x', status=500, error='the browser is showing x, not the page requested')
            found = pe.differing(folder, [f'https://{name}.example/' for name in ('two', 'one', 'half', 'moved')])
        self.assertEqual({page: why.split(':')[0] for page, why in found.items()}, {'https://two.example/': 'differ between boxes', 'https://moved.example/': 'a capture failed for a URL mismatch'})


class WindowWordsBetweenCaptures(unittest.TestCase):
    """A11-914: the two captures of a page are compared on the page's title, not the window's."""
    def test_two_windows_that_differ_only_after_the_title_show_the_same_page(self):
        def record(title): return {'status': 200, 'capture': {'url': 'https://one.example/', 'structure': {}, 'diagnostics': [{'event': 'documentReady', 'title': title}]}}
        self.assertIsNone(pe.out_for([record('One - Profile 1 - Microsoft\u200b Edge'), record('One and 1 more page - Profile 2 - Microsoft\u200b Edge')]))


class ErrorPage(unittest.TestCase):
    """A11-641's `space.com`: both captures walked Edge's "Network error" page at the copy's own address."""
    def record(self, address='http://capture-host:18300/', focus=(), headings=(), walked=None):
        return {'status': 200, 'capture': {'url': address, 'structure': {'headings': list(headings)}, 'interaction': {'focusOrder': list(focus)},
                                           'diagnostics': [{'event': 'documentReady', 'title': 'A page'}, {'event': 'focusOrder', 'walkedUrl': walked or address}]}}

    def test_a_walk_on_the_browsers_error_page_drops_the_page(self):
        for found in ({'focus': ['Refresh, button, focused', 'capture-host - Network error, tab, focused, selected, capture-host:18324, 1 of 2']},
                      {'focus': ['capture-host - Network error - Memory usage - 40 MB, tab, focused, selected, capture-host:18324, 1 of 2']},
                      {'headings': ['main landmark, This page isn\u2019t working, heading, level 1']},
                      {'headings': ["This page isn't working, heading, level 1"]},
                      {'walked': 'chrome-error://chromewebdata/'},
                      {'address': 'edge://newtab/'}):
            self.assertEqual(pe.out_for([self.record(), self.record(**found)]), 'browser error page', found)

    def test_a_page_that_only_writes_of_a_network_error_is_kept(self):
        kept = self.record(focus=['Network error, link, focused', 'Network error, tab, focused, selected, 1 of 3', 'Fixing a Network error - Memory usage - 90 MB, tab, focused, selected, capture-host:18300, 1 of 2'],
                           headings=['What "This page isn\u2019t working" means, heading, level 2', 'Network error codes, heading, level 1'])
        self.assertIsNone(pe.out_for([kept, kept]))


class ExamName(unittest.TestCase):
    """`EXAM` names the results folder an exam's pages are taken for; with none it is A11-641's."""
    def round_taken(self, **env):
        with tempfile.TemporaryDirectory() as folder:
            paths = {name: os.path.join(folder, f'{name}.json') for name in ('selection', 'gate', 'logins', 'frozen', 'dropped', 'out')}
            sample = [page(n) for n in range(pe.FEWEST_FROZEN)]
            for name, value in (('selection', {'sample': sample, 'rejected': []}), ('gate', {'kept': [p['address'] for p in sample], 'dropped': []}), ('logins', no_password_fields({'sample': sample})), ('frozen', {'sample': []}), ('dropped', [])):
                pe.write_json(paths[name], value)
            clean = {k: v for k, v in os.environ.items() if k != 'EXAM'}
            done = subprocess.run([sys.executable, os.path.join(HERE, 'production_exam.py'), 'take', *paths.values()], capture_output=True, text=True, env={**clean, **env})
            self.assertEqual(done.returncode, 0, done.stderr)
            return {p['round'] for p in pe.load(paths['out'])['sample']}

    def test_the_pages_are_taken_for_the_exam_named_and_for_the_first_with_none(self):
        self.assertEqual(self.round_taken(), {'production-exam'})
        self.assertEqual(self.round_taken(EXAM='production-exam-2'), {'production-exam-2'})
        self.assertEqual(self.round_taken(EXAM='production-exam-3'), {'production-exam-3'})
        self.assertEqual(self.round_taken(EXAM='production-exam-4'), {'production-exam-4'})

    def test_the_third_exam_takes_24_pages_and_freezes_with_22_and_the_first_two_30_and_26(self):
        for exam, expected in (('production-exam', '30 26'), ('production-exam-2', '30 26'), ('production-exam-3', '24 22'), ('production-exam-4', '30 26')):
            clean = {k: v for k, v in os.environ.items() if k != 'EXAM'}
            done = subprocess.run([sys.executable, '-c', 'import production_exam as pe; print(pe.MOST, pe.FEWEST_FROZEN)'], capture_output=True, text=True, cwd=HERE, env={**clean, 'EXAM': exam})
            self.assertEqual(done.stdout.strip(), expected, exam)

    def test_the_third_exam_is_a_round_between_the_second_and_a_fifth(self):
        self.assertEqual(round_mod.PRODUCTION_EXAM_ROUNDS['production-exam-3'], 4.7)
        self.assertEqual(round_mod.round_of({'figure': 'middleware/results/production-exam-3/held-out/160/devtools-linux/rates.json'}), 4.7)

    def test_the_fourth_exam_is_round_4_8_after_the_third(self):
        self.assertEqual(round_mod.PRODUCTION_EXAM_ROUNDS['production-exam-4'], 4.8)
        self.assertEqual(round_mod.round_of({'figure': 'middleware/results/production-exam-4/held-out/160/devtools-linux/rates.json'}), 4.8)


class LiveRecords(unittest.TestCase):
    def test_the_copys_records_are_read_for_the_live_page_under_its_names(self):
        with tempfile.TemporaryDirectory() as folder:
            source, out = os.path.join(folder, 'in'), os.path.join(folder, 'out'); os.makedirs(source)
            page = {'address': 'http://capture-host:18300/a', 'live': 'https://www.example.org/a'}
            with open(os.path.join(source, records.names_of(page['address'])[0]), 'w') as f: json.dump({'capture': {'url': page['address']}}, f)
            pe.move_records([page], source, out)
            with open(os.path.join(out, records.names_of(page['live'])[0])) as f: self.assertEqual(json.load(f)['capture']['url'], page['live'])


class Verdict(unittest.TestCase):
    def test_both_builds_over_the_bar_with_no_class_over_is_a_pass(self):
        self.assertEqual(pe.verdict(both(), both('devtools-macos')), 'PASS')

    def test_one_class_over_two_percent_is_a_fail(self):
        self.assertEqual(pe.verdict(both(over=[{'group': 'unexplained, stops'}]), both('devtools-macos')), 'FAIL')

    def test_a_figure_under_the_bar_is_a_fail(self):
        self.assertEqual(pe.verdict(both(figure=False), both('devtools-macos')), 'FAIL')

    def test_nineteen_pages_is_a_fail_that_says_so(self):
        self.assertEqual(pe.verdict(both(pages=19), both('devtools-macos')), 'FAIL: fewer than 20 pages compared (160: 19)')

    def test_one_build_alone_is_a_fail(self):
        self.assertTrue(pe.verdict([bar()], []).startswith('FAIL: 1 of the 2'))

    def test_macos_under_the_bar_is_said_beside_a_linux_pass(self):
        self.assertEqual(pe.verdict(both(), both('devtools-macos', figure=False)), 'PASS on Linux (frozen); macOS (live) not met')


class Attribution(unittest.TestCase):
    def test_mostly_on_pages_the_fleet_was_unsteady_on_is_the_fleets(self):
        self.assertEqual(pe.attribution({'a': 6, 'b': 4}, {'a'}), 'fleet page state')

    def test_on_pages_the_fleet_agrees_on_is_foresays(self):
        self.assertEqual(pe.attribution({'a': 5, 'b': 5}, {'a'}), "Foresay's")

    def test_a_class_the_frozen_side_has_no_unit_of_is_the_fleets_and_one_it_has_is_judged_by_its_pages(self):
        def misses(score, side, *channels):
            pe.write_json(os.path.join(score, side, 'round', 'held-out', '160', 'devtools-linux', 'misses.json'),
                          {'status': {'a': {'status': 'comparable'}}, 'misses': [{'cause': 'unexplained', 'channel': c} for c in channels]})
        over = [{'group': 'unexplained, stops', 'count': 3, 'pages': {'a': 3}}, {'group': 'unexplained, links', 'count': 3, 'pages': {'a': 3}}]
        with tempfile.TemporaryDirectory() as score:
            misses(score, 'frozen', 'stops')
            misses(score, 'live', 'stops', 'links')
            lines = pe.classes_over(score, 'live', {('160', 'devtools-linux'): {'units': 100, 'over': over}})
        self.assertIn("Foresay's", lines[0])
        self.assertIn('fleet page state', lines[1])


class FiguresNote(unittest.TestCase):
    def test_an_exams_figures_are_not_called_development_pages(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'figures.json')
            pe.write_json(path, {'note': 'Development pages, SEEN. Never the production figure.', 'sides': {'frozen': 1}})
            pe.note_the_exam(path)
            found = pe.load(path)
            pe.note_the_exam(os.path.join(folder, 'absent.json'))      # a score without a live side writes none
        self.assertIn("production exam's pages", found['note'])
        self.assertNotIn('Development', found['note'])
        self.assertEqual(found['sides'], {'frozen': 1})


class Alone(unittest.TestCase):
    def test_the_linux_reading_beside_a_macos_one_is_taken_out_of_the_round(self):
        with tempfile.TemporaryDirectory() as round_dir:
            for reading in ('devtools-linux', 'devtools-macos'): pe.write_json(os.path.join(round_dir, 'held-out', '160', reading, 'misses.json'), {})
            pe.alone(round_dir, 'devtools-macos')
            self.assertEqual(os.listdir(os.path.join(round_dir, 'held-out', '160')), ['devtools-macos'])


# no test asks the host's board, and none is inside a lease or a turn of the run it is part of
def clean_env(*also):
    return {**{k: v for k, v in os.environ.items() if k not in (*reading_turn.IN_A_LEASE, reading_turn.STARTED, reading_turn.PLACE, *also)}, 'PATH': path_without_atomaut()}


class Share(unittest.TestCase):
    def test_fewer_pages_than_the_bar_are_a_few_and_take_at_most_3_copies(self):
        for count, asked, copies in ((19, '', 3), (20, '', 0), (1, '', 1), (2, '', 2), (0, '', 0), (14, '8', 3), (14, '2', 2), (14, '1', 1), (14, '0', 3), (2, '3', 2)):
            with self.subTest(count=count, asked=asked):
                self.assertEqual(pe.share(count, asked), copies)


class OneAtATime(unittest.TestCase):
    """The script against a fake HOME: nothing is read."""
    def run_script(self, home, *args, **env):
        os.makedirs(os.path.join(home, 'exam'), exist_ok=True)
        return subprocess.run(['sh', SCRIPT, *args], capture_output=True, text=True, timeout=60, env={**clean_env(), 'HOME': home, 'FROZEN_HOME': os.path.join(home, 'exam'), **env})

    def test_an_exam_reading_waits_for_the_second_slot_too(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, '.local/share/a11ign'))
            first = os.path.join(home, '.local/share/a11ign/dev-loop-reading.lock')
            with open(first, 'w') as f: f.write('4321 3\n')
            with open(os.path.join(home, '.local/share/a11ign/dev-loop-reading-2.lock'), 'w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                done = self.run_script(home, 'read', 'live', '160.0.8195.19', LOCK_WAIT_SECONDS='1')
            with open(first) as f: kept = f.read()
        self.assertEqual(done.returncode, 75, done.stderr)
        self.assertIn('production_exam.sh: waited 1 s for its turn', done.stderr)
        self.assertEqual(kept, '4321 3\n', 'a refused exam emptied the line that lets a second reading join the first')

    def test_a_reading_waits_for_the_hosts_lock_and_names_its_holder(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, '.local/share/a11ign'))
            with open(os.path.join(home, '.local/share/a11ign/dev-loop-reading.lock'), 'w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                done = self.run_script(home, 'read', 'live', '160.0.8195.19', LOCK_WAIT_SECONDS='1')
        self.assertEqual(done.returncode, 75, done.stderr)
        self.assertIn(f'(PID {os.getpid()}, ', done.stderr)

    def test_a_reading_inside_a_lease_waits_for_nothing_and_names_the_holder(self):
        with tempfile.TemporaryDirectory() as home:
            os.makedirs(os.path.join(home, '.local/share/a11ign'))
            with open(os.path.join(home, '.local/share/a11ign/dev-loop-reading.lock'), 'w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                done = self.run_script(home, 'read', 'live', '160.0.8195.19', LOCK_WAIT_SECONDS='600', ATOMAUT_BUDGET_RUN='1:exam')
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn(f'(PID {os.getpid()}, ', done.stderr)
        self.assertIn('nothing is waited for while one is held', done.stderr)

    def script_in_a_fresh_home(self, *args, **env):
        with tempfile.TemporaryDirectory() as home:
            done = subprocess.run(['sh', SCRIPT, *args], capture_output=True, text=True, timeout=60, env={**clean_env('EXAM', 'FROZEN_HOME'), 'HOME': home, **env})
        self.assertNotEqual(done.returncode, 0)
        return done.stderr.replace(home, '~')

    def test_each_exam_reads_from_its_own_home_and_the_first_is_the_default(self):
        self.assertIn('no project at ~/.local/share/a11ign/production-exam/projects/160 (build first)', self.script_in_a_fresh_home('read', 'live', '160'))
        self.assertIn('no project at ~/.local/share/a11ign/production-exam-2/projects/160 (build first)', self.script_in_a_fresh_home('read', 'live', '160', EXAM='production-exam-2'))

    def test_the_old_walk_is_read_in_its_own_project_and_no_other_walk_is_known(self):
        self.assertIn('/projects/160-old-walk (build first)', self.script_in_a_fresh_home('read', 'frozen', '160', 'old-walk'))
        self.assertIn('the walk is old-walk or none, not newer', self.script_in_a_fresh_home('read', 'frozen', '160', 'newer'))

    def test_the_old_walk_is_not_read_live(self):
        self.assertIn('the old walk is read on the frozen copies only, not live', self.script_in_a_fresh_home('read', 'live', '160', 'old-walk'))

    def test_the_live_pages_are_the_named_exams(self):
        self.assertIn('results/production-exam-9/frozen-pages.json', self.script_in_a_fresh_home('in-scope', 'live', '160', '1', EXAM='production-exam-9'))

    def test_the_scope_has_a_high_mark_no_hard_cap_and_no_swap(self):
        with tempfile.TemporaryDirectory() as home:
            done = self.run_script(home, 'scope-args')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('MemoryHigh=', done.stdout)
        self.assertIn('MemorySwapMax=0', done.stdout)
        self.assertNotIn('MemoryMax', done.stdout)


class RefusedReading(unittest.TestCase):
    def test_a_reading_the_copys_limit_refused_is_not_kept_and_says_why(self):
        with tempfile.TemporaryDirectory() as d:
            project, bin_dir = os.path.join(d, 'project'), os.path.join(d, 'bin')
            os.makedirs(project); os.makedirs(bin_dir)
            with open(os.path.join(bin_dir, 'sh'), 'w') as f: f.write('#!/bin/sh\ncase "$1" in */copy_limit.sh) echo "copy_limit.py: the reading is refused: on a page"; exit 1 ;; esac\nexec /bin/sh "$@"\n')
            os.chmod(os.path.join(bin_dir, 'sh'), 0o755)
            done = subprocess.run(['/bin/sh', SCRIPT, 'read-one', project, '160', 'pages.json', os.path.join(d, 'run'), '1', os.path.join(d, 'log')], capture_output=True, text=True, timeout=60,
                                  env={**os.environ, 'HOME': d, 'PATH': f'{bin_dir}:{os.environ["PATH"]}'})
            self.assertNotEqual(done.returncode, 0)
            self.assertIn('left no run summary: not kept: copy_limit.py: the reading is refused: on a page', done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'run')))


class CopiesThatFit(unittest.TestCase):
    """A11-1057: each shard is held to a limit of its own beside the pass's scope, so no more are read at once than the pass's memory.high holds."""
    def at_once(self, high, each, count):
        with tempfile.TemporaryDirectory() as group:
            with open(os.path.join(group, 'memory.high'), 'w') as f: f.write(f'{high}\n')
            done = subprocess.run(['sh', SCRIPT, 'copies-that-fit', str(each), str(count)], capture_output=True, text=True, timeout=60, env={**os.environ, 'COPY_LIMIT_PASS_GROUP': group})
        return done.stdout.strip()

    def test_the_limits_of_the_shards_read_at_once_fit_the_passs_memory_high(self):
        gib = 1024 ** 3
        self.assertEqual([self.at_once(20 * gib, 1, 8), self.at_once(12 * gib, 1, 8), self.at_once(12 * gib, 2, 8), self.at_once(gib, 1, 8), self.at_once(64 * gib, 1, 8)], ['8', '5', '2', '1', '8'])

    def test_a_pass_that_is_held_to_nothing_reads_all_its_shards_at_once(self):
        self.assertEqual(self.at_once('max', 1, 8), '8')


class ScoredSides(unittest.TestCase):
    """A score is made of the frozen side and of each other side read in every build, so that a reading the stop rule skipped does not lose the frozen figures."""
    def sides(self, exam=None, **read):
        with tempfile.TemporaryDirectory() as readings:
            for side, builds in read.items():
                for build in builds: pe.write_json(os.path.join(readings, side, build, 'report.json'), {})
            return subprocess.run(['sh', SCRIPT, 'scored-sides', readings], capture_output=True, text=True, timeout=60, env={**{k: v for k, v in os.environ.items() if k != 'EXAM'}, 'DEV_LOOP_BUILDS': '160=1 159=2', **({'EXAM': exam} if exam else {})})

    def test_every_side_read_in_every_build_is_scored(self):
        both_builds = ('160', '159')
        self.assertEqual(self.sides(frozen=both_builds, live=both_builds, macos=both_builds).stdout, 'frozen live macos\n')

    def test_a_side_not_read_in_every_build_is_left_out_and_said(self):
        done = self.sides(frozen=('160', '159'), live=('160',))
        self.assertEqual((done.returncode, done.stdout), (0, 'frozen\n'))
        self.assertIn('left out: live (not read in every build)', done.stderr)

    def test_macos_without_a_live_reading_beside_it_is_left_out(self):
        done = self.sides(frozen=('160', '159'), macos=('160', '159'))
        self.assertEqual(done.stdout, 'frozen\n')
        self.assertIn('left out: macos (no live reading to stand beside it)', done.stderr)

    def test_the_third_exam_scores_macos_beside_its_frozen_reading_as_it_reads_no_live_one(self):
        done = self.sides(exam='production-exam-3', frozen=('160', '159'), macos=('160', '159'))
        self.assertEqual(done.stdout, 'frozen macos\n')

    def test_the_fourth_exam_and_a_later_one_score_macos_beside_their_frozen_reading_and_the_steady_third_do_not(self):
        for exam, expected in (('production-exam-4', 'frozen macos\n'), ('production-exam-5', 'frozen macos\n'), ('production-exam-3-steady', 'frozen\n'), ('production-exam-2', 'frozen\n')):
            self.assertEqual(self.sides(exam=exam, frozen=('160', '159'), macos=('160', '159')).stdout, expected, exam)

    def test_without_the_frozen_reading_of_every_build_nothing_is_scored(self):
        done = self.sides(frozen=('160',), live=('160', '159'))
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('no frozen reading of every build', done.stderr)


class SidesMade(unittest.TestCase):
    """Only the sides a score is made of get a folder: an empty one of a side nobody read stops the table of units (A11-850)."""
    def made(self, sides):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(records, 'pack'), mock.patch.object(records, 'unpack'):
            pages, source, score = os.path.join(d, 'frozen-pages.json'), os.path.join(d, 'records'), os.path.join(d, 'score')
            pe.write_json(pages, {'sample': [{'url': 'http://copy.example/', 'address': 'http://copy.example/', 'live': 'https://p1.example/'}]})
            os.makedirs(os.path.join(source, records.PENDING))
            self.assertEqual(pe.main(['sides', pages, source, score, sides]), 0)
            return [side for side in ('frozen', 'live', 'macos') if os.path.exists(os.path.join(score, side))]

    def test_each_side_named_is_made_and_no_other(self):
        self.assertEqual(self.made('frozen macos'), ['frozen', 'macos'])
        self.assertEqual(self.made('frozen live'), ['frozen', 'live'])
        self.assertEqual(self.made('frozen live macos'), ['frozen', 'live', 'macos'])

    def test_the_frozen_side_is_made_whatever_is_named(self):
        self.assertEqual(self.made('frozen'), ['frozen'])
        self.assertEqual(self.made('macos'), ['frozen', 'macos'])

    def test_a_score_makes_the_sides_it_is_going_to_score(self):
        with tempfile.TemporaryDirectory() as home:
            for side in ('frozen', 'macos'): pe.write_json(os.path.join(home, 'exam', 'readings', side, '160', 'report.json'), {})
            log, stand_in = os.path.join(home, 'args'), os.path.join(home, 'bin', 'python3')
            os.makedirs(os.path.dirname(stand_in))
            with open(stand_in, 'w') as f: f.write(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{log}"\nexit 9\n')      # the score stops at its first python3
            os.chmod(stand_in, 0o755)
            pages = os.path.join(home, 'frozen-pages.json'); pe.write_json(pages, {})
            done = subprocess.run(['sh', SCRIPT, 'in-scope-score', pages, os.path.join(home, 'out')], capture_output=True, text=True, timeout=60,
                                  env={**os.environ, 'HOME': home, 'FROZEN_HOME': os.path.join(home, 'exam'), 'EXAM': 'production-exam-4', 'DEV_LOOP_BUILDS': '160=1', 'PATH': f'{os.path.dirname(stand_in)}:{os.environ["PATH"]}'})
            self.assertEqual(done.returncode, 9, done.stderr)
            with open(log) as f: passed = f.read().splitlines()
        self.assertEqual(passed[1:], ['sides', pages, os.path.join(home, 'exam', 'records'), os.path.join(home, 'exam', 'score'), 'frozen macos'])


PRINTS_AN_ADDRESS = {'status': 200, 'capture': {'structure': {'headings': ['your address is 192.0.2.1, heading, level 1']}}}


class SidesOfAPageThatPrintsAnAddress(unittest.TestCase):
    """A11-1144: a score's rounds stay on the host, so a page that shows its visitor's address does not stop the score."""
    def test_every_side_is_packed(self):
        with tempfile.TemporaryDirectory() as d:
            pages, source, score = os.path.join(d, 'frozen-pages.json'), os.path.join(d, 'records'), os.path.join(d, 'score')
            sample = [{'url': 'http://copy.example/', 'address': 'http://copy.example/', 'live': 'https://p1.example/'}]
            pe.write_json(pages, {'sample': sample})
            names = records.names_of('http://copy.example/')
            for name in names: pe.write_json(os.path.join(source, name), PRINTS_AN_ADDRESS)
            pe.write_json(os.path.join(source, records.PENDING, 'fj-1.json'), {'job': 'fj-1', 'submittedAt': '2026-12-30T00:00:00Z', 'names': {'http://copy.example/': {str(k + 1): name for k, name in enumerate(names)}}})
            self.assertEqual(pe.main(['sides', pages, source, score, 'frozen live macos']), 0)
            for side in ('frozen', 'live', 'macos'):
                self.assertTrue(os.path.exists(os.path.join(score, side, 'round', records.ARCHIVE)), side)


class LeaveOut(unittest.TestCase):
    """What a score's results may not take to where they are committed (A11-1144)."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        self.results = os.path.join(d.name, 'score', 'results')
        self.aside = os.path.join(d.name, 'score', 'left-out')
        os.makedirs(self.results)

    def write(self, name, content):
        path = os.path.join(self.results, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f: f.write(content if isinstance(content, bytes) else content.encode())

    def leave_out(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): self.assertEqual(pe.main(['leave-out', self.results]), 0)
        return out.getvalue().splitlines(), err.getvalue()

    def test_a_refused_file_is_moved_aside_whole_and_named_without_what_it_holds(self):
        misses = os.path.join('held-out', '160', 'devtools-linux', 'misses.json')
        self.write(misses, '{"unit": "your address is 192.0.2.1"}')
        self.write('causes.txt', 'read from C:\\Users\\someone\\AppData')
        self.write(records.ARCHIVE, records.archive_of({'a.f1.json': json.dumps(PRINTS_AN_ADDRESS).encode(), 'b.f1.json': b'{"githubToken": "hunter2"}'}))
        self.write(records.MANIFEST, 'ab12  a.f1.json\n')
        names, said = self.leave_out()
        self.assertEqual(names, ['causes.txt', records.ARCHIVE, misses])
        self.assertEqual(sorted(os.listdir(self.results)), sorted(['held-out', records.MANIFEST]))
        for name in names:
            self.assertFalse(os.path.exists(os.path.join(self.results, name)), name)
            self.assertTrue(os.path.exists(os.path.join(self.aside, name)), name)
            self.assertIn(os.path.join(self.aside, name) + ' until the next score', said)
        for part in ('a.f1.json: holds an IPv4 address', 'b.f1.json: holds a key named like a secret', "causes.txt: holds a Windows user's folder", 'misses.json: holds an IPv4 address'):
            self.assertIn(part, said)
        for quoted in ('192.0.2.1', 'someone', 'hunter2', 'githubToken'): self.assertNotIn(quoted, said)

    def test_files_that_may_be_committed_stay(self):
        self.write('bars.txt', 'Edge 160.0.8195.19 on 10.0.26300.9711')
        self.write(records.ARCHIVE, records.archive_of({'a.f1.json': b'{"status": 200}'}))
        self.write(records.JOBS, '{"jobs": []}')
        self.assertEqual(self.leave_out(), ([], ''))
        self.assertEqual(sorted(os.listdir(self.results)), sorted(['bars.txt', records.ARCHIVE, records.JOBS]))
        self.assertFalse(os.path.exists(self.aside))


class OldWalk(unittest.TestCase):
    """The old walk's project: the tree's sample suite with `walk.ts` as it was before #103. Needs the history (ci.yml fetches it)."""
    def test_only_walk_ts_differs_and_it_is_the_pinned_one(self):
        suite = os.path.join(HERE, '..', 'sample-suite', 'tests', 'corpus')
        with tempfile.TemporaryDirectory() as folder:
            project, old = os.path.join(folder, '160'), os.path.join(folder, '160-old-walk')
            shutil.copytree(suite, os.path.join(project, 'tests', 'corpus'))
            done = subprocess.run(['sh', SCRIPT, 'old-walk-project', project, old], capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)
            def read(root, name):
                with open(os.path.join(root, 'tests', 'corpus', name), 'rb') as f: return f.read()
            walk = read(old, 'walk.ts')
            self.assertEqual(hashlib.sha1(b'blob %d\0' % len(walk) + walk).hexdigest(), 'a72a47554294e648f474476df3fffeb31bb20255')
            self.assertIn(b'i < MAX_STOPS && !cycled(stops)', walk)
            self.assertNotIn(b'i < MAX_STOPS && !cycled(stops)', read(project, 'walk.ts'))
            def files(root):
                corpus = os.path.join(root, 'tests', 'corpus')
                return sorted(os.path.relpath(os.path.join(at, name), corpus) for at, _, names in os.walk(corpus) for name in names)
            names = files(project)
            self.assertEqual(files(old), names)
            self.assertEqual([n for n in names if read(old, n) != read(project, n)], ['walk.ts'])


SERVER = '10.1.2.3'


def copy_of(port, host='capture-host'): return {'url': f'http://{host}:{port}/', 'address': f'http://{host}:{port}/', 'title': f'page {port}', 'live': f'https://{port}.example/'}


class ExamHome(unittest.TestCase):
    """An exam's home and results folder, and the script itself from `in-scope` (no systemd scope) over them, with an `npx` that reads nothing: a reading that goes on removes the earlier one and then fails."""
    BUILD = '160'

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = folder.name; self.exam = os.path.join(self.home, 'exam'); self.bin = os.path.join(self.home, 'bin')
        os.makedirs(os.path.join(self.exam, 'projects', self.BUILD, 'node_modules', '@playwright')); os.makedirs(self.bin)
        self.results = os.path.join(self.home, 'results')
        self.host_pages(18101); self.exam_pages(18101); pe.write_json(os.path.join(self.exam, 'serve.json'), {'bind': SERVER})
        with open(os.path.join(self.bin, 'npx'), 'w') as f: f.write('#!/bin/sh\nexit 1\n')
        os.chmod(os.path.join(self.bin, 'npx'), 0o755)

    def host_pages(self, *ports, name='frozen-pages-real.json'):
        path = os.path.join(self.exam, name)
        pe.write_json(path, {'rule': 'gate', 'sample': [copy_of(port, SERVER) for port in ports]})
        return path

    def exam_pages(self, *ports): pe.write_json(os.path.join(self.results, 'frozen-pages.json'), {'sample': [copy_of(port) for port in ports]})

    def reading(self, walk='', side='frozen'):
        path = os.path.join(self.exam, f'readings{walk}', side, self.BUILD, 'report.json')
        pe.write_json(path, {'the': 'scored reading'})
        return path

    def read(self, walk='', side='frozen', **env):
        clean = {k: v for k, v in os.environ.items() if k not in ('EXAM', 'FROZEN_RECORDS_DIR', 'PASS_SCOPE_MAIN', 'SHARDS')}
        return subprocess.run(['sh', SCRIPT, 'in-scope', side, self.BUILD, '1', walk], capture_output=True, text=True, timeout=60,
                              env={**clean, 'HOME': self.home, 'FROZEN_HOME': self.exam, 'EXAM_RESULTS': self.results, 'PATH': f'{self.bin}:{os.environ["PATH"]}', **env})

    def files(self):
        found = {}
        for folder, _, names in os.walk(self.exam):
            for name in names:
                with open(os.path.join(folder, name), 'rb') as f: found[os.path.relpath(os.path.join(folder, name), self.exam)] = f.read()
        return found

    def assert_read_goes_on(self, **env):
        path = self.reading()
        done = self.read(**env)
        self.assertNotIn('already scored', done.stderr)
        self.assertNotIn('Nothing was read or removed', done.stderr)
        self.assertFalse(os.path.exists(path), done.stderr)
        return done


class ScoredReading(ExamHome):
    """A11-926: `read` removes a side's reading of a build before it reads, so it refuses one the home holds a score of."""
    OTHER = '159'
    STARTED, FINISHED = '2026-01-02T20:08:00Z', '2026-01-02T20:41:00Z'

    def score(self, side='frozen', builds=(ExamHome.BUILD,), walk=''):
        path = os.path.join(self.exam, f'score{walk}', side, 'round', records.RUNS)
        pe.write_json(path, {f'devtools-linux/{b}': {'chromium': b, 'startedAt': self.STARTED, 'finishedAt': self.FINISHED} for b in builds})
        return path

    def kept(self):
        found = {}
        for name in sorted(os.listdir(self.exam)):
            if not name.startswith(('readings', 'score')): continue
            for folder, _, files in os.walk(os.path.join(self.exam, name)):
                for file in files:
                    with open(os.path.join(folder, file), 'rb') as f: found[os.path.relpath(os.path.join(folder, file), self.exam)] = f.read()
        return found

    def assert_refuses(self, walk='', side='frozen'):
        """`walk` is the suffix `in-scope` is given, and what the walk's `readings` and `score` folders end in. Nothing under either changes, and no pages file or batches are written."""
        entries, files = sorted(os.listdir(self.exam)), self.kept()
        done = self.read(walk, side)
        self.assertNotEqual(done.returncode, 0)
        score, readings = os.path.join(self.exam, f'score{walk}'), os.path.join(self.exam, f'readings{walk}')
        self.assertIn(f'{side} {self.BUILD} is already scored in {score}, from the reading of {self.STARTED} to {self.FINISHED}', done.stderr)
        self.assertIn('read into a FROZEN_HOME of its own', done.stderr)
        self.assertIn(f'move {score} and {readings} aside together, as score-<why> and readings-<why>', done.stderr)
        self.assertEqual((sorted(os.listdir(self.exam)), self.kept()), (entries, files))

    def test_a_scored_reading_is_refused_and_stays_as_it_was(self):
        self.reading(); self.score(builds=(self.OTHER, self.BUILD))
        self.assert_refuses()

    def test_a_scored_live_reading_is_refused_before_the_live_pages_are_written(self):
        self.reading(side='live'); self.score('live')
        self.assert_refuses(side='live')

    def test_a_scored_side_whose_reading_is_gone_is_refused_and_none_is_made(self):
        self.score()
        self.assert_refuses()
        self.assertFalse(os.path.exists(os.path.join(self.exam, 'readings')))

    def test_the_old_walk_is_guarded_by_its_own_score(self):
        self.reading('-old-walk'); self.score(walk='-old-walk')
        os.makedirs(os.path.join(self.exam, 'projects', f'{self.BUILD}-old-walk'))
        self.assert_refuses('-old-walk')

    def test_a_home_with_no_score_is_read(self):
        self.assert_read_goes_on()

    def test_a_side_folder_that_nobody_scored_does_not_refuse(self):
        os.makedirs(os.path.join(self.exam, 'score', 'frozen', 'round'))
        self.assert_read_goes_on()

    def test_a_score_of_the_other_build_does_not_refuse(self):
        self.score(builds=(self.OTHER,))
        self.assert_read_goes_on()

    def test_a_score_of_the_other_walk_does_not_refuse(self):
        self.score(walk='-old-walk')
        self.assert_read_goes_on()

    def test_a_score_of_another_side_does_not_refuse(self):
        self.score('live'); self.score('macos')
        self.assert_read_goes_on()

    def test_a_score_that_cannot_be_read_refuses(self):
        path = self.reading()
        with open(self.score(), 'w') as f: f.write('{ half')
        done = self.read()
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('JSONDecodeError', done.stderr)
        self.assertTrue(os.path.exists(path), done.stderr)


class OtherPages(ExamHome):
    """A11-1145: `read frozen` reads what the host's frozen-pages-real.json lists, so it refuses one that does not list the exam's pages."""
    def assert_refuses(self, *said, **env):
        self.reading()
        before = self.files()
        done = self.read(**env)
        self.assertNotEqual(done.returncode, 0)
        for text in said: self.assertIn(text, done.stderr)
        self.assertNotIn(SERVER, done.stderr.replace(self.home, ''))
        self.assertEqual(self.files(), before)
        self.assertFalse(os.path.exists(os.path.join(self.exam, 'batches')))
        return done.stderr

    def cut(self):
        return subprocess.run([sys.executable, pe.__file__, 'cut-to-exam', os.path.join(self.results, 'frozen-pages.json'), self.exam], capture_output=True, text=True, timeout=60)

    def ports(self, name='frozen-pages-real.json'): return [int(p['address'].split(':')[-1].strip('/')) for p in pe.load(os.path.join(self.exam, name))['sample']]

    def test_a_file_with_more_pages_than_the_exam_is_refused(self):
        self.host_pages(*range(18101, 18109))
        said = self.assert_refuses('8 pages against 1', '7 only on the host, at port 18102, 18103, 18104, 18105, 18106, ...')
        self.assertNotIn('only in the exam', said)

    def test_a_refused_reading_of_an_exam_with_records_writes_no_pages_file_for_it(self):
        self.host_pages(18101, 18102); os.makedirs(os.path.join(self.exam, 'records'))
        self.assert_refuses('2 pages against 1', EXAM='production-exam-3')
        self.assertFalse(os.path.exists(os.path.join(self.exam, 'frozen-pages-read.json')))

    def test_a_file_that_lacks_an_exam_page_is_refused(self):
        self.exam_pages(18101, 18102)
        said = self.assert_refuses('1 pages against 2', '1 only in the exam, at port 18102')
        self.assertNotIn('only on the host', said)

    def test_a_file_with_as_many_pages_and_one_other_is_refused(self):
        self.host_pages(18101, 18103); self.exam_pages(18101, 18102)
        self.assert_refuses('1 only on the host, at port 18103', '1 only in the exam, at port 18102')

    def test_a_page_listed_twice_counts(self):
        self.host_pages(18101, 18101)
        self.assert_refuses('2 pages against 1', '1 only on the host, at port 18101')

    def test_the_same_pages_in_another_order_are_read(self):
        self.host_pages(18102, 18101); self.exam_pages(18101, 18102)
        self.assert_read_goes_on()

    def test_an_exam_with_no_pages_file_is_refused(self):
        shutil.rmtree(self.results)
        said = self.assert_refuses('frozen-pages.json: `production_exam.py exam-pages` writes it')
        self.assertNotIn('Traceback', said)

    def test_a_home_with_no_serve_json_is_refused(self):
        os.remove(os.path.join(self.exam, 'serve.json'))
        said = self.assert_refuses("serve.json: it says the server's address")
        self.assertNotIn('Traceback', said)

    def test_the_results_folder_is_the_exam_s_own_unless_another_is_named(self):
        self.assert_refuses('results/production-exam-9/frozen-pages.json', EXAM='production-exam-9', EXAM_RESULTS='')

    def test_a_wide_set_has_no_pages_file_and_is_read(self):
        shutil.rmtree(self.results)
        self.assert_read_goes_on(EXAM='wide-set-1')

    def test_the_live_side_is_not_checked_and_takes_its_pages_from_the_same_folder(self):
        self.host_pages(18101, 18102)
        done = self.read(side='live')
        self.assertNotIn('does not list', done.stderr)
        self.assertEqual([p['address'] for p in pe.load(os.path.join(self.exam, 'live-pages.json'))['sample']], ['https://18101.example/'])

    def test_an_address_that_only_begins_like_the_server_s_is_not_the_server_s(self):
        self.assertEqual(pe.as_committed(f'http://{SERVER}4:18101/', SERVER), f'http://{SERVER}4:18101/')
        pe.write_json(os.path.join(self.exam, 'frozen-pages-real.json'), {'sample': [copy_of(18101, f'{SERVER}4')]})
        self.assert_refuses('1 only on the host, at port 18101', '1 only in the exam, at port 18101')

    def test_the_command_the_refusal_prints_makes_the_next_read_go_on(self):
        self.host_pages(18101, 18102)
        command = self.assert_refuses("To cut the host's file").strip().splitlines()[-1].strip()
        subprocess.run(command, shell=True, check=True, capture_output=True, timeout=60)
        self.assert_read_goes_on()

    def test_a_cut_keeps_the_host_s_own_entries_in_the_exam_s_order(self):
        path = self.host_pages(18101, 18102, 18103); self.exam_pages(18103, 18101)
        with open(path, 'rb') as f: before = f.read()
        done = self.cut()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('2 of 3 pages kept', done.stdout)
        self.assertEqual(pe.load(os.path.join(self.exam, 'frozen-pages-real.json')), {'rule': 'gate', 'sample': [copy_of(18103, SERVER), copy_of(18101, SERVER)]})
        with open(os.path.join(self.exam, 'frozen-pages-real-all.json'), 'rb') as f: self.assertEqual(f.read(), before)
        self.assertEqual(sorted(name for name in os.listdir(self.exam) if name.endswith('.new')), [])

    def test_a_second_cut_leaves_the_first_list_kept(self):
        self.host_pages(18101, 18102, 18103); self.exam_pages(18101, 18102); self.cut()
        self.exam_pages(18101); self.cut()
        self.assertEqual((self.ports(), self.ports('frozen-pages-real-all.json')), ([18101], [18101, 18102, 18103]))

    def test_a_list_written_since_the_first_cut_is_kept_too(self):
        self.host_pages(18101, 18102); self.exam_pages(18101); self.cut()
        self.host_pages(18101, 18103); self.cut()
        self.host_pages(18101, 18104); self.cut()
        self.assertEqual([self.ports(f'frozen-pages-real-all{n}.json') for n in ('', '-2', '-3')], [[18101, 18102], [18101, 18103], [18101, 18104]])

    def test_a_first_list_that_the_file_did_not_come_from_is_not_offered(self):
        self.host_pages(18101, 18102); self.exam_pages(18101); self.cut()
        self.host_pages(18103); self.exam_pages(18102)
        done = self.cut()
        self.assertIn('Nothing was written.', done.stderr)
        self.assertNotIn('copy it over', done.stderr)

    def test_a_cut_of_a_file_without_an_exam_page_writes_nothing(self):
        self.host_pages(18101, 18103); self.exam_pages(18101, 18102)
        before = self.files()
        done = self.cut()
        self.assertEqual(done.returncode, 1)
        self.assertIn("does not list 1 of the exam's pages, at port 18102. Nothing was written.", done.stderr)
        self.assertNotIn('copy it over', done.stderr)
        self.assertEqual(self.files(), before)

    def test_a_cut_that_needs_a_page_of_the_first_list_says_where_it_is(self):
        self.host_pages(18101, 18102); self.cut(); self.exam_pages(18102)
        self.assertIn('frozen-pages-real-all.json is the list from before the first cut: copy it over', self.cut().stderr)

    def test_a_cut_of_a_file_that_already_lists_the_exam_s_pages_leaves_it(self):
        self.host_pages(18102, 18101); self.exam_pages(18101, 18102)
        before = self.files()
        done = self.cut()
        self.assertIn("lists the exam's pages already", done.stdout)
        self.assertEqual(self.files(), before)


if __name__ == '__main__': unittest.main()


def fake_exam_home(home, names=('p1', 'p2', 'p3')):
    """An exam home with `frozen-pages-real.json` of pages, and records that say each page's own viewport (or none)."""
    exam = os.path.join(home, 'exam')
    os.makedirs(os.path.join(exam, 'records'))
    return exam


class RecordedViewport(unittest.TestCase):
    """A frozen reading reads each page at the viewport its own fleet records say (A11-665), where the exam's records are there."""
    def pages_of_side(self, with_records, name='production-exam-3'):
        import capture_fleet, fleet_capture as fc
        with tempfile.TemporaryDirectory() as home:
            exam = fake_exam_home(home)
            sample = [page(1), page(2)]
            pe.write_json(os.path.join(exam, 'frozen-pages-real.json'), {'sample': sample})
            if with_records:
                address = sample[0]['url']
                pe.write_json(os.path.join(exam, 'records', capture_fleet.file_name(fc.named(address, [address]), 1)), {'capture': {'environment': {'innerWidth': 1920, 'innerHeight': 1009}}})
            else: shutil.rmtree(os.path.join(exam, 'records'))
            clean = {k: v for k, v in os.environ.items() if k not in ('EXAM', 'FROZEN_HOME', 'FROZEN_RECORDS_DIR')}
            done = subprocess.run(['sh', SCRIPT, 'pages-of-side', 'frozen'], capture_output=True, text=True, timeout=60, env={**clean, 'HOME': home, 'FROZEN_HOME': exam, 'EXAM': name})
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout.strip().replace(exam, '~'), pe.load(done.stdout.strip())['sample']

    def test_a_page_carries_the_viewport_its_records_say_and_one_with_none_carries_none(self):
        where, sample = self.pages_of_side(True)
        self.assertEqual(where, '~/frozen-pages-read.json')
        self.assertEqual(sample[0]['viewport'], {'width': 1920, 'height': 1009})
        self.assertNotIn('viewport', sample[1])

    def test_the_fourth_exam_and_a_later_one_read_each_page_at_its_records_viewport_too(self):
        for name in ('production-exam-4', 'production-exam-5', 'production-exam-12'):
            where, sample = self.pages_of_side(True, name)
            self.assertEqual(where, '~/frozen-pages-read.json', name)
            self.assertEqual(sample[0]['viewport'], {'width': 1920, 'height': 1009}, name)

    def test_the_steady_third_exams_folder_is_no_exam_of_that_name_and_is_read_as_it_was(self):
        where, _ = self.pages_of_side(True, 'production-exam-3-steady')
        self.assertEqual(where, '~/frozen-pages-real.json')

    def test_the_first_two_exams_are_read_as_they_were_whatever_records_are_there(self):
        for name in ('production-exam', 'production-exam-2'):
            where, sample = self.pages_of_side(True, name)
            self.assertEqual(where, '~/frozen-pages-real.json', name)
            self.assertTrue(all('viewport' not in p for p in sample))

    def test_with_no_records_the_pages_are_read_as_they_are(self):
        where, sample = self.pages_of_side(False)
        self.assertEqual(where, '~/frozen-pages-real.json')
        self.assertTrue(all('viewport' not in p for p in sample))

    def test_the_login_check_looks_at_the_pages_at_the_window_foresay_reads_them_in(self):
        for exam, window in (('production-exam', '(1008, 729)'), ('production-exam-2', '(1008, 729)'), ('production-exam-3', '(1920, 1009)'), ('production-exam-4', '(1920, 1009)')):
            clean = {k: v for k, v in os.environ.items() if k != 'EXAM'}
            done = subprocess.run([sys.executable, '-c', 'import production_exam as pe; print(pe.WINDOW)'], capture_output=True, text=True, cwd=HERE, env={**clean, 'EXAM': exam})
            self.assertEqual(done.stdout.strip(), window, exam)


class Shards(unittest.TestCase):
    """SHARDS=8 deals the pages into 8 shards the reading runs side by side, and the merge refuses a shard that is missing (A11-665)."""
    def pages(self, count=24): return {'sample': [page(n) for n in range(count)], 'round': 'production-exam-3'}

    def test_every_page_is_in_exactly_one_of_eight_shards(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, 'pages.json'); pe.write_json(source, self.pages())
            done = subprocess.run([sys.executable, os.path.join(HERE, 'shard_pages.py'), source, '8', os.path.join(folder, 'out')], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            dealt = [p['url'] for n in range(1, 9) for p in pe.load(os.path.join(folder, 'out', f'shard-{n}.json'))['sample']]
        self.assertEqual(sorted(dealt), sorted(p['url'] for p in self.pages()['sample']))
        self.assertEqual(len(dealt), len(set(dealt)))

    def test_the_script_reads_how_many_shards_it_is_asked_for_and_defaults_to_one(self):
        with open(SCRIPT, encoding='utf-8') as f: text = f.read()
        self.assertIn('SHARDS="${SHARDS:-1}"', text)
        self.assertNotIn('budget run --name', text)      # A11-1177: the reading's one lease is reading_turn.py's
        self.assertNotIn('4173', text)      # the suite's config names its own free port (A11-654): nothing here rewrites a fixed one
        self.assertIn('env -u SAMPLE_SUITE_PORT', text)      # a port pinned for the whole exam would put every shard on one port

    def test_a_merge_without_one_of_its_eight_shards_is_refused_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, 'pages.json'); pe.write_json(source, self.pages())
            for n in range(1, 8):
                run = os.path.join(folder, 'shards', f'shard-{n}', 'held-out', '160', 'devtools-1')
                os.makedirs(run)
                pe.write_json(os.path.join(run, 'report.json'), {'config': {'version': '1.66.0'}, 'suites': []})
                pe.write_json(os.path.join(run, 'run.json'), {'workers': [], 'tests': 0, 'flags': 0, 'lostEvents': 0, 'recordsOutsideAnyTest': 0, 'wallMs': 1, 'drainMs': 1, 'failures': []})
                pe.write_json(os.path.join(run, 'times.json'), {'reading': 'devtools-linux', 'set': 'held-out', 'chromium': '160', 'run': 1, 'startedAt': 'a', 'finishedAt': 'b', 'workers': 1})
            done = subprocess.run([sys.executable, os.path.join(HERE, 'merge_shards.py'), os.path.join(folder, 'shards'), os.path.join(folder, 'merged'), '--pages', source, '--shards', '8'], capture_output=True, text=True)
            self.assertNotEqual(done.returncode, 0)
            self.assertFalse(os.path.exists(os.path.join(folder, 'merged')))


SUITE_CONFIG = 'const port = process.env.SAMPLE_SUITE_PORT ?? await freePort(); baseURL: `http://127.0.0.1:${port}`'


class ShardedReading(unittest.TestCase):
    """The sharded path of `in-scope`, run for real with an `npx` that only says what it was run with: each shard gets its own copy of the project, run with a pinned SAMPLE_SUITE_PORT cleared (A11-665, A11-654), inside
    the reading's one lease, which no shard asks for again (A11-1177)."""
    def run_sharded(self, shards, **env):
        with tempfile.TemporaryDirectory() as home:
            exam, bin_dir = os.path.join(home, 'exam'), os.path.join(home, 'bin')
            project = os.path.join(exam, 'projects', '160')
            os.makedirs(os.path.join(project, 'node_modules', '@playwright')); os.makedirs(bin_dir)
            with open(os.path.join(project, 'base.config.ts'), 'w') as f: f.write(SUITE_CONFIG + '\n')
            pe.write_json(os.path.join(exam, 'frozen-pages-real.json'), {'sample': [page(n) for n in range(6)]})
            pe.write_json(os.path.join(home, 'results', 'frozen-pages.json'), {'sample': [page(n) for n in range(6)]}); pe.write_json(os.path.join(exam, 'serve.json'), {'bind': SERVER})
            log, ran = os.path.join(home, 'atomaut.log'), os.path.join(home, 'ran.log')
            with open(os.path.join(home, 'memory.high'), 'w') as f: f.write('max\n')      # the pass is held to nothing, whatever group the test runs in
            # a copy runs in place: its memory limit is a systemd scope (copy_limit.sh), which this test is not about and not every host can make
            for name, body in (('atomaut', f'echo "$*" >> "{log}"'), ('sh', 'case "$1" in */copy_limit.sh) shift 2; exec "$@" ;; esac\nexec /bin/sh "$@"'),
                               ('npx', f'echo "start" >> "{ran}"; echo "port=${{SAMPLE_SUITE_PORT-none}}" >> "{ran}"; echo "config=$(cat base.config.ts)" >> "{ran}"; sleep 1; echo "end" >> "{ran}"')):
                with open(os.path.join(bin_dir, name), 'w') as f: f.write(f'#!/bin/sh\n{body}\n')
                os.chmod(os.path.join(bin_dir, name), 0o755)
            done = subprocess.run(['sh', SCRIPT, 'in-scope', 'frozen', '160', '8'], capture_output=True, text=True, timeout=60,
                                  env={**clean_env('EXAM', 'FROZEN_RECORDS_DIR', 'PASS_SCOPE_MAIN', 'ATOMAUT_BUDGET_MEMORY'), 'COPY_LIMIT_PASS_GROUP': home, 'HOME': home, 'FROZEN_HOME': exam, 'EXAM': 'production-exam-3', 'EXAM_RESULTS': os.path.join(home, 'results'), 'SHARDS': str(shards),
                                       'SAMPLE_SUITE_PORT': '4173', 'PATH': f'{bin_dir}:{path_without_atomaut()}', **env})
            said = []
            if os.path.exists(ran):
                with open(ran) as f: said = f.read().splitlines()
            return done, os.path.exists(log), said

    def test_each_shard_has_a_copy_and_a_port_of_its_own_and_asks_for_no_lease(self):
        done, asked, said = self.run_sharded(3)
        self.assertEqual(said.count('start'), 3, done.stderr)
        self.assertFalse(asked, done.stderr)
        self.assertEqual(said.count('port=none'), 3, said)      # a port pinned in the exam's shell is not given to the shards
        self.assertEqual(said.count(f'config={SUITE_CONFIG}'), 3, said)      # the copy's config is the suite's own: the script rewrites nothing

    def test_no_more_shards_are_read_at_once_than_the_lease_carries(self):
        for lease, at_once in (({}, 3), ({'ATOMAUT_BUDGET_JOBS': '2'}, 1), ({'ATOMAUT_BUDGET_JOBS': '20', 'ATOMAUT_BUDGET_MEMORY': str(4 * GIB)}, 2)):
            with self.subTest(lease):
                done, _, said = self.run_sharded(3, **lease)
                running, most = 0, 0
                for line in said:
                    running += {'start': 1, 'end': -1}.get(line, 0); most = max(most, running)
                self.assertEqual(most, at_once, done.stderr)

    def test_a_reading_with_a_shard_that_wrote_nothing_is_not_kept(self):
        done, _, _ = self.run_sharded(3)
        self.assertNotEqual(done.returncode, 0)
