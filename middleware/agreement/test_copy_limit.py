"""systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_copy_limit.py'   (from the repository root)

A11-1057: a copy's limit, over real scopes and a stand-in for the run of the corpus (no browser: test_a11_1057_two_copies.py has one). The stand-in opens each page of its list as a test does: it leaves the note
memory.ts leaves, and on the page that grows it allocates, in a child for a tab or in a process the test does not watch for anything else. They need a user service manager, as test_pass_scope.py's do."""
import contextlib, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import copy_limit                 # noqa: E402
import pass_scope                 # noqa: E402
from test_pass_scope import Scoped, lines, read, write      # noqa: E402

LIMIT_MIB = 200
HOG = "held = []\nfor _ in range(80): held.append(bytearray(b'x') * (10 * 1024 * 1024))\n"      # stops at 800 MB, so that a run with no limit is safe

STAND_IN = f'''import json, os, subprocess, sys
pages, how = json.loads(sys.argv[1]), json.loads(sys.argv[2])
events, notes, over = os.environ['COPY_LIMIT_EVENTS'], os.environ['COPY_LIMIT_NOTES'], json.loads(os.environ['COPY_LIMIT_OVER'])
def kills(): return next(int(l.split()[1]) for l in open(events) if l.startswith('oom_kill '))
with open(how['seen'], 'a') as f:
    group = next(l[3:].strip() for l in open('/proc/self/cgroup') if l.startswith('0::'))
    f.write(json.dumps({{'workers': os.environ['WORKERS'], 'over': over, 'bus': os.environ.get('DBUS_SESSION_BUS_ADDRESS'), 'limit': os.environ['COPY_LIMIT_MB'],
                        'max': open('/sys/fs/cgroup' + group + '/memory.max').read().strip(), 'swap': open('/sys/fs/cgroup' + group + '/memory.swap.max').read().strip(), 'group': group}}) + '\\n')
os.makedirs('test-results/announcement-emulator', exist_ok=True)
read = []
for page in pages:
    if page in over: read.append([page, 'over']); continue
    note = os.path.join(notes, page + '.json'); before = kills()
    json.dump({{'address': page, 'from': before}}, open(note, 'w'))
    if page in how.get('tab', []):      # the kernel ends the process that grew: the page's tab
        subprocess.run([sys.executable, '-c', {HOG!r}])
        json.dump({{'address': page, 'from': before, 'to': kills(), 'over': True}}, open(note, 'w')); read.append([page, 'tab ended'])
    elif page in how.get('other', []):      # something the test does not watch grows while the page is open: it is ended, and no page of the test crashes
        subprocess.run([sys.executable, '-c', {HOG!r}])
        json.dump({{'address': page, 'from': before, 'to': kills(), 'over': False}}, open(note, 'w')); read.append([page, 'read'])
    else:
        os.remove(note); read.append([page, 'read'])
json.dump(read, open('test-results/report.json', 'w'))
open('test-results/announcement-emulator/run.json', 'w').write('{{}}')
'''


class AQueuesCopy(unittest.TestCase):
    """A11-1150: a run for a queue's copy says which copy it was and the pages a kill was blamed on, and leaves it to page_queue.py to say that a reading is lost."""
    def refused_run(self, **env):
        """A run in which a process was killed with no page open: refused. (the log's lines, the events)."""
        events = []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(copy_limit, 'attempt', lambda *a: (0, {'kills': 1, 'peakMb': 5}, [])), \
                mock.patch.object(copy_limit, 'report', lambda event, **fields: events.append((event, fields))), mock.patch.object(copy_limit, 'say', lambda text: None):
            log, here = os.path.join(d, 'copies.log'), os.getcwd()
            os.chdir(d)
            try: copy_limit.run(1, 100, ['true'], {'COPY_LIMIT_LOG': log, **env})
            finally: os.chdir(here)
            with open(log) as f: return [json.loads(line) for line in f], events

    def test_its_line_names_the_copy_and_the_monitoring_is_not_told_the_reading_is_lost(self):
        lines, events = self.refused_run(FORESAY_COPY='3')
        self.assertEqual((lines[0]['copy'], lines[0]['blamed']), ('3', []))
        self.assertNotIn('discarded', [event for event, _ in events])
        self.assertEqual([fields['kept'] for event, fields in events if event == 'copy-end'], [False])

    def test_a_run_of_no_queue_is_told_of_and_logged_as_before(self):
        lines, events = self.refused_run()
        self.assertNotIn('copy', lines[0])
        self.assertIn(('discarded', {'reason': 'memory-limit'}), events)
        self.assertEqual([fields['kept'] for event, fields in events if event == 'copy-end'], [True])

    def test_a_run_that_left_no_whole_reading_is_not_counted_and_a_whole_one_is(self):
        """A11-1150: its page is read again, and would be counted twice."""
        for name, run_json, kept in (('nothing left', None, False), ('a runtime failed', {'workers': [{'failure': 'killed'}]}, False), ('whole', {'workers': [{}]}, True)):
            events = []
            with self.subTest(name), tempfile.TemporaryDirectory() as d, mock.patch.object(copy_limit, 'attempt', lambda *a: (0, {'kills': 0, 'peakMb': 5}, [])), \
                    mock.patch.object(copy_limit, 'report', lambda event, **fields: events.append((event, fields))):
                here = os.getcwd(); os.chdir(d)
                try:
                    if run_json:
                        for path, value in zip(copy_limit.RESULTS, ({}, run_json)):
                            os.makedirs(os.path.dirname(path), exist_ok=True)
                            with open(path, 'w') as f: json.dump(value, f)
                    copy_limit.run(1, 100, ['true'], {'FORESAY_COPY': '1'})
                finally: os.chdir(here)
                self.assertEqual([fields['kept'] for event, fields in events if event == 'copy-end'], [kept])

    def waited(self, *runs, **env):
        """The log's line of a run whose attempts each left what `runs` holds: (the seconds it waited, or None where it never began; what the scope saw)."""
        left, told = iter(runs), []
        def attempt(workers, each_mib, over, command, env, began):
            waited, seen, notes = next(left)
            if waited is not None: began(waited)
            return 0, seen, notes
        with tempfile.TemporaryDirectory() as d, contextlib.chdir(d), mock.patch.object(copy_limit, 'attempt', attempt), mock.patch.object(copy_limit, 'say'), \
                mock.patch.object(copy_limit, 'report', lambda event, **fields: told.append(event)):
            copy_limit.run(2, 100, ['true'], {'COPY_LIMIT_LOG': 'copies.log', 'FORESAY_COPY': '1', **env})
            with open('copies.log') as f: [line] = map(json.loads, f)
        return line, told

    def test_the_waits_of_a_copy_read_again_at_the_memory_limit_are_both_in_its_line(self):
        """A11-1197: page_queue.py takes them off the page's time."""
        line, told = self.waited((2.0, {'kills': 1, 'peakMb': 5}, [{'address': 'a', 'from': 0}]), (1.5, {'kills': 0, 'peakMb': 5}, []))
        self.assertEqual(line['waited'], 3.5)
        self.assertEqual(told, ['copy-start', 'copy-end'] * 2)

    def test_a_run_that_did_not_wait_has_the_line_it_had(self):
        self.assertNotIn('waited', self.waited((0.0, {'kills': 0, 'peakMb': 5}, []))[0])

    def test_a_copy_of_the_cluster_is_told_of_as_waiting_and_one_that_never_begins_never_as_started(self):
        for began, told in ((None, ['copy-wait', 'copy-end']), (2.0, ['copy-wait', 'copy-start', 'copy-end'])):
            with self.subTest(began): self.assertEqual(self.waited((began, {'kills': 0, 'peakMb': 5}, []), FORESAY_COPY_IN='pod')[1], told)

    def test_a_copy_in_a_scope_is_told_of_before_its_command_runs(self):
        events = []
        with mock.patch.object(copy_limit, 'scope_command', lambda *a: ['true']), mock.patch.object(copy_limit.subprocess, 'run', lambda *a, **k: events.append('run') or mock.Mock(returncode=0)):
            copy_limit.attempt(1, 100, [], ['true'], {}, lambda waited: events.append(waited))
        self.assertEqual(events, [0.0, 'run'])

    def test_a_refused_run_says_so_in_its_line(self):
        self.assertTrue(self.refused_run(FORESAY_COPY='3')[0][0]['refused'])

    def test_the_pages_a_kill_was_blamed_on_are_named_apart_from_those_whose_tab_ended(self):
        runs = iter([(0, {'kills': 1, 'peakMb': 5}, [{'address': 'a', 'from': 0}]), (0, {'kills': 1, 'peakMb': 5}, [{'address': 'b', 'from': 0, 'to': 1, 'over': True}])])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(copy_limit, 'attempt', lambda *a: next(runs)), mock.patch.object(copy_limit, 'say', lambda text: None):
            log = os.path.join(d, 'copies.log')
            copy_limit.run(1, 100, ['true'], {'COPY_LIMIT_LOG': log, 'FORESAY_COPY': '2'})
            with open(log) as f: line = json.loads(f.read())
        self.assertEqual((line['blamed'], line['overLimit']), (['a'], ['a', 'b']))


class Forget(unittest.TestCase):
    def forgotten(self, name, earlier, made):
        """What is left of the recordings `earlier` had and an attempt `made`, once the attempt is forgotten."""
        with tempfile.TemporaryDirectory() as d:
            env = {'AE_RECORD': os.path.join(d, name)}
            for file in earlier: write(os.path.join(d, file), '')
            before = copy_limit.numbered_recordings(env)
            for file in made: write(os.path.join(d, file), '')
            copy_limit.forget(env, before)
            return sorted(os.listdir(d))

    def test_the_numbered_recordings_an_attempt_made_go_with_it_and_no_other_file(self):
        self.assertEqual(self.forgotten('walk.jsonl.gz', ['walk-2.jsonl.gz'], ['walk.jsonl.gz', 'walk-3.jsonl.gz', 'walk-kept.jsonl.gz']),
                         ['walk-2.jsonl.gz', 'walk-kept.jsonl.gz'])

    def test_recordings_named_by_process_number_all_go(self):
        self.assertEqual(self.forgotten('recording-%p.jsonl.gz', [], ['recording-41.jsonl.gz', 'recording-42.jsonl.gz', 'recording-42-2.jsonl.gz']), [])

    def test_with_no_recording_asked_for_nothing_is_a_recording(self):
        with tempfile.TemporaryDirectory() as d, contextlib.chdir(d):
            open('-1', 'x').close()
            self.assertEqual(copy_limit.numbered_recordings({}), set())


class Unaccounted(unittest.TestCase):
    def test_a_kill_in_the_range_of_a_test_whose_tab_it_was_is_accounted_for(self):
        self.assertEqual(copy_limit.unaccounted(2, [{'address': 'a', 'from': 0, 'to': 2, 'over': True}]), (False, []))

    def test_no_kill_is_nothing_to_account_for(self):
        self.assertEqual(copy_limit.unaccounted(0, [{'address': 'a', 'from': 0}]), (False, []))

    def test_the_pages_open_at_an_unaccounted_kill_are_named_and_no_others(self):
        notes = [{'address': 'before', 'from': 0, 'to': 0, 'over': False}, {'address': 'during', 'from': 0, 'to': 1, 'over': False}, {'address': 'after', 'from': 1, 'to': 1, 'over': False}]
        self.assertEqual(copy_limit.unaccounted(1, notes), (True, ['during']))

    def test_a_test_that_never_ended_was_open_at_every_kill_from_its_start(self):
        self.assertEqual(copy_limit.unaccounted(1, [{'address': 'a', 'from': 0}]), (True, ['a']))

    def test_a_page_that_saw_only_a_kill_another_test_accounted_for_is_not_named(self):
        notes = [{'address': 'tab', 'from': 0, 'to': 1, 'over': True}, {'address': 'beside', 'from': 0, 'to': 1, 'over': False}]
        self.assertEqual(copy_limit.unaccounted(1, notes), (False, []))


class ReadBack(unittest.TestCase):
    """A scope that does not hold the limit it was asked for runs nothing."""

    def test_a_scope_that_holds_another_limit_does_not_start_the_command(self):
        for held, swap in (('max', '0'), (str(LIMIT_MIB * copy_limit.MIB), 'max')):
            with self.subTest(held=held, swap=swap), tempfile.TemporaryDirectory() as group:
                write(os.path.join(group, 'memory.max'), held + '\n'); write(os.path.join(group, 'memory.swap.max'), swap + '\n')
                ran = os.path.join(group, 'ran')
                with mock.patch.object(pass_scope, 'group_of', return_value=group), self.assertRaises(SystemExit) as refused:
                    copy_limit.inside(LIMIT_MIB * copy_limit.MIB, os.path.join(group, 'status'), ['touch', ran])
                self.assertIn('not started', str(refused.exception.code))
                self.assertFalse(os.path.exists(ran))


class Copy(Scoped):
    def start_copy(self, pages, how=None, workers=1, **env):
        self.seen, self.log = os.path.join(self.home, 'seen'), os.path.join(self.home, 'copies.log')
        script = write(os.path.join(self.home, 'stand_in.py'), STAND_IN)
        command = [sys.executable, script, json.dumps(pages), json.dumps({**(how or {}), 'seen': self.seen})]
        given = {'COPY_LIMIT_LOG': self.log, 'PASS_SCOPE_MAIN': '', 'WORKERS': '', 'DBUS_SESSION_BUS_ADDRESS': 'disabled:', 'COPY_LIMIT_BUS': '', 'COPY_LIMIT_MIB': str(LIMIT_MIB), 'AE_RECORD': '', **env}
        return self.start(['sh', os.path.join(HERE, 'copy_limit.sh'), str(workers), *command], given)

    def attempts(self): return [json.loads(line) for line in read(self.seen).splitlines()]

    def report(self):
        path = os.path.join(self.home, 'test-results', 'report.json')
        return json.loads(read(path)) if os.path.exists(path) else None

    def copies_log(self): return [json.loads(line) for line in read(self.log).splitlines()]

    def test_the_command_is_held_to_a_limit_for_each_worker_with_no_swap_and_no_session_bus(self):
        self.assertEqual(self.start_copy(['a'], workers=2).wait(60), 0, self.output())
        [seen] = self.attempts()
        self.assertEqual((seen['max'], seen['swap'], seen['limit'], seen['bus'], seen['workers']), (str(2 * LIMIT_MIB * copy_limit.MIB), '0', str(2 * LIMIT_MIB), 'disabled:', '2'))
        self.assertNotEqual(seen['group'], pass_scope.group_of().removeprefix(pass_scope.CGROUPS))      # a scope of its own

    def test_a_tab_over_the_limit_ends_alone_and_the_copy_reads_on(self):
        self.assertEqual(self.start_copy(['a', 'grows', 'b'], {'tab': ['grows']}).wait(60), 0, self.output())
        self.assertEqual(self.report(), [['a', 'read'], ['grows', 'tab ended'], ['b', 'read']])
        [logged] = self.copies_log()
        self.assertEqual((logged['overLimit'], logged['limitMb'], len(self.attempts())), (['grows'], LIMIT_MIB, 1))
        self.assertGreater(logged['kills'], 0)
        self.assertGreater(logged['peakMb'], LIMIT_MIB // 2)

    def test_where_something_else_is_ended_the_copy_is_read_again_without_the_page_that_was_open(self):
        recording = os.path.join(self.home, 'recording-1.jsonl.gz')
        write(recording, 'of the attempt that is read again')
        self.assertEqual(self.start_copy(['a', 'grows', 'b'], {'other': ['grows']}, AE_RECORD=os.path.join(self.home, 'recording-%p.jsonl.gz')).wait(60), 0, self.output())
        self.assertEqual(self.report(), [['a', 'read'], ['grows', 'over'], ['b', 'read']])
        self.assertEqual([a['over'] for a in self.attempts()], [[], ['grows']])
        self.assertEqual(self.copies_log()[0]['overLimit'], ['grows'])
        self.assertFalse(os.path.exists(recording))

    def test_after_three_such_pages_the_reading_is_refused_with_their_names_and_nothing_to_keep(self):
        self.assertEqual(self.start_copy(['x', 'y', 'z'], {'other': ['x', 'y', 'z']}).wait(60), 1, self.output())
        self.assertIn('the reading is refused: processes were killed at the memory limit on x, y, z', self.output())
        self.assertIsNone(self.report())
        self.assertEqual(len(self.attempts()), 1)      # all three were named by the first, and a fourth run would say no more

    def test_two_such_pages_are_read_again_without_both(self):
        self.assertEqual(self.start_copy(['x', 'a', 'y'], {'other': ['x', 'y']}).wait(60), 0, self.output())
        self.assertEqual(self.report(), [['x', 'over'], ['a', 'read'], ['y', 'over']])

    def test_with_several_workers_a_kill_that_names_no_one_page_is_read_again_with_one(self):
        script = write(os.path.join(self.home, 'several.py'), f'''import json, os, subprocess, sys
notes, seen = os.environ['COPY_LIMIT_NOTES'], sys.argv[1]
open(seen, 'a').write(json.dumps({{'workers': os.environ['WORKERS'], 'limit': os.environ['COPY_LIMIT_MB']}}) + '\\n')
if os.environ['WORKERS'] != '1':
    for page in 'ab': json.dump({{'address': page, 'from': 0}}, open(os.path.join(notes, page + '.json'), 'w'))
    subprocess.run([sys.executable, '-c', {HOG!r}])
''')
        self.seen = os.path.join(self.home, 'seen')
        done = self.start(['sh', os.path.join(HERE, 'copy_limit.sh'), '2', sys.executable, script, self.seen], {'PASS_SCOPE_MAIN': '', 'COPY_LIMIT_MIB': str(LIMIT_MIB // 2), 'COPY_LIMIT_LOG': ''})
        self.assertEqual(done.wait(60), 0, self.output())
        self.assertEqual([(a['workers'], a['limit']) for a in self.attempts()], [('2', str(LIMIT_MIB)), ('1', str(LIMIT_MIB // 2))])

    def test_a_kill_with_no_page_open_refuses_the_reading(self):
        script = write(os.path.join(self.home, 'idle.py'), f'''import os, subprocess, sys
os.makedirs('test-results', exist_ok=True); open('test-results/report.json', 'w').write('[]')
subprocess.run([sys.executable, '-c', {HOG!r}])
''')
        done = self.start(['sh', os.path.join(HERE, 'copy_limit.sh'), '1', sys.executable, script], {'PASS_SCOPE_MAIN': '', 'COPY_LIMIT_MIB': str(LIMIT_MIB), 'COPY_LIMIT_LOG': ''})
        self.assertEqual(done.wait(60), 1, self.output())
        self.assertIn('no page that was open can be named', self.output())
        self.assertIsNone(self.report())

    def test_killing_a_copy_that_no_pass_holds_leaves_nothing_of_it(self):
        ready = os.path.join(self.home, 'ready')
        body = write(os.path.join(self.home, 'body.sh'), f'{self.leave}touch "{ready}"; sleep 300\n')
        done = self.start(['sh', os.path.join(HERE, 'copy_limit.sh'), '1', '/bin/sh', body], {'PASS_SCOPE_MAIN': '', 'COPY_LIMIT_MIB': str(LIMIT_MIB), 'DBUS_SESSION_BUS_ADDRESS': 'disabled:', 'COPY_LIMIT_BUS': ''})
        self.wait_for('the copy', lambda: os.path.exists(ready))
        done.terminate(); done.wait(30)
        self.assert_nothing_is_left()

    def test_killing_the_pass_leaves_nothing_of_the_copy(self):
        ready = os.path.join(self.home, 'ready')
        copy = f'sh "{HERE}/copy_limit.sh" 1 /bin/sh -c \'{self.leave.replace(chr(39), chr(34))} touch "{ready}"; sleep 300\''
        body = write(os.path.join(self.home, 'pass.sh'), f'HERE="{HERE}"; . "$HERE/pass_scope.sh"; exec_in_pass_scope "" /bin/sh "{self.home}/body.sh"\n')
        write(os.path.join(self.home, 'body.sh'), copy + '\n')
        done = self.start(['/bin/sh', body], {'PASS_SCOPE_MAIN': '', 'COPY_LIMIT_MIB': str(LIMIT_MIB), 'DBUS_SESSION_BUS_ADDRESS': 'disabled:', 'COPY_LIMIT_BUS': ''})
        self.wait_for('the copy', lambda: os.path.exists(ready))
        done.kill(); done.wait(30)
        self.assertEqual(len(lines(self.scopes)), 1)
        self.assert_nothing_is_left()


if __name__ == '__main__': unittest.main()
