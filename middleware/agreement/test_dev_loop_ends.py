"""systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop_ends.py'   (from the repository root)

Run it, and every mutation check, in a scope of its own as above: see test_pass_scope.py, whose clean-up and its guard these tests take.

A11-874: `dev_loop.sh`, started as a person starts it, leaves nothing running however it ends, and what an unfinished pass wrote is never where a finished one's results are. The scope is real; the browsers, the pages and the
scoring are stand-ins, and `HOME` is a temporary folder, so that no test uses this host's loop home, reading lock or page servers."""
import os, shutil, signal, sys, unittest

import quiet_monitoring  # noqa: F401
from test_dev_loop import path_without_atomaut
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them; a pass here has a made-up HOME)
from test_pass_scope import ENDINGS, GIB_KB, HERE, Scoped, lines, read, write, write_json

SCRIPT = os.path.join(HERE, 'dev_loop.sh')
A, B = '160.0.8195.19', '159.0.8154.6'
ADDRESS = '10.1.2.3'
# what a batch of the corpus leaves: its report, its summary and a runtime's log that names the address the pages are served on
READS = ('mkdir -p test-results/announcement-emulator; echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json; echo [] > test-results/announcement-emulator/records-0.json\n'
         f'echo "read http://{ADDRESS}:18100/" > test-results/announcement-emulator/worker-0.log\n')


class Loop(Scoped):
    """`dev_loop.sh` in a temporary home, with stand-ins for what reads and scores: no test of its own, so that another module's tests can start a pass the same way (test_reading_turn.py)."""
    def setUp(self):
        super().setUp()
        self.bin, self.out, self.loop = (os.path.join(self.home, name) for name in ('bin', 'out', 'loop'))
        self.readings = os.path.join(self.loop, 'readings', 'pass-1')
        write(os.path.join(self.home, 'meminfo'), f'MemTotal: {64 * GIB_KB} kB\nMemAvailable: {20 * GIB_KB} kB\n')
        for build in (A, B): os.makedirs(os.path.join(self.loop, 'projects', build))
        self.stand_in('node', 'exit 0')
        # the pages are read from a server that runs already; the bundle's build is the test's to stop
        self.stand_in('sh', f'case "$1" in */frozen_pages.sh) exit 0 ;; */bundle/build.sh)\n{self.leave}touch "{self.home}/ready"; sleep 300 ;;\nesac\nexec /bin/sh "$@"\n')
        self.npx(f'{self.leave}touch "{self.home}/ready"\nsleep 300\n')
        self.python()

    def stand_in(self, name, body): write(os.path.join(self.bin, name), '#!/bin/sh\n' + body, 0o755)

    def npx(self, body): self.stand_in('npx', body)

    def python(self, figure='echo new > "$3/dev-figure.json"; echo new > "$3/dev-figure.txt"'):
        """A `python3` that runs the supervisor and `pass.json`'s own writer, and stands in for the rest of the pass."""
        page = '[{"address": "http://capture-host:18100/"}]'
        batches = '''for n in 0 1; do printf '[{"address": "http://capture-host:1810%s/"}]' "$n" > "$5/pages-$n.json"; echo "$5/pages-$n.json"; done'''
        self.stand_in('python3', f'''case "$1 $2" in */pass_scope.py\\ *|*/copy_limit.py\\ *|*/reading_turn.py\\ *|*/replay_pass.py\\ note|*/page_queue.py\\ *|*/page_times.py\\ *|*/host_rounds.py\\ *|*/page_ports.py\\ hold|-c\\ *) exec "{sys.executable}" "$@" ;;
  */only_pages.py\\ select) printf '%s\\n' "{self.home}/before" 18527 18500; exit 0 ;;
  */only_pages.py\\ score) echo compared > "$3/only-pages.txt"; exit 0 ;;
  */only_pages.py\\ remember) echo "$3" > "{self.home}/remembered"; exit 0 ;;
  */replay_pass.py\\ commit) echo abc123; exit 0 ;;
  */miss_groups.py\\ previous) echo "{self.home}/owner-19"; exit 0 ;;
  */strict_agreement.py\\ against) echo "$@" >> "{self.home}/strict"; exit 0 ;;
esac
case "$2" in
  pages) printf '%s' '{page}' > "$3" ;;
  pages-file) echo /dev/null ;;
  batches) {batches} ;;
  meta) echo '{{}}' ;;
  identity) echo '{{}}' > "$3" ;;
  index) echo '{{}}' > "$3/recordings.json" ;;
  merge) mkdir -p "$3/announcement-emulator"; echo {{}} > "$3/announcement-emulator/run.json"; echo {{}} > "$3/report.json" ;;
  name-report) cp "$3" "$5" ;;
  runs) echo "$@" >> "{self.home}/runs" ;;
  figure) {figure} ;;
esac
while [ $# -gt 1 ]; do [ "$1" != --out ] || mkdir -p "$2"; shift; done
''')

    def loop_pass(self, *args, out=None, **env):
        base = {'HOME': self.home, 'DEV_LOOP_HOME': self.loop, 'FROZEN_HOME': os.path.join(self.home, 'frozen'), 'FROZEN_BIND': ADDRESS, 'MEMINFO': os.path.join(self.home, 'meminfo'),
                'PATH': f'{self.bin}:{path_without_atomaut()}', 'PASS_SCOPE_MAIN': '', 'ATOMAUT_BUDGET_RUN': '', 'DEV_LOOP_TURN': '', 'DEV_LOOP_BUILDS': '', 'SHARDS': '1', 'WORKERS': '', 'ATOMAUT_BUDGET_JOBS': '', 'AGENT_ORG_BUDGET_JOBS': ''}
        return self.start(['sh', SCRIPT, out or self.out, '--pass', '1', *args], {**base, **env})

    def full(self, *args, **env): return self.loop_pass('--primary-only', '--no-build', '--full', 'a test', *args, **env)

    def forget(self):
        for path in (os.path.join(self.home, 'ready'), self.pids, self.scopes):
            if os.path.exists(path): os.remove(path)

    def wait_until_ready(self): self.wait_for('the pass to be where it is stopped', lambda: os.path.exists(os.path.join(self.home, 'ready')))

    def files(self, folder):
        found = {}      # byte for byte, as text: some are packed
        for f, _, names in os.walk(folder):
            for n in names:
                with open(os.path.join(f, n), 'rb') as held: found[os.path.relpath(os.path.join(f, n), folder)] = held.read().decode('latin-1')
        return found


class DevLoop(Loop):

    def stop_a_reading(self, **env):
        for sig, status in ENDINGS[:2]:
            with self.subTest(sig.name):
                self.forget()
                done = self.full(**env)
                self.wait_until_ready()
                done.send_signal(sig)
                self.assertEqual(done.wait(30), status, self.output())
                self.assert_nothing_is_left()
                self.assertFalse(os.path.exists(self.readings))
                self.assertEqual([n for n in os.listdir(self.out) if n == 'pass.json' or n.startswith('dev-figure')], [])
                self.assert_the_lock_is_free()

    def test_a_reading_in_batches_that_is_killed_leaves_no_process_and_no_half_result(self):
        self.stop_a_reading()

    def test_a_reading_in_shards_that_is_killed_leaves_no_process_and_no_half_result(self):
        self.stop_a_reading(SHARDS='2')

    def test_a_pass_that_ends_well_is_in_place_and_leaves_no_process(self):
        self.npx(self.leave + READS)
        done = self.full('--record')
        self.assertEqual(done.wait(60), 0, self.output())
        self.assert_nothing_is_left()
        kept = self.files(self.out)
        for name in ('dev-figure.json', 'dev-figure.txt', 'pass.json', 'linux-readings.txt'): self.assertIn(name, kept)
        self.assertEqual(kept['linux-readings.txt'].strip(), self.readings)
        self.assertIn(f'"readings": "{self.readings}"', kept['pass.json'])
        self.assertTrue(os.path.exists(os.path.join(self.readings, B, 'report.json')))
        self.assertEqual(os.readlink(os.path.join(self.loop, 'recordings', 'current')), self.readings)
        self.assertEqual(read(os.path.join(self.home, 'remembered')).strip(), self.out)
        # A11-1299: what moved since the pass before is said of the results, once the table of units is built
        self.assertEqual(read(os.path.join(self.home, 'strict')).split()[1:], ['against', self.out, '--before', os.path.join(self.home, 'owner-19')])
        self.assertFalse(os.path.exists(self.out + '.unfinished'))
        self.assertEqual(os.listdir(os.path.join(self.loop, 'readings', 'unfinished')), [])
        self.assertEqual([name for name, text in {**kept, **self.files(self.readings)}.items() if '.unfinished' in text or '/unfinished/' in text], [])
        # the server's address is in no log that was moved in, and the pages file that holds it is gone
        self.assertEqual([name for name, text in kept.items() if ADDRESS in text], [])
        self.assertIn('read http://capture-host:18100/', ''.join(text for name, text in kept.items() if name.startswith('runtime-')))
        self.assertFalse(os.path.exists(os.path.join(self.loop, 'served-pages.json')))
        self.assert_the_lock_is_free()

    def earlier_pass(self):
        for name in ('pass.json', 'dev-figure.json', 'dev-figure.txt', 'units/units.jsonl', 'scored/r/bars.txt', 'read-x.log'): write(os.path.join(self.out, name), f'earlier {name}')
        return self.files(self.out)

    def test_a_reading_that_fails_leaves_the_earlier_results_as_they_were(self):
        earlier = self.earlier_pass()
        self.npx(self.leave + 'exit 1\n')
        done = self.full()
        self.assertNotEqual(done.wait(60), 0, self.output())
        self.assertEqual(self.files(self.out), earlier)
        self.assertFalse(os.path.exists(self.readings))
        self.assertIn(f'what it wrote is in {self.out}.unfinished', self.output())
        self.assert_nothing_is_left()

    def test_a_score_that_fails_keeps_the_whole_reading_and_leaves_the_earlier_results_as_they_were(self):
        earlier = self.earlier_pass()
        self.npx(self.leave + READS)
        self.python(figure='echo half > "$3/dev-figure.json"; exit 3')
        done = self.full()
        self.assertEqual(done.wait(60), 3, self.output())
        self.assertEqual(self.files(self.out), earlier)
        self.assertTrue(os.path.exists(os.path.join(self.readings, B, 'report.json')))
        self.assertIn(f'its readings are in {self.readings}', self.output())
        self.assert_nothing_is_left()

    def test_readings_made_elsewhere_are_scored_beside_the_linux_passs_tables_in_its_out_dir(self):
        linux, elsewhere = os.path.join(self.home, 'linux'), os.path.join(self.home, 'elsewhere')
        for build in (A, B): write(os.path.join(elsewhere, build, 'report.json'), '{}')
        write(os.path.join(self.out, 'linux-readings.txt'), linux + '\n'); write(os.path.join(self.out, 'pass.json'), 'the Linux pass')
        write(os.path.join(self.out, 'work', 'kept'), 'of the Linux pass')
        done = self.loop_pass('--score-only', elsewhere, 'devtools-macos')
        self.assertEqual(done.wait(60), 0, self.output())
        self.assertIn(f'devtools-linux={linux}', read(os.path.join(self.home, 'runs')))
        kept = self.files(self.out)
        self.assertEqual((kept['pass.json'], kept['work/kept'], kept['linux-readings.txt']), ('the Linux pass', 'of the Linux pass', linux + '\n'))
        self.assertIn('dev-figure.json', kept)
        self.assertFalse(os.path.exists(self.out + '.unfinished'))

    def test_a_linux_reading_scored_again_is_named_for_the_macos_ones_and_the_record_of_borrowed_servers_stays(self):
        for build in (A, B): write(os.path.join(self.readings, build, 'report.json'), '{}')
        write(os.path.join(self.out, 'borrowed-servers.jsonl'), 'of the pass that read')
        done = self.loop_pass('--primary-only', '--score-only', self.readings, 'devtools-linux')
        self.assertEqual(done.wait(60), 0, self.output())
        kept = self.files(self.out)
        self.assertEqual((kept['linux-readings.txt'].strip(), kept['borrowed-servers.jsonl']), (self.readings, 'of the pass that read'))
        self.assertEqual(read(os.path.join(self.home, 'strict')).split()[1:], ['against', self.out])      # A11-1299: the last full pass may be later than this one

    def test_an_out_dir_that_is_a_symlink_keeps_the_linux_passs_files_through_a_macos_score(self):
        real, elsewhere = os.path.join(self.home, 'real'), os.path.join(self.home, 'elsewhere')
        for build in (A, B): write(os.path.join(elsewhere, build, 'report.json'), '{}')
        write(os.path.join(real, 'linux-readings.txt'), 'linux\n'); write(os.path.join(real, 'pass.json'), 'the Linux pass')
        os.symlink(real, self.out)
        done = self.loop_pass('--score-only', elsewhere, 'devtools-macos')
        self.assertEqual(done.wait(60), 0, self.output())
        self.assertEqual(read(os.path.join(real, 'pass.json')), 'the Linux pass')
        self.assertIn('dev-figure.json', os.listdir(real))

    def test_a_signal_while_the_results_are_moved_in_does_not_say_the_pass_was_not_finished(self):
        self.npx(self.leave + READS)
        python = os.path.join(self.bin, 'python3')
        write(python, read(python).replace('case "$1 $2" in ', f'case "$1 $2" in */pass_scope.py\\ promote) "{sys.executable}" "$@"; kill -TERM $PPID; exit 0 ;; ', 1), 0o755)
        done = self.full()
        done.wait(60)
        self.assertIn('pass.json', os.listdir(self.out))
        self.assertNotIn('not finished', self.output())
        self.assert_nothing_is_left()

    def test_no_build_after_a_build_that_was_stopped_is_refused(self):
        done = self.loop_pass('--primary-only', '--full', 'a test')
        self.wait_until_ready()
        done.kill()
        self.assertEqual(done.wait(30), -9, self.output())
        self.assert_nothing_is_left()
        self.assertEqual(self.full().wait(30), 2, self.output())
        self.assertIn('the last build was stopped part way', self.output())

    def test_a_few_pages_of_which_one_build_was_not_read_are_left_unfinished(self):
        write_json(os.path.join(self.home, 'before', 'pass.json'), {})
        self.npx(self.leave + f'case "$(pwd)" in */{B}) exit 1 ;; esac\n' + READS)
        done = self.loop_pass('--primary-only', '--no-build', '--only', '18527')
        self.assertEqual(done.wait(60), 1, self.output())
        self.assertEqual([n for n in os.listdir(self.out) if n in ('pass.json', 'only-pages.txt')], [])
        self.assertTrue(os.path.exists(os.path.join(self.out + '.unfinished', 'only-pages.txt')))      # the build that was read is still compared
        self.assertFalse(os.path.exists(self.readings))
        self.assert_nothing_is_left()

    def test_a_few_pages_that_were_all_read_are_in_place(self):
        self.npx(self.leave + READS)
        write(os.path.join(self.out, 'only', 'of-an-earlier-run'), 'old')
        done = self.loop_pass('--primary-only', '--no-build', '--only', '18527')
        self.assertEqual(done.wait(60), 0, self.output())
        kept = self.files(self.out)
        self.assertIn(f'"readings": "{self.readings}"', kept['pass.json'])
        self.assertIn('only-pages.txt', kept)
        self.assertNotIn('only/of-an-earlier-run', kept)
        self.assertEqual(read(os.path.join(self.readings, 'only.txt')).strip(), '18527')
        self.assertFalse(os.path.exists(self.out + '.unfinished'))
        self.assert_nothing_is_left()


if __name__ == '__main__': unittest.main()
