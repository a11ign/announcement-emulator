"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-722: the shared frozen-pages server is a user service, and a run can neither stop nor start it. frozen_pages.sh with a stand-in systemctl (everywhere), and
the service itself, as a test instance of its own on 127.0.0.1:18400, where a user systemd runs (the agents host: CI has none, and skips it)."""
import json, os, shutil, signal, subprocess, sys, tempfile, time, unittest, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import frozen_pages as fp
import test_frozen_pages as fixtures

RUNS_ALONE = "its servers listen on fixed ports"      # side_by_side.py

SCRIPT = os.path.join(HERE, 'frozen_pages.sh')
REPO = subprocess.run(['git', '-C', HERE, 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip()
REFUSED = 3
RESERVED_PORT, OWN_PORT = '18150', '18400'


def make_snapshots(home, pages=1):
    for i in range(pages):
        archive = os.path.join(home, f'page-{i:03}.har')
        fp.write_json(archive, fixtures.har())
        fp.build(archive, os.path.join(home, 'snapshots', f'page-{i:03}'), fixtures.PAGE)


class Hosted(unittest.TestCase):
    """A temp directory, a stand-in systemctl that says what a file says, and a way to run frozen_pages.sh against both."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.home = os.path.join(self.root, 'home'); os.makedirs(self.home)
        self.env_file = os.path.join(self.root, 'service.env')
        self.stub_bin = os.path.join(self.root, 'bin'); os.makedirs(self.stub_bin)
        self.state = os.path.join(self.root, 'state'); self.log = os.path.join(self.root, 'systemctl.log')
        with open(os.path.join(self.stub_bin, 'systemctl'), 'w') as f:
            f.write(f'#!/bin/sh\necho "$@" >> "{self.log}"\n[ "$2" = is-active ] || exit 0\ncat "{self.state}"\n[ "$(cat "{self.state}")" = active ]\n')
        os.chmod(os.path.join(self.stub_bin, 'systemctl'), 0o755)
        self.systemd(False)

    def systemd(self, active):
        with open(self.state, 'w') as f: f.write('active' if active else 'inactive')

    def service_home(self, home=None):
        with open(self.env_file, 'w') as f: f.write(f'FROZEN_HOME={home or self.home}\nFROZEN_BIND=127.0.0.1\nFROZEN_BASE_PORT=18100\n')

    def run_script(self, *args, home=None, env=None):
        environment = {**os.environ, 'PATH': self.stub_bin + os.pathsep + os.environ['PATH'], 'FROZEN_HOME': home or self.home,
                       'FROZEN_SERVICE': 'stub.service', 'FROZEN_SERVICE_ENV': self.env_file, **(env or {})}
        return subprocess.run(['sh', SCRIPT, *args], capture_output=True, text=True, env=environment, timeout=120)

    def a_run_of_ours(self):
        """A process standing for the shared server, with its serve.pid in the home: what a refused serve-stop must not kill."""
        process = subprocess.Popen(['sleep', '60']); self.addCleanup(lambda: (process.kill(), process.wait()))
        with open(os.path.join(self.home, 'serve.pid'), 'w') as f: f.write(str(process.pid))
        return process


class Refusals(Hosted):
    def test_serve_stop_refuses_while_the_service_runs_and_kills_nothing(self):
        self.service_home(); self.systemd(True); server = self.a_run_of_ours()
        result = self.run_script('serve-stop')
        self.assertEqual(result.returncode, REFUSED)
        self.assertIn('runs never start or stop it', result.stderr)
        self.assertIsNone(server.poll(), 'the refused serve-stop killed the server')

    def test_serve_start_refuses_while_the_service_runs_whatever_the_home(self):
        self.service_home(); self.systemd(True)
        other = os.path.join(self.root, 'other'); os.makedirs(other)
        for home in (self.home, other):
            result = self.run_script('serve-start', '127.0.0.1', '18400', home=home)
            self.assertEqual((result.returncode, 'runs never start or stop it' in result.stderr), (REFUSED, True), home)
            result = self.run_script('serve-stop', home=home)
            self.assertEqual(result.returncode, REFUSED, home)

    def test_a_service_that_is_restarting_still_refuses_a_run(self):
        self.service_home()
        with open(self.state, 'w') as f: f.write('activating')
        self.assertEqual(self.run_script('serve-start', '127.0.0.1', OWN_PORT).returncode, REFUSED)
        self.assertEqual(self.run_script('serve-stop').returncode, REFUSED)

    def test_the_services_home_spelled_another_way_is_still_its_home(self):
        self.service_home(); self.systemd(True); make_snapshots(self.home)
        pages = os.path.join(self.home, 'dev.json'); open(pages, 'w').write('[]')
        result = self.run_script('record', pages, home=self.home + '/../home/')
        self.assertEqual(result.returncode, REFUSED)
        self.assertTrue(os.path.isdir(os.path.join(self.home, 'snapshots', 'page-000')))

    def test_both_run_as_before_while_the_service_does_not(self):
        self.service_home(); self.systemd(False); make_snapshots(self.home)
        started = self.run_script('serve-start', '127.0.0.1', OWN_PORT)
        self.assertEqual(started.returncode, 0, started.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.home, 'serve.pid')))
        stopped = self.run_script('serve-stop')
        self.assertEqual((stopped.returncode, os.path.exists(os.path.join(self.home, 'serve.pid'))), (0, False), stopped.stderr)

    def test_record_refuses_the_services_home_and_deletes_nothing(self):
        self.service_home(); self.systemd(True); make_snapshots(self.home)
        pages = os.path.join(self.home, 'dev.json'); open(pages, 'w').write('[]')
        result = self.run_script('record', pages)
        self.assertEqual(result.returncode, REFUSED)
        self.assertTrue(os.path.isdir(os.path.join(self.home, 'snapshots', 'page-000')), 'record deleted the served snapshots')

    def test_serving_says_whether_the_service_serves_this_home(self):
        other = os.path.join(self.root, 'other'); os.makedirs(other)
        self.service_home(); self.systemd(True)
        self.assertEqual(self.run_script('serving').returncode, 0)
        self.assertEqual(self.run_script('serving', home=other).returncode, 1)
        self.systemd(False)
        self.assertEqual(self.run_script('serving').returncode, 1)


class AHomeTheServiceStandsIn(Hosted):
    """A11-1059: a home rounds.txt names, which the service serves beside its own: its serve.json says that the standing server, still running, serves it."""
    def setUp(self):
        super().setUp()
        self.service_home(os.path.join(self.root, 'first')); make_snapshots(self.home)
        self.pages = os.path.join(self.home, 'dev.json'); open(self.pages, 'w').write('[]')

    def served_by_a_server(self, pid, **facts):
        fp.write_json(os.path.join(self.home, 'serve.json'), {'server': {'pid': pid, **facts}})

    def test_record_refuses_it_and_it_counts_as_served(self):
        self.served_by_a_server(os.getpid(), standing=True); self.systemd(True)
        self.assertEqual(self.run_script('serving').returncode, 0)
        self.assertEqual(self.run_script('record', self.pages).returncode, REFUSED)
        self.assertTrue(os.path.isdir(os.path.join(self.home, 'snapshots', 'page-000')))

    def test_it_is_not_served_where_the_service_is_down_or_its_server_is_a_readings_or_gone(self):
        ended = subprocess.Popen(['true']); ended.wait()
        for active, pid, facts in ((False, os.getpid(), {'standing': True}), (True, os.getpid(), {}), (True, ended.pid, {'standing': True})):
            self.served_by_a_server(pid, **facts); self.systemd(active)
            self.assertEqual(self.run_script('serving').returncode, 1, (active, pid, facts))

    def test_a_run_of_its_own_whose_server_dies_is_not_waited_for_though_the_service_serves_the_home(self):
        self.served_by_a_server(os.getpid(), standing=True); self.systemd(True)
        fp.write_json(os.path.join(self.home, 'snapshots', 'page-000', 'index.json'), {'address': 'broken'})
        began = time.monotonic()
        self.assertEqual(self.run_script('serve-start', '--own', '127.0.0.1', OWN_PORT).returncode, 1)
        self.assertLess(time.monotonic() - began, 20)

    def test_record_leaves_no_recorded_ports_of_the_old_snapshots(self):
        self.served_by_a_server(os.getpid()); self.systemd(False)
        self.run_script('record', self.pages)      # fails past the deletion: the temp home has no project to record with
        self.assertFalse(os.path.exists(os.path.join(self.home, 'serve.json')))


class ServiceSource(unittest.TestCase):
    def test_the_services_clone_is_made_from_the_repository_by_its_current_name(self):
        with open(SCRIPT) as f:
            line = next(line for line in f if line.startswith('SERVICE_SOURCE='))
        environment = {k: v for k, v in os.environ.items() if k != 'FROZEN_SERVICE_SOURCE'}
        run = subprocess.run(['sh', '-c', line + 'echo "$SERVICE_SOURCE"'], capture_output=True, text=True, env=environment, check=True)
        self.assertEqual(run.stdout.strip(), 'https://github.com/a11ign/foresay.git')


class Own(Hosted):
    def test_own_refuses_the_services_home_but_not_another(self):
        self.service_home(); self.systemd(True); make_snapshots(self.home)
        result = self.run_script('serve-start', '--own', '127.0.0.1', OWN_PORT)
        self.assertEqual((result.returncode, 'FROZEN_HOME of its own' in result.stderr), (REFUSED, True), result.stderr)
        self.assertEqual(self.run_script('serve-stop', '--own').returncode, REFUSED)
        mine = os.path.join(self.root, 'mine'); os.makedirs(mine); make_snapshots(mine)
        started = self.run_script('serve-start', '--own', '127.0.0.1', OWN_PORT, home=mine)
        self.assertEqual(started.returncode, 0, started.stderr)
        stopped = self.run_script('serve-stop', '--own', home=mine)
        self.assertEqual((stopped.returncode, os.path.exists(os.path.join(mine, 'serve.pid'))), (0, False), stopped.stderr)

    def test_own_refuses_the_reserved_block_with_the_service_running_or_not(self):
        mine = os.path.join(self.root, 'mine'); os.makedirs(mine); make_snapshots(mine)
        self.service_home()
        for active in (True, False):
            self.systemd(active)
            result = self.run_script('serve-start', '--own', '127.0.0.1', RESERVED_PORT, home=mine)
            self.assertEqual((result.returncode, '18100-18299 belong to the shared server' in result.stderr), (REFUSED, True), result.stderr)
        self.assertFalse(os.path.exists(os.path.join(mine, 'serve.pid')))

    def test_own_refuses_a_block_that_runs_into_the_reserved_one(self):
        mine = os.path.join(self.root, 'mine'); os.makedirs(mine); make_snapshots(mine, pages=3)
        self.systemd(False)
        self.assertEqual(self.run_script('serve-start', '--own', '127.0.0.1', '18098', home=mine).returncode, REFUSED)      # 18098-18100
        self.assertEqual(self.run_script('serve-start', '--own', '127.0.0.1', '18298', home=mine).returncode, REFUSED)      # 18298-18300


class RunsReadTheService(unittest.TestCase):
    """dev_loop.sh's and unexplained_split.sh's own serve steps, run against a frozen_pages.sh that only logs what it is asked."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.log = os.path.join(self.root, 'calls.log')
        with open(os.path.join(self.root, 'frozen_pages.sh'), 'w') as f:
            f.write(f'echo "$@" >> "{self.log}"\n[ "$1" != serving ] || [ "$SERVING" = 1 ]\n')

    def calls(self):
        if not os.path.exists(self.log): return []
        with open(self.log) as f: return f.read().split('\n')[:-1]

    def function(self, script, start, end):
        return subprocess.run(['sed', '-n', f'/{start}/,/{end}/p', os.path.join(HERE, script)], capture_output=True, text=True, check=True).stdout

    def run_dev_loop(self, serving):
        pages = os.path.join(self.root, 'pages.json'); open(pages, 'w').write('{"url": "http://capture-host:18100/"}')
        out = os.path.join(self.root, 'out'); os.makedirs(out)
        code = ('set -eu\nHERE="$ROOT"; PAGES="$ROOT/pages.json"; OUT="$ROOT/out"; HOME_DIR="$ROOT/loop"; FROZEN_BIND=127.0.0.1; FROZEN_HOME="$ROOT/home"\n'
                + self.function('dev_loop.sh', '^serve_frozen()', '^}') + self.function('dev_loop.sh', '^hold_homes()', '^}') + self.function('dev_loop.sh', '^serve_extra_homes()', '^}') + self.function('dev_loop.sh', '^stop_frozen()', '^}')
                + self.function('dev_loop.sh', '^on_exit()', '^}') + 'MIRROR=""; SERVERS_UP=""; RESULTS="$OUT"; FINISHED_READINGS=""\ntrap on_exit EXIT\nserve_frozen\n')      # the server is stopped as the pass ends
        return subprocess.run(['sh', '-c', code], env={**os.environ, 'ROOT': self.root, 'SERVING': '1' if serving else '0'}, capture_output=True, text=True, timeout=60)

    def test_dev_loop_on_live_pages_serves_nothing_and_needs_no_serve_json_in_a_private_home(self):
        """The README's `DEV_LOOP_HOME=$FROZEN_HOME dev_loop.sh` on a private home: no capture-host page, so no server is asked for or read."""
        pages = os.path.join(self.root, 'pages.json'); open(pages, 'w').write('{"url": "https://www.example.test/"}')
        os.makedirs(os.path.join(self.root, 'out'))
        code = ('set -eu\nHERE="$ROOT"; PAGES="$ROOT/pages.json"; OUT="$ROOT/out"; FROZEN_HOME="$ROOT/private-home"\n'
                + self.function('dev_loop.sh', '^serve_frozen()', '^}') + self.function('dev_loop.sh', '^hold_homes()', '^}') + self.function('dev_loop.sh', '^serve_extra_homes()', '^}') + 'serve_frozen\n')
        result = subprocess.run(['sh', '-c', code], env={**os.environ, 'ROOT': self.root, 'SERVING': '1'}, capture_output=True, text=True, timeout=60)
        self.assertEqual((result.returncode, self.calls()), (0, []), result.stderr)

    def run_split(self, serving):
        code = ('set -eu\nHERE="$ROOT"; FROZEN_BIND=127.0.0.1\n' + self.function('unexplained_split.sh', '^if ! sh .*serving', '^fi$'))
        return subprocess.run(['sh', '-c', code], env={**os.environ, 'ROOT': self.root, 'SERVING': '1' if serving else '0'}, capture_output=True, text=True, timeout=60)

    def test_dev_loop_neither_starts_nor_stops_the_service(self):
        result = self.run_dev_loop(serving=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['serving'])

    def test_dev_loop_serves_and_stops_its_own_where_no_service_runs(self):
        result = self.run_dev_loop(serving=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['serving', 'serve-start 127.0.0.1 18100', 'serve-stop'])

    def test_unexplained_split_neither_starts_nor_stops_the_service(self):
        result = self.run_split(serving=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['serving'])

    def test_unexplained_split_serves_and_stops_its_own_where_no_service_runs(self):
        result = self.run_split(serving=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['serving', 'serve-start 127.0.0.1 18100', 'serve-stop'])


def user_systemd():
    try: return subprocess.run(['systemctl', '--user', 'is-system-running'], capture_output=True, text=True).stdout.strip() in ('running', 'degraded')
    except FileNotFoundError: return False


@unittest.skipUnless(user_systemd(), 'no user systemd here (CI): the agents host runs this')
class TheServiceSurvives(unittest.TestCase):
    """A test instance of the service, on its own name, home and port 18400: never the shared one."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.home = os.path.join(self.root, 'home'); os.makedirs(self.home); make_snapshots(self.home, pages=2)
        self.unit = f'announcement-emulator-frozen-pages-test-{os.getpid()}.service'
        self.env = {**os.environ, 'FROZEN_HOME': self.home, 'FROZEN_SERVICE': self.unit, 'FROZEN_SERVICE_ENV': os.path.join(self.root, 'service.env'),
                    'FROZEN_SERVICE_CHECKOUT': os.path.join(self.root, 'checkout'), 'FROZEN_SERVICE_SOURCE': REPO,
                    'FROZEN_SERVICE_REF': subprocess.run(['git', '-C', REPO, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()}
        self.addCleanup(lambda: subprocess.run(['sh', SCRIPT, 'service-uninstall'], env=self.env, capture_output=True))

    def systemctl(self, *args):
        return subprocess.run(['systemctl', '--user', *args], capture_output=True, text=True).stdout.strip()

    def main_pid(self): return int(self.systemctl('show', '-p', 'MainPID', '--value', self.unit))

    def answers(self):
        try:
            with open(os.path.join(self.home, 'serve.json')) as f: url = json.load(f)['pages'][0]['url']
        except (OSError, ValueError, KeyError): return False
        try:
            with urllib.request.urlopen(url, timeout=3) as r: return r.status == 200
        except OSError: return False

    def wait(self, condition, seconds, what):
        deadline = time.time() + seconds
        while time.time() < deadline:
            if condition(): return
            time.sleep(0.5)
        self.fail(f'{what} did not happen within {seconds} s')

    def test_the_service_survives_a_runs_serve_stop_and_comes_back_when_killed(self):
        installed = subprocess.run(['sh', SCRIPT, 'service-install', '127.0.0.1', OWN_PORT], env=self.env, capture_output=True, text=True, timeout=180)
        self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
        self.wait(self.answers, 30, 'the service answering')
        pid = self.main_pid()
        stop = subprocess.run(['sh', SCRIPT, 'serve-stop'], env=self.env, capture_output=True, text=True, timeout=60)      # what a run does
        self.assertEqual(stop.returncode, REFUSED, stop.stderr)
        self.assertEqual((self.systemctl('is-active', self.unit), self.main_pid(), self.answers()), ('active', pid, True))
        os.kill(pid, signal.SIGKILL)
        self.wait(lambda: self.systemctl('is-active', self.unit) == 'active' and self.main_pid() not in (0, pid) and self.answers(), 15, 'the restart')
        self.assertEqual(self.run_serving(), 0)

    def run_serving(self): return subprocess.run(['sh', SCRIPT, 'serving'], env=self.env, capture_output=True).returncode


if __name__ == '__main__': unittest.main()
