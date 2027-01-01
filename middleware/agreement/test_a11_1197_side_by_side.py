"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1197_side_by_side.py'   (from the repository root)

A11-1197: where the cluster's queue is named, readings run side by side and the queue alone holds their copies back. The real `dev_loop.sh`, from the turn to the last page, in a temporary `HOME`: its copies are Jobs of a
stand-in cluster with a few places, which starts them in the order they were made and runs each Job's own command. The browser, the pages, the scoring, the scope and the limit inside a container are stand-ins."""
import json, os, subprocess, sys, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them; a reading here has a made-up HOME)
from test_dev_loop import GIB, kernel_says, write_fake
from test_reading_turn import EXAM, SCRIPT, Holders

import next_batch
import only_pages
import reading_turn

BUILD = '160.0.8195.19'
QUEUE = {'FORESAY_COPY_IN': 'pod', 'FORESAY_COPY_QUEUE': 'default', 'FORESAY_COPY_IMAGE': 'an-image:1'}

# `create` takes a number in line and leaves a process that waits until it is the first waiting and a place is free, as Kueue admits by the order of creation
KUBECTL = '''import fcntl, json, os, subprocess, sys
at = lambda name: os.path.join(os.environ['CLUSTER'], name)

def locked(change):
    with open(at('lock'), 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try: state = json.load(open(at('state')))
        except OSError: state = {'made': 0, 'waiting': [], 'running': [], 'notes': []}
        found = change(state)
        with open(at('state'), 'w') as out: json.dump(state, out)
        return found

def admit(number, reading, job):
    import time
    def start(state):
        if state['waiting'][0] != number or len(state['running']) >= int(os.environ['PLACES']): return False
        state['waiting'].pop(0); state['running'].append([number, reading])
        state['notes'].append(['start', reading, [r for _, r in state['running']]])
        return True
    while not locked(start):
        if not os.path.isdir(os.environ['CLUSTER']): return
        time.sleep(0.02)
    [container] = job['spec']['template']['spec']['containers']
    subprocess.run([sys.executable, *container['command'][1:]], cwd=container['workingDir'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    def end(state):
        state['running'].remove([number, reading]); state['notes'].append(['end', reading])
    locked(end)

words = sys.argv[1:]
if words[0] == 'admit': admit(int(words[1]), words[2], json.loads(words[3]))
elif words[0] == 'create':
    job = json.load(sys.stdin)
    command = job['spec']['template']['spec']['containers'][0]['command']
    reading = command[command.index('--') - 1].split('/loop-')[1].split('/')[0]
    def line_up(state):
        state['made'] += 1; state['waiting'].append(state['made']); state['notes'].append(['made', reading])
        return state['made']
    subprocess.Popen([sys.executable, __file__, 'admit', str(locked(line_up)), reading, json.dumps(job)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
elif words[:2] == ['get', 'pods']: print(json.dumps({'items': [{'metadata': {'name': 'p'}, 'status': {'phase': 'Pending', 'containerStatuses': [{'state': {'waiting': {'reason': 'ContainerCreating'}}}]}}]}))
'''

# a run of the corpus: it leaves what a batch leaves. `$HOLD` is a condition of the test's that it waits for before it ends, for 30 s at most, and says where that ran out
NPX = '''n=0
while [ -n "${HOLD:-}" ] && ! python3 -c "$HOLD" "$CLUSTER/state" 2> /dev/null; do n=$((n + 1)); [ "$n" -lt 300 ] || { touch "$CLUSTER/held-too-long"; break; }; sleep 0.1; done
sleep "${PAGE_SECONDS:-0.2}"
mkdir -p test-results/announcement-emulator; echo '{"workers": []}' > test-results/announcement-emulator/run.json; echo {} > test-results/report.json'''


class SideBySide(Holders):
    def setUp(self):
        super().setUp()
        self.cluster = os.path.join(self.home, 'cluster'); os.makedirs(self.cluster)
        os.remove(os.path.join(self.bin, 'atomaut'))      # the server has no board
        with open(os.path.join(self.bin, 'kubectl.py'), 'w') as f: f.write(KUBECTL)
        kernel_says(self.bin, high=str(40 * GIB), available=64)
        write_fake(self.bin, 'node', 'exit 0')
        write_fake(self.bin, 'npx', NPX)
        write_fake(self.bin, 'systemd-run', 'case " $* " in *" -- "*) ;; *) [ "$*" = "${*%python3*}" ] && exit 0 ;; esac\nwhile [ "$1" != -- ]; do shift; done; shift\nexec "$@"')
        real = '*/reading_turn.py\\ *|*/copy_limit.py\\ run|*/copy_limit.py\\ kills|*/copy_pod.py\\ *|*/page_queue.py\\ *|*/page_times.py\\ *|*/host_rounds.py\\ *|*/pass_scope.py\\ promote|*/replay_pass.py\\ note|*/kubectl.py\\ *|-c\\ *'
        batches = 'n=0; while [ $n -lt "$READ_PAGES" ]; do printf \'[{"address": "p%s"}]\' $n > "$5/pages-$n.json"; echo "$5/pages-$n.json"; n=$((n + 1)); done'
        write_fake(self.bin, 'python3', f'''case "$1 $2" in {real}) exec "{sys.executable}" "$@" ;;
  */copy_limit.py\\ inside) status="$6"; shift 7; "$@"; code=$?; echo '{{"kills": 0, "peakMb": 1}}' > "$status"; exit $code ;;
  */only_pages.py\\ count) echo "$READ_PAGES"; exit 0 ;;
  */only_pages.py\\ select) printf '%s\\n' "$HOME/before" 18527 18113,18137,18179,18502,18510,18609; exit 0 ;;
  */only_pages.py\\ score) exit 0 ;;
  */replay_pass.py\\ commit) echo abc123; exit 0 ;;
esac
case "$1" in -) exec "{sys.executable}" "$@" ;; esac
case "$2" in
  pages) echo '[{{"address": "a"}}]' > "$3" ;;
  pages-file) echo /dev/null ;;
  batches) {batches} ;;
  figure) echo '{{}}' > "$3/dev-figure.json" ;;
  merge) mkdir -p "$3/announcement-emulator"; echo {{}} > "$3/announcement-emulator/run.json"; echo {{}} > "$3/report.json" ;;
esac
while [ $# -gt 1 ]; do [ "$1" != --out ] || mkdir -p "$2"; shift; done''')

    def start(self, name, pages, *args, full=False, home=None, script=SCRIPT, **more):
        """A reading named `name`, in the loop home of that name (or `home`), as the server's gate starts one."""
        loop = os.path.join(self.home, f'loop-{home or name}')
        os.makedirs(os.path.join(loop, 'projects', BUILD), exist_ok=True)
        env = self.env(**{'DEV_LOOP_HOME': loop, 'DEV_LOOP_BUILDS': f'{BUILD}=1.66.0', 'CLUSTER': self.cluster, 'KUBECTL': f'python3 {self.bin}/kubectl.py', 'PLACES': '3', 'READ_PAGES': str(pages), 'SHARDS': '2', 'READER': name,
                          'FROZEN_HOME': os.path.join(self.home, '.local/share/a11ign/frozen-pages'), **QUEUE, **more})
        env = {k: v for k, v in env.items() if not k.startswith('ATOMAUT_') and k != reading_turn.NOT_QUEUED and v is not None}
        which = ['--full', 'a test'] if full else ['--only', '18527']
        output = open(os.path.join(self.home, f'output-{name}'), 'w'); self.addCleanup(output.close)
        process = subprocess.Popen(['sh', script, os.path.join(self.home, f'out-{name}'), '--pass', '1', '--no-build', '--primary-only', *which, '--wait', '60', *args], env=env, stdout=output, stderr=output, cwd=self.home)
        self.addCleanup(process.wait); self.addCleanup(process.kill)
        return process

    def said(self, name):
        with open(os.path.join(self.home, f'output-{name}')) as f: return f.read()

    def output(self): return ''.join(self.said(n.removeprefix('output-')) for n in os.listdir(self.home) if n.startswith('output-'))

    def state(self):
        try:
            with open(os.path.join(self.cluster, 'state')) as f: return json.load(f)
        except (OSError, ValueError): return {'notes': []}

    def notes(self, *kinds): return [(note[0], note[1]) for note in self.state()['notes'] if note[0] in kinds]

    def ended(self, *readings):
        for name, process in readings: self.assertEqual(process.wait(90), 0, f'{name}:\n{self.said(name)}')
        self.assertFalse(os.path.exists(os.path.join(self.cluster, 'held-too-long')), self.output())

    def waits(self, name): self.wait_for(lambda: 'waiting for its turn' in self.said(name), f'wait of {name}')

    def running(self, name): self.wait_for(lambda: ('start', name) in self.notes('start'), f'copy of {name}')


# no page ends before both readings have had one running
BOTH = 'import json, sys; assert {n[1] for n in json.load(open(sys.argv[1]))["notes"] if n[0] == "start"} >= {"A", "B"}'
# the pages of a full pass after its first two end only once the small reading has made a Job
SMALL_IN_LINE = 'import json, os, sys; assert os.environ["CORPUS_PAGES"].endswith(("pages-0.json", "pages-1.json")) or ["made", "B"] in json.load(open(sys.argv[1]))["notes"]'


class Queued(SideBySide):
    def test_two_readings_run_at_the_same_time_and_never_take_more_than_the_places(self):
        # 6 shards each leave no room in the two slots: without the queue the second would wait
        a, b = [self.start(name, 3, HOLD=BOTH, SHARDS='6', PLACES='4') for name in 'AB']
        self.ended(('A', a), ('B', b))
        running = [note[2] for note in self.state()['notes'] if note[0] == 'start']
        self.assertEqual(max(map(len, running)), 4)
        self.assertTrue(any({'A', 'B'} <= set(at_once) for at_once in running), running)
        self.assertEqual(sorted(reading for _, reading in self.notes('end')), ['A'] * 3 + ['B'] * 3)

    def test_a_small_reading_is_not_held_up_until_a_full_pass_beside_it_ends(self):
        full = self.start('A', 9, full=True, HOLD=SMALL_IN_LINE, SHARDS='6')
        self.running('A')
        small = self.start('B', 2)
        self.ended(('A', full), ('B', small))
        starts = [reading for _, reading in self.notes('start')]
        last = lambda name: max(i for i, reading in enumerate(starts) if reading == name)
        self.assertLess(last('B'), last('A'), starts)
        self.assertEqual(starts.count('A'), 9)

    def assert_one_after_the_other(self, **more):
        """A full pass behind a few pages: it waits to be alone, where the queue does not stand for that."""
        small = self.start('A', 4, PAGE_SECONDS='1', **more)
        self.running('A')
        full = self.start('B', 2, full=True, **more)
        self.ended(('A', small), ('B', full))
        self.assertIn('waiting for its turn', self.said('B'))
        notes = self.notes('made', 'end')
        self.assertGreater(notes.index(('made', 'B')), max(i for i, note in enumerate(notes) if note == ('end', 'A')))

    def test_without_the_queue_the_second_waits_for_its_turn(self):
        self.assert_one_after_the_other(FORESAY_COPY_QUEUE=None)

    def test_without_the_shared_page_server_the_second_waits_for_its_turn(self):
        self.shared_server(state='inactive')
        self.assert_one_after_the_other()

    def test_two_readings_of_one_home_go_one_after_the_other(self):
        a = self.start('A', 2, home='A', PAGE_SECONDS='1')
        self.running('A')
        b = self.start('B', 2, '--pass', '2', home='A')
        self.waits('B')
        self.assertFalse(('made', 'B') in self.notes('made'))
        self.ended(('A', a), ('B', b))


class HiddenBehindAFewPages(SideBySide):
    """The slot's oldest holder is what was looked at, while only one reading could hold it."""
    def test_a_full_pass_that_joined_a_few_pages_is_seen_by_replays_and_by_the_next_batch(self):
        wait = 'import os; assert os.path.exists(os.environ["HOME"] + "/go")'
        few = self.start('A', 1, HOLD=wait, PLACES='4')
        self.running('A')
        with mock.patch.dict(os.environ, {'HOME': self.home}):
            self.assertIsNone(reading_turn.read_alone())
            self.assertIsNone(next_batch.running())
            full = self.start('B', 1, full=True, HOLD=wait, PLACES='4')
            self.running('B')
            self.assertIn('--full', reading_turn.read_alone()[1])
            self.assertIn('a full pass', next_batch.running())
        open(os.path.join(self.home, 'go'), 'w').close()
        self.ended(('A', few), ('B', full))


class StartedByTheTurn(Holders):
    """`reading_turn.py start` over a stand-in `dev_loop.sh`, queued."""
    def setUp(self):
        super().setUp()
        os.remove(os.path.join(self.bin, 'atomaut'))      # the server has no board

    def start_stand_in(self, body, *args, output='output', **env):
        script = os.path.join(self.home, 'dev_loop.sh')
        if body is not None:
            with open(script, 'w') as f: f.write(body)
        argv = [sys.executable, reading_turn.__file__, 'start', self.lock, '--home', os.path.join(self.home, output), '--wait', '60', '--min-copies', '2', '--copy-mib', '2304', '--copy-uses-mib', '1037', '--copy-cores-percent', '120', '--alone', '--', 'sh', script, *args]
        said = open(os.path.join(self.home, f'{output}.said'), 'w'); self.addCleanup(said.close)
        process = subprocess.Popen(argv, env=self.env(**{**QUEUE, **env}), stdout=said, stderr=said, cwd=self.home)
        self.addCleanup(process.wait); self.addCleanup(process.kill)
        return process

    def output_of_start(self, name='output'):
        with open(os.path.join(self.home, f'{name}.said')) as f: return f.read()

    def output(self): return ''.join(self.output_of_start(n.removesuffix('.said')) for n in os.listdir(self.home) if n.endswith('.said'))

    def test_a_second_full_pass_counted_from_a_commit_is_refused_while_the_first_is_read(self):
        first = self.start_stand_in('touch "$HOME/reading"; while [ ! -f "$HOME/go" ]; do sleep 0.05; done\n', '--since', 'abc', output='one')
        self.wait_for(lambda: os.path.exists(os.path.join(self.home, 'reading')), 'the first')
        second = self.start_stand_in(None, '--since', 'abc', output='two')
        self.assertEqual(second.wait(30), reading_turn.NOT_YOURS, self.output_of_start('two'))
        self.assertIn('nothing is read', self.output_of_start('two'))
        open(os.path.join(self.home, 'go'), 'w').close()
        self.assertEqual(first.wait(30), 0, self.output_of_start('one'))

    def test_a_reading_whose_page_server_stops_before_its_turn_waits_to_be_alone_and_is_not_started_again_and_again(self):
        beside = subprocess.Popen(['sh', '-c', 'exec 9>> "$1"; flock -s 9; exec sleep 300', 'sh', self.lock]); self.addCleanup(beside.wait); self.addCleanup(beside.kill)
        self.wait_for(lambda: reading_turn.is_held(self.lock), 'the shared hold')
        # the run finds the server gone, and so cannot take the slot it asks for
        env_file = os.path.join(self.home, '.config', 'a11ign', 'announcement-emulator-frozen-pages.env')
        waiting = self.start_stand_in(f'echo run >> "$HOME/runs"; [ ! -f "{env_file}" ] || {{ rm "{env_file}"; write=1; }}; [ ! -f "$HOME/free" ] || exit 0; exit {reading_turn.LOST_TURN}\n')
        self.wait_for(lambda: 'waiting for its turn' in self.output_of_start(), 'the wait to be alone')
        with open(os.path.join(self.home, 'runs')) as f: self.assertEqual(f.read().split(), ['run'])
        open(os.path.join(self.home, 'free'), 'w').close()
        beside.kill(); beside.wait()
        self.assertEqual(waiting.wait(30), 0, self.output_of_start())


class OldAndNew(SideBySide):
    def test_a_holder_of_a_slot_from_before_this_is_waited_for(self):
        for slot, lock in (('1', self.lock), ('2', reading_turn.second_of(self.lock))):
            with self.subTest(slot=slot):
                holder = self.holding(lock=lock)
                reading = self.start(slot, 1)
                self.waits(slot)
                self.assertNotIn(('made', slot), self.notes('made'))
                self.release(holder)
                self.ended((slot, reading))

    def test_a_reading_from_before_this_waits_for_a_queued_one_which_writes_nothing_in_the_slot(self):
        queued = self.start('A', 2, PAGE_SECONDS='2')
        self.running('A')
        self.assertTrue(reading_turn.is_held(self.lock))
        self.assertFalse(reading_turn.held_exclusively(self.lock))
        with open(self.lock) as f: self.assertEqual(f.read(), '')
        self.assertEqual(reading_turn.room_beside(self.lock), 0)
        old = self.start('B', 1, FORESAY_COPY_QUEUE=None)
        self.waits('B')
        self.ended(('A', queued), ('B', old))
        self.assertGreater(self.notes('made', 'end').index(('made', 'B')), max(i for i, note in enumerate(self.notes('made', 'end')) if note == ('end', 'A')))

    def test_a_queued_reading_does_not_pass_one_that_waits_to_be_alone(self):
        first = self.start('A', 2, HOLD='import os; assert os.path.exists(os.environ["HOME"] + "/go")')
        self.running('A')
        alone = self.start('B', 1, full=True, FORESAY_COPY_QUEUE=None)
        self.waits('B')
        later = self.start('C', 1)
        self.waits('C')
        open(os.path.join(self.home, 'go'), 'w').close()
        self.ended(('A', first), ('B', alone), ('C', later))
        made = [reading for _, reading in self.notes('made')]
        self.assertLess(made.index('B'), made.index('C'), made)


class Wanted(SideBySide):
    def test_a_queued_reading_waits_while_anything_says_it_waits_to_be_alone(self):
        """One from before the line stands in none: only the lock it holds says so."""
        wanting = subprocess.Popen(['sh', '-c', 'exec 9>> "$1"; flock -s 9; exec sleep 300', 'sh', reading_turn.wanted_of(self.lock)]); self.addCleanup(wanting.wait); self.addCleanup(wanting.kill)
        self.wait_for(lambda: reading_turn.is_held(reading_turn.wanted_of(self.lock)), 'the wish to be alone')
        reading = self.start('A', 1)
        self.waits('A')
        self.assertEqual(self.notes('made'), [])
        wanting.kill(); wanting.wait()
        self.ended(('A', reading))


class StillAlone(SideBySide):
    def test_a_measurement_of_copies_waits_to_be_alone(self):
        self.holding(lock=self.lock, how='written')
        done = self.start('A', 8, DEV_LOOP_COPIES='8', SHARDS=None)
        self.waits('A')
        self.assertEqual(self.notes('made'), [])
        done.kill()

    def test_the_rule_is_of_a_reading_of_dev_loop_sh_alone(self):
        env = self.env(**QUEUE)
        ask = lambda script, **more: subprocess.run([sys.executable, reading_turn.__file__, 'queued', script], env={**env, **more}, capture_output=True, text=True, timeout=30).stdout
        self.assertEqual(ask(SCRIPT), 'queued\n')
        for script, more in ((EXAM, {}), (SCRIPT, {'DEV_LOOP_COPIES': '12'}), (SCRIPT, {'FORESAY_COPY_IN': ''}), (SCRIPT, {'FORESAY_COPY_QUEUE': ''}), (SCRIPT, {reading_turn.NOT_QUEUED: '1'})):
            with self.subTest(script=script, more=more): self.assertEqual(ask(script, **more), '')

    def test_the_last_full_pass_is_named_under_a_name_of_the_writer_s_own_first(self):
        """Two full passes side by side may end at once."""
        written = []
        with mock.patch.object(only_pages, 'load_if_there', lambda _: {'readings': 'r', 'commit': 'c'}), mock.patch.object(only_pages, 'builds_read', lambda _: ['b']), mock.patch.object(only_pages, 'unscored_builds', lambda *_: []), \
                mock.patch.object(only_pages, 'last_full_file', lambda: os.path.join(self.home, 'last.json')), mock.patch.object(only_pages, 'ended_at', lambda _: 0), \
                mock.patch.object(only_pages.loop, 'write_json', lambda path, _: (written.append(path), open(path, 'w').close())):
            only_pages.remember(self.home)
        self.assertEqual(written, [os.path.join(self.home, f'last.json.{os.getpid()}.new')])

    def test_a_queued_reading_that_must_be_alone_after_all_waits_and_takes_the_slot_to_itself(self):
        holder = self.holding(lock=os.path.join(self.home, 'other-home', reading_turn.HOME_LOCK))
        beside = subprocess.Popen(['sh', '-c', 'exec 9>> "$1"; flock -s 9; exec sleep 300', 'sh', self.lock]); self.addCleanup(beside.wait); self.addCleanup(beside.kill)
        self.wait_for(lambda: reading_turn.is_held(self.lock), 'the shared hold')
        # a stand-in run of dev_loop.sh: it says whether it is queued, and ends as one that cannot read beside another the first time
        script = os.path.join(self.home, 'dev_loop.sh')
        with open(script, 'w') as f: f.write(f'echo "${{{reading_turn.NOT_QUEUED}:-queued}}" >> "$HOME/runs"; [ "${{{reading_turn.NOT_QUEUED}:-}}" ] || exit {reading_turn.NEEDS_ALONE}\n')
        argv = [sys.executable, reading_turn.__file__, 'start', self.lock, '--home', os.path.join(self.home, 'loop'), '--wait', '60', '--min-copies', '2', '--copy-mib', '2304', '--copy-uses-mib', '1037', '--copy-cores-percent', '120', '--', 'sh', script]
        waiting = self.start_it((argv, self.env(**QUEUE)))
        self.wait_for(lambda: 'waiting for its turn' in self.output_of_start(), 'the wait to be alone')
        beside.kill(); beside.wait()
        self.assertEqual(waiting.wait(30), 0, self.output_of_start())
        with open(os.path.join(self.home, 'runs')) as f: self.assertEqual(f.read().split(), ['queued', '1'])
        self.assertIsNone(holder.poll())

    def output_of_start(self):
        with open(os.path.join(self.home, 'output')) as f: return f.read()


if __name__ == '__main__': unittest.main()
