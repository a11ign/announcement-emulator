"""A11-798: the fifth production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_5.py'   (from the repository root)"""
import json, os, subprocess, sys, tempfile, unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
import production_exam as pe
import exam_interval as interval
import capture_fleet

HERE = os.path.dirname(os.path.abspath(__file__))


def in_exam(exam, code):
    clean = {k: v for k, v in os.environ.items() if k != 'EXAM'}
    done = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=HERE, env={**clean, 'EXAM': exam})
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


class Registered(unittest.TestCase):
    def test_exam_5_takes_48_pages_and_freezes_with_at_least_44(self):
        self.assertEqual(in_exam('production-exam-5', 'import production_exam as pe; print(pe.MOST, pe.FEWEST_FROZEN)'), '48 44')

    def test_exam_5_is_taken_in_turn_and_read_at_1920x1009(self):
        self.assertEqual(in_exam('production-exam-5', "import production_exam as pe, inspect; print(inspect.signature(pe.take_first_passing).parameters['interleave'].default, pe.WINDOW)"), 'True (1920, 1009)')

    def test_the_earlier_exams_keep_their_values(self):
        expected = {'production-exam': ('30 26', 'False', '(1008, 729)'), 'production-exam-2': ('30 26', 'False', '(1008, 729)'), 'production-exam-3': ('24 22', 'False', '(1920, 1009)'), 'production-exam-4': ('30 26', 'True', '(1920, 1009)')}
        for exam, (sizes, turn, window) in expected.items():
            got = in_exam(exam, "import production_exam as pe, inspect; print(pe.MOST, pe.FEWEST_FROZEN, '|', inspect.signature(pe.take_first_passing).parameters['interleave'].default, '|', pe.WINDOW)")
            self.assertEqual(got, f'{sizes} | {turn} | {window}', exam)

    WORKFLOW = os.path.join(HERE, '..', '..', '.github', 'workflows', 'production-exam.yml')

    def workflow(self):
        with open(self.WORKFLOW, encoding='utf-8') as f: return yaml.safe_load(f)

    def name_check_script(self):
        steps = [s for job in self.workflow()['jobs'].values() for s in job.get('steps', [])]
        found = [s['run'] for s in steps if 'not one exam' in s.get('run', '')]
        self.assertEqual(len(found), 1)
        return found[0]

    def run_name_check(self, exam):
        with tempfile.TemporaryDirectory(prefix='ae-wf-') as d:
            out = os.path.join(d, 'output')
            done = subprocess.run(['sh', '-c', self.name_check_script()], capture_output=True, text=True, env={'PATH': os.environ['PATH'], 'ASKED': exam, 'BEFORE': '', 'SHA': 'x', 'REPOSITORY': 'x/y', 'GITHUB_OUTPUT': out})
            return done.returncode, (open(out, encoding='utf-8').read() if os.path.exists(out) else '')

    def test_the_workflow_is_a_workflow_that_starts_on_each_exams_stamp_including_exam_5(self):
        triggers = self.workflow()[True]      # YAML reads the key `on` as true
        self.assertEqual([p for p in triggers['push']['paths'] if p.endswith('macos-run.txt')], [f'middleware/results/{e}/macos-run.txt' for e in ('production-exam', 'production-exam-2', 'production-exam-3', 'production-exam-4', 'production-exam-5', 'production-exam-6', 'production-exam-7')])
        self.assertIn('workflow_dispatch', triggers)

    def test_the_name_check_lets_exam_5_through_and_refuses_another_name(self):
        self.assertEqual(self.run_name_check('production-exam-5'), (0, 'exam=production-exam-5\n'))
        for exam in ('production-exam', 'production-exam-4'): self.assertEqual(self.run_name_check(exam)[0], 0, exam)
        for exam in ('production-exam-8', 'production-exam-55', 'production-exam-5 production-exam-4'): self.assertEqual(self.run_name_check(exam)[0], 1, exam)


def listed(n, role):
    return {'address': f'http://frozen:18600/{n}/', 'live': f'https://p{n}.example/', 'category': 'gov', 'role': role}


def selection(exams=40, reserves=8):
    return {'sample': [listed(n, 'exam') for n in range(exams)] + [listed(100 + n, 'reserve') for n in range(reserves)]}


class ExamPages(unittest.TestCase):
    def test_with_nothing_lost_the_exam_is_the_40_and_no_reserve_is_used(self):
        chosen, swaps = pe.choose_exam(selection(), {})
        self.assertEqual([p['address'] for p in chosen], [p['address'] for p in selection()['sample'][:40]])
        self.assertEqual(swaps, [])

    def test_a_lost_page_gives_its_place_to_the_next_reserve_in_listed_order(self):
        s = selection()
        lost = {s['sample'][3]['address']: 'a capture failed for a URL mismatch: not retried', s['sample'][7]['address']: 'browser error page'}
        chosen, swaps = pe.choose_exam(s, lost)
        self.assertEqual(len(chosen), 40)
        self.assertEqual(chosen[3]['address'], 'http://frozen:18600/100/')
        self.assertEqual(chosen[7]['address'], 'http://frozen:18600/101/')
        self.assertEqual([(w['out'], w['in']) for w in swaps], [('http://frozen:18600/3/', 'http://frozen:18600/100/'), ('http://frozen:18600/7/', 'http://frozen:18600/101/')])

    def test_a_lost_reserve_is_passed_over_and_the_next_one_is_taken(self):
        s = selection()
        lost = {'http://frozen:18600/0/': 'browser error page', 'http://frozen:18600/100/': 'browser error page'}
        chosen, swaps = pe.choose_exam(s, lost)
        self.assertEqual(chosen[0]['address'], 'http://frozen:18600/101/')
        self.assertIn(('http://frozen:18600/100/', None), [(w['out'], w['in']) for w in swaps])

    def test_when_the_reserves_run_out_the_exam_goes_on_with_fewer_pages(self):
        s = selection(reserves=1)
        lost = {'http://frozen:18600/1/': 'x', 'http://frozen:18600/2/': 'y'}
        chosen, swaps = pe.choose_exam(s, lost)
        self.assertEqual(len(chosen), 39)
        self.assertEqual([w['in'] for w in swaps], ['http://frozen:18600/100/', None])

    def test_a_reserve_is_used_once_and_no_page_comes_in_twice(self):
        s = selection()
        lost = {p['address']: 'x' for p in s['sample'][:5]}
        chosen, _ = pe.choose_exam(s, lost)
        self.assertEqual(len({p['address'] for p in chosen}), 40)

    def test_a_selection_without_40_pages_marked_exam_is_refused(self):
        with self.assertRaises(ValueError): pe.choose_exam(selection(exams=39), {})


def record(address, title='Home', status=200, shown=None):
    return {'status': status, 'capture': {'url': shown or address, 'structure': {'headings': []}, 'interaction': {'focusOrder': []}, 'diagnostics': [{'event': 'documentReady', 'title': title}]}}


class Lost(unittest.TestCase):
    def folder(self, pages):
        d = tempfile.mkdtemp(prefix='ae-exam5-')
        for address, passes in pages.items():
            for k, rec in enumerate(passes, 1):
                if rec is not None:
                    with open(os.path.join(d, capture_fleet.file_name(address, k)), 'w', encoding='utf-8') as f: json.dump(rec, f)
        return d

    def test_a_page_with_two_good_passes_is_kept(self):
        a = 'http://frozen:18600/a/'
        self.assertEqual(pe.lost_pages(self.folder({a: [record(a), record(a)]}), [a]), {})

    def test_a_missing_or_failed_pass_puts_the_page_out(self):
        a, b = 'http://frozen:18600/a/', 'http://frozen:18600/b/'
        out = pe.lost_pages(self.folder({a: [None, record(a)], b: [record(b), {'status': 500, 'capture': {'error': 'timeout'}}]}), [a, b])
        self.assertEqual(out, {a: pe.NOT_CAPTURED, b: pe.NOT_CAPTURED})

    def test_two_passes_that_differ_in_title_put_the_page_out(self):
        a = 'http://frozen:18600/a/'
        out = pe.lost_pages(self.folder({a: [record(a, 'One'), record(a, 'Two')]}), [a])
        self.assertTrue(out[a].startswith('differ between boxes'))

    def test_a_url_mismatch_puts_the_page_out_and_is_never_retried(self):
        a = 'http://frozen:18600/a/'
        bad = {'status': 500, 'capture': {'error': pe.NOT_THE_PAGE}}
        self.assertEqual(pe.lost_pages(self.folder({a: [bad, record(a)]}), [a])[a], 'a capture failed for a URL mismatch: not retried')


class Interval(unittest.TestCase):
    PAGES = {f'p{n}': {'units': 100 + n, 'agreed': 90 + n % 7} for n in range(40)}

    def test_the_interval_holds_the_figure_and_is_the_same_every_time(self):
        first, second = interval.interval(self.PAGES), interval.interval(self.PAGES)
        self.assertEqual(first, second)
        self.assertLessEqual(first['low'], first['figure']); self.assertLessEqual(first['figure'], first['high'])
        self.assertEqual((first['pages'], first['units']), (40, sum(c['units'] for c in self.PAGES.values())))

    def test_the_figure_is_agreed_units_over_all_units(self):
        self.assertEqual(interval.interval({'a': {'units': 10, 'agreed': 9}, 'b': {'units': 30, 'agreed': 15}}, resamples=50)['figure'], 24 / 40)

    def test_pages_that_all_agree_give_a_point(self):
        found = interval.interval({'a': {'units': 10, 'agreed': 10}, 'b': {'units': 5, 'agreed': 5}}, resamples=100)
        self.assertEqual((found['low'], found['high']), (1.0, 1.0))

    def test_another_seed_may_move_the_ends_and_no_unit_means_no_interval(self):
        with self.assertRaises(ValueError): interval.interval({'a': {'units': 0, 'agreed': 0}})

    def test_percentiles_interpolate(self):
        self.assertEqual(interval.percentile([0, 10], 0.5), 5)
        self.assertEqual(interval.percentile([1, 2, 3, 4, 5], 0.25), 2)


if __name__ == '__main__': unittest.main()
