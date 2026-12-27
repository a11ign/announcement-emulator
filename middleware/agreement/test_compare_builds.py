"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

The rule of middleware/results/playwright-versions/rule.md applied to readings made up for the purpose: the cause that is a difference between the builds, that every miss still ends with one cause, and the list the
measurement fills."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_builds as cb
import compare_sources as cs
from test_compare_sources import A, reading

NEW, OLD = '156.0.8078.4', '153.0.8010.12'


def pair(units_new, units_old, second_new=None, second_old=None):
    """builds and second readings for ext-linux and devtools-linux, the same units in both sources, so that no other cause can apply."""
    mk = lambda name, units: reading(name, units)      # noqa: E731
    builds = {NEW: {'ext-linux': mk('ext-linux', units_new), 'devtools-linux': mk('devtools-linux', units_new)}, OLD: {'ext-linux': mk('ext-linux', units_old), 'devtools-linux': mk('devtools-linux', units_old)}}
    second = {NEW: {n: mk(n, second_new or units_new) for n in builds[NEW]}, OLD: {n: mk(n, second_old or units_old) for n in builds[OLD]}}
    return builds, second


def causes(attributed, build, name): return [m['cause'] for m in attributed[build][name]]


class ChromiumBuild(unittest.TestCase):
    def test_a_unit_the_builds_predict_differently_and_each_predicts_steadily_is_the_builds(self):
        builds, second = pair([('links', 0, 'a, link', 'a, link')], [('links', 0, 'a, link', 'x, link')])
        attributed = cb.attribute_builds(builds, second)
        self.assertEqual(causes(attributed, OLD, 'ext-linux'), ['chromium build'])
        self.assertIn("Chromium 153.0.8010.12 predicted 'x, link'", attributed[OLD]['ext-linux'][0]['reason'])
        self.assertIn('Chromium 156.0.8078.4 predicted', attributed[OLD]['ext-linux'][0]['reason'])
        self.assertEqual(causes(attributed, NEW, 'ext-linux'), [])      # the build that agrees has no miss

    def test_a_build_that_changed_its_own_prediction_between_its_runs_is_noise_and_not_the_build(self):
        builds, second = pair([('links', 0, 'a, link', 'a, link')], [('links', 0, 'a, link', 'x, link')], second_old=[('links', 0, 'a, link', 'y, link')])
        self.assertNotIn('chromium build', causes(cb.attribute_builds(builds, second), OLD, 'ext-linux'))

    def test_a_unit_both_builds_predict_the_same_way_is_not_the_builds(self):
        builds, second = pair([('links', 0, 'a, link', 'b, link')], [('links', 0, 'a, link', 'b, link')])
        attributed = cb.attribute_builds(builds, second)
        self.assertEqual(causes(attributed, NEW, 'ext-linux'), ['emulator'])
        self.assertEqual(causes(attributed, OLD, 'ext-linux'), ['emulator'])

    def test_a_unit_the_second_reading_set_aside_is_steady_when_the_two_runs_gave_the_same_list(self):
        def attributed(page):
            builds, second = pair([('stops', 0, 'a, link', 'a, link')], [('stops', 0, 'a, link', 'x, link')])
            for build in second:
                for name in second[build]: second[build][name] = cs.Reading(name, {'status': {A: page}, 'rows': []})      # the second capture's walk left something open (A11-595)
            return causes(cb.attribute_builds(builds, second), OLD, 'ext-linux')
        aside = {'status': 'comparable', 'setAside': ['stops'], 'unstable': []}
        self.assertEqual(attributed(aside), ['chromium build'])
        self.assertEqual(attributed({**aside, 'unstable': [{'channel': 'stops', 'fleet': False, 'passive': True}]}), ['chromium build'])
        self.assertEqual(attributed({**aside, 'unstable': [{'channel': 'stops', 'fleet': True, 'passive': False}]}), ['emulator'])
        self.assertEqual(attributed({**aside, 'setAside': []}), ['emulator'])      # a page that compared nothing for another reason says nothing of its runs

    def test_a_unit_only_one_build_compares_is_not_the_builds(self):
        builds, second = pair([('links', 0, 'a, link', 'a, link')], [('links', 1, 'a, link', 'x, link')])
        self.assertNotIn('chromium build', causes(cb.attribute_builds(builds, second), OLD, 'ext-linux'))

    def test_the_causes_before_it_in_the_rule_still_come_first(self):
        # 'a, link' against 'a, visited, link' is a history difference (measure.py's own class): that cause is named before the builds are looked at
        builds, second = pair([('links', 0, 'a, link', 'a, link')], [('links', 0, 'a, link', 'a, visited, link')])
        attributed = cb.attribute_builds(builds, second)
        self.assertEqual(causes(attributed, OLD, 'ext-linux'), ['history'])

    def test_a_moved_stop_stays_order_and_is_not_relabelled_as_the_build(self):
        builds, second = pair([('stops', 0, 'a, link', 'a, link')], [('stops', 0, 'a, link', 'a, link')])      # the other build agrees
        for name in builds[OLD]: builds[OLD][name].main[(A, 'stops', 0)].update(ok=False, **{'class': 'order'})
        self.assertEqual(causes(cb.attribute_builds(builds, second), OLD, 'ext-linux'), ['order'])

    def test_every_miss_ends_with_one_cause_of_the_closed_list(self):
        builds, second = pair([('links', 0, 'a, link', 'b, link'), ('links', 1, 'c, link', 'c, link')], [('links', 0, 'a, link', 'z, link'), ('links', 1, 'c, link', None)])
        attributed = cb.attribute_builds(builds, second)
        for build in attributed.values():
            for ms in build.values():
                for m in ms: self.assertTrue(cs.is_cause(m['cause']) or m['cause'] == 'chromium build', m['cause'])
        self.assertEqual(sum(len(ms) for b in attributed.values() for ms in b.values()), 2 * 1 + 2 * 2)      # NEW: one miss each source; OLD: two misses each source


class OneRun(unittest.TestCase):
    """A11-875: the development loop reads each build once and hands measure_round.sh that report twice."""
    def scored(self, one_run):
        """The causes of a unit the builds predict differently."""
        builds, second = pair([('links', 0, 'a, link', 'a, link')], [('links', 0, 'a, link', 'x, link')])
        for build in second:
            for reading_ in second[build].values(): reading_.one_run = one_run
        return causes(cb.attribute_builds(builds, second), OLD, 'devtools-linux')

    def test_one_run_of_each_build_is_one_reading_and_not_the_build(self):
        self.assertEqual(self.scored(True), ['one reading'])

    def test_two_runs_that_agree_are_still_the_builds(self):
        self.assertEqual(self.scored(False), ['chromium build'])

    def test_measure_round_marks_the_second_reading_of_one_report_given_twice(self):
        for reports, marked in (('r.json,r.json', True), ('r.json,s.json', False)):
            with tempfile.TemporaryDirectory() as root:
                bin_dir, work = os.path.join(root, 'bin'), os.path.join(root, 'work')
                os.makedirs(bin_dir)
                for name in ('devtools-linux', 'devtools-linux-second'): os.makedirs(os.path.join(work, name))
                mark = os.path.join(work, 'devtools-linux-second', cb.ONE_RUN)
                open(mark, 'w').close()      # left by an earlier scoring into the same folder
                with open(os.path.join(work, 'devtools-linux', 'agreement.txt'), 'w') as f: f.write('all channels 1 of 1\n')
                with open(os.path.join(bin_dir, 'python3'), 'w') as f: f.write('#!/bin/sh\n')      # the measure itself is not what is asked of
                os.chmod(os.path.join(bin_dir, 'python3'), 0o755)
                subprocess.run(['sh', os.path.join(HERE, 'measure_round.sh'), 'pages.json', 'fleet', work, f'devtools-linux={reports}'], check=True, capture_output=True, env={**os.environ, 'PATH': f'{bin_dir}:{os.environ["PATH"]}'})
                self.assertEqual(os.path.exists(mark), marked, reports)

    def test_the_mark_is_read_back_from_the_work_folder(self):
        with tempfile.TemporaryDirectory() as work:
            for name in ('devtools-linux', 'devtools-linux-second'):
                os.makedirs(os.path.join(work, NEW, name))
                with open(os.path.join(work, NEW, name, 'agreement.json'), 'w') as f: json.dump({'status': {}, 'rows': []}, f)
            open(os.path.join(work, NEW, 'devtools-linux-second', cb.ONE_RUN), 'w').close()
            builds, second = cb.load_builds(work)
            self.assertEqual((builds[NEW]['devtools-linux'].one_run, second[NEW]['devtools-linux'].one_run), (False, True))


class Loaded(unittest.TestCase):
    """A11-584: the extension is gone from the package (A11-231), so a build is reported with DevTools alone; one with both readings is read as round one's were."""

    def work(self, *names):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        units = [row for row in reading('r', [('links', 0, 'a, link', 'a, link'), ('links', 1, 'b, link', 'x, link')]).main.values()]
        for name in names:
            for directory in (name, f'{name}-second'):
                path = os.path.join(d.name, 'work', NEW, directory); os.makedirs(path)
                with open(os.path.join(path, 'agreement.json'), 'w') as f: json.dump({'status': {}, 'rows': units}, f)
        return d.name

    def test_a_build_with_devtools_alone_is_reported_with_no_lead_for_an_extension_that_was_not_read(self):
        root = self.work('devtools-linux')
        cb.main(['--work', os.path.join(root, 'work'), '--out', os.path.join(root, 'out')])
        with open(os.path.join(root, 'out', 'comparison.json')) as f: build = json.load(f)['builds'][NEW]
        self.assertEqual(build['readings'], {'devtools-linux': {'agreed': 1, 'units': 2}})
        self.assertIsNone(build['extensionBuys'])

    def test_a_build_with_both_readings_still_says_what_the_extension_buys(self):
        root = self.work('ext-linux', 'devtools-linux')
        cb.main(['--work', os.path.join(root, 'work'), '--out', os.path.join(root, 'out')])
        with open(os.path.join(root, 'out', 'comparison.json')) as f: build = json.load(f)['builds'][NEW]
        self.assertEqual(sorted(build['readings']), ['devtools-linux', 'ext-linux'])
        self.assertEqual(build['extensionBuys']['leadPoints'], 0.0)

    def test_a_build_without_devtools_on_linux_is_refused(self):
        root = self.work('ext-linux')
        with self.assertRaisesRegex(SystemExit, 'needs devtools-linux'): cb.load_builds(os.path.join(root, 'work'))


class Render(unittest.TestCase):
    def test_a_builds_tables_are_compare_sources_own_and_no_line_ends_in_a_space(self):
        builds, second = pair([('links', 0, 'a, link', 'a, link'), ('links', 1, 'b, link', 'x, link')], [('links', 0, 'a, link', 'a, link')])
        attributed = cb.attribute_builds(builds, second)
        text, result = cb.render_build(NEW, builds[NEW], second[NEW], attributed[NEW])
        names = [n for n in cs.READINGS if n in builds[NEW]]
        for block in (cs.by_channel_lines(builds[NEW], names), cs.cause_count_lines(names, attributed[NEW])):
            self.assertIn('\n'.join(line.rstrip() for line in block), text)
        self.assertFalse([line for line in text.split('\n') if line != line.rstrip()])
        self.assertIn('reported, with no margin and no recommendation', text)
        self.assertNotIn('recommendation by the frozen rule', text)
        self.assertNotIn('recommendation', result)
        self.assertEqual(result['units'], 2)

    def test_compare_sources_prints_what_it_printed_before_its_blocks_were_shared(self):
        a, b = pair([('links', 0, 'a, link', 'a, link'), ('links', 1, 'b, link', 'x, link')], [('links', 0, 'a, link', 'a, link')])
        text, result, _ = cs.render(a[NEW], b[NEW], cs.attribute_all(a[NEW]))
        self.assertIn('# what the extension buys over DevTools on this host (the units both readings compare)\n  units 2: extension 1 (50.0%), DevTools 1 (50.0%), lead +0.0 points', text)
        self.assertIn('\n  by channel (extension / DevTools, agreed of units):\n    links', text)
        self.assertIn('\n# recommendation by the frozen rule', text)
        self.assertEqual(list(result)[-2:], ['byShape', 'byChannel'])


class Between(unittest.TestCase):
    def test_how_far_the_builds_differ_whatever_the_oracle_says(self):
        builds, _ = pair([('links', 0, 'a', 'a'), ('links', 1, 'b', 'b')], [('links', 0, 'a', 'x'), ('links', 1, 'b', 'b')])
        d = cb.differ_between_builds(builds)['ext-linux']
        self.assertEqual((d['units'], d['predictionsDiffer'], d['agreeInOneOnly']), (2, 1, 1))


class FillList(unittest.TestCase):
    def test_each_build_gets_its_figures_the_newest_first_and_the_control_is_never_listed(self):
        figures = {OLD: {'extension-linux': (80, 100, f'middleware/results/playwright-versions/{OLD}/extension-linux/')},
                   NEW: {'extension-linux': (86, 100, 'p/ext/'), 'devtools-linux': (84, 100, 'p/dev/'), 'devtools-macos': (1, 3, 'p/mac/'), 'devtools-ubuntu-ci': (99, 100, 'p/ci/')}}
        listing = cb.fill_list({'builds': []}, figures, {NEW: '2026-10-25', OLD: '2026-10-25'}, {NEW: ['1.64.0', '1.64.1'], OLD: ['1.63.0']})
        self.assertEqual([b['chromium'] for b in listing['builds']], [NEW, OLD])
        self.assertEqual(listing['builds'][0]['playwright'], ['1.64.0', '1.64.1'])
        self.assertEqual(sorted(listing['builds'][0]['measured']), ['devtools-linux', 'devtools-macos', 'extension-linux'])
        self.assertEqual(listing['builds'][0]['measured']['extension-linux'], {'agreement': 0.86, 'units': 100, 'date': '2026-10-25', 'figure': 'p/ext/'})
        self.assertEqual(listing['builds'][0]['measured']['devtools-macos']['agreement'], 0.333)
        self.assertEqual(cb.fill_list({'builds': []}, {NEW: {'extension-linux': (871, 1072, 'p/')}}, {NEW: 'd'}, {NEW: ['1']})['builds'][0]['measured']['extension-linux']['agreement'], 0.812)      # 81.25%: agreement.txt prints 81.2

    def test_a_build_already_listed_is_replaced_and_one_not_measured_now_is_kept(self):
        before = {'builds': [{'chromium': NEW, 'playwright': ['1.64.1'], 'measured': {}}, {'chromium': '150.0.1.1', 'playwright': ['1.60.0'], 'measured': {}}]}
        listing = cb.fill_list(before, {NEW: {'extension-linux': (1, 2, 'p/')}}, {NEW: '2026-10-25'}, {NEW: ['1.64.1']})
        self.assertEqual([b['chromium'] for b in listing['builds']], [NEW, '150.0.1.1'])
        self.assertEqual(listing['builds'][0]['measured']['extension-linux']['agreement'], 0.5)

    def test_the_record_of_earlier_rounds_of_a_build_is_kept_when_the_build_is_replaced(self):
        earlier = [{'round': 2, 'measured': {'devtools-linux': {'agreement': 0.6, 'units': 10, 'date': 'd', 'figure': f'middleware/results/agreement-round-2/held-out/{NEW}/devtools-linux/'}}}]
        before = {'builds': [{'chromium': NEW, 'playwright': ['1.64.1'], 'measured': {}, 'earlier': earlier}, {'chromium': '150.0.1.1', 'playwright': ['1.60.0'], 'measured': {}, 'earlier': earlier}]}
        listing = cb.fill_list(before, {NEW: {'devtools-linux': (1, 2, 'p/')}}, {NEW: '2026-10-25'}, {NEW: ['1.64.1']})
        self.assertEqual([b.get('earlier') for b in listing['builds']], [earlier, earlier])
        self.assertNotIn('earlier', cb.fill_list({'builds': []}, {NEW: {'devtools-linux': (1, 2, 'p/')}}, {NEW: 'd'}, {NEW: ['1']})['builds'][0])


class Proven(unittest.TestCase):
    """A11-1056: --list is the step that adds a build, and a build whose tables are not proven is not added."""
    def test_a_build_with_no_proof_of_its_tables_is_not_listed_and_the_command_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            listing = os.path.join(d, 'supported-versions.json')
            with open(listing, 'w') as f: json.dump({'builds': []}, f)
            with self.assertRaisesRegex(SystemExit, r'python3 emu/gen_tables\.py add 999\.0\.0\.1'):
                cb.update_list(listing, {'999.0.0.1': {'devtools-linux': (1, 2, 'p/')}}, ['999.0.0.1=2026-12-27'], ['999.0.0.1=1.70.0'])
            with open(listing) as f: self.assertEqual(json.load(f), {'builds': []})


class Main(unittest.TestCase):
    def test_the_figures_the_list_and_the_comparison_are_written(self):
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as out:
            builds, second = pair([('links', 0, 'a', 'a'), ('links', 1, 'b', 'x')], [('links', 0, 'a', 'a'), ('links', 1, 'b', 'b')])
            rows = lambda r: {'status': r.status, 'rows': [dict(x) for x in [*r.main.values(), *r.fleet.values()]]}      # noqa: E731
            for build in builds:
                for group in (builds, second):
                    for name, r in group[build].items():
                        d = os.path.join(work, build, name + ('-second' if group is second else '')); os.makedirs(d)
                        with open(os.path.join(d, 'agreement.json'), 'w') as f: json.dump(rows(r), f)
                        with open(os.path.join(d, 'agreement.txt'), 'w') as f: f.write('all channels: made up\n')
            listing = os.path.join(out, 'supported-versions.json')
            with open(listing, 'w') as f: json.dump({'builds': []}, f)
            self.assertEqual(cb.main(['--work', work, '--out', out, '--list', listing, '--dates', f'{NEW}=2026-10-25', f'{OLD}=2026-10-25', '--playwright', f'{NEW}=1.64.1', f'{OLD}=1.63.0']), 0)
            for build in (NEW, OLD):
                for key in ('extension-linux', 'devtools-linux'):
                    self.assertTrue(os.path.exists(os.path.join(out, build, key, 'misses.json')))
                    self.assertTrue(os.path.exists(os.path.join(out, build, key, 'agreement.txt')))
            with open(listing) as f: got = json.load(f)
            self.assertEqual(got['builds'][0]['measured']['extension-linux']['agreement'], 0.5)
            self.assertEqual(got['builds'][1]['measured']['extension-linux']['agreement'], 1.0)
            self.assertTrue(os.path.exists(os.path.join(out, 'comparison.txt')) and os.path.exists(os.path.join(out, 'comparison.json')))


if __name__ == '__main__': unittest.main()
