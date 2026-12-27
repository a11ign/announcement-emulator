"""A11-1070: a test never reports to the real monitoring (quiet_monitoring.py)."""
import glob, json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AGREEMENT = os.path.dirname(HERE)
sys.path.insert(0, AGREEMENT)
import quiet_monitoring                  # noqa: E402,F401
from monitor import start, store         # noqa: E402

# what names a script of a reading, or a module that runs one
NAMES_A_READING = re.compile(r'pass_scope|dev_loop|replay_pass|production_exam|score_round|copy_limit|reading_turn|monitor')


class Quiet(unittest.TestCase):
    def test_every_test_module_that_names_a_reading_is_quiet(self):
        loud = []
        for path in glob.glob(os.path.join(AGREEMENT, '**', 'test_*.py'), recursive=True):
            with open(path, encoding='utf-8') as f: text = f.read()
            if NAMES_A_READING.search(text) and not re.search(r'^import quiet_monitoring\b', text, re.M): loud.append(os.path.relpath(path, AGREEMENT))
        self.assertEqual(loud, [], 'these import no quiet_monitoring')

    def test_a_pass_started_from_a_test_finds_no_settings_of_the_home_folder(self):
        """A home with real-looking settings that name a stand-in store: the start of a pass, as pass_scope.sh makes it, makes no folder and sends nothing."""
        stand_in = store.Store(); self.addCleanup(stand_in.close)
        with tempfile.TemporaryDirectory() as home:
            settings = os.path.join(home, '.config', 'a11ign', 'foresay-monitor.json')
            os.makedirs(os.path.dirname(settings))
            with open(settings, 'w', encoding='utf-8') as f: json.dump(stand_in.config(address='http://127.0.0.1'), f)      # with no address a settings file sends nothing
            done = subprocess.run(['sh', '-c', f'HERE="{AGREEMENT}"; . "$HERE/pass_scope.sh"; monitor_pass; echo "events=$FORESAY_EVENTS"'], capture_output=True, text=True, timeout=60, env={**os.environ, 'HOME': home})
            self.assertEqual((done.returncode, done.stdout), (0, 'events=\n'), done.stderr)
            self.assertFalse(os.path.exists(os.path.join(home, '.local', 'share', 'a11ign')))
        self.assertEqual(stand_in.bodies, [])

    def test_the_folder_of_passes_and_state_is_the_test_runs_own(self):
        self.assertEqual(start.state_home(), os.path.join(quiet_monitoring.FOLDER, 'monitor'))


if __name__ == '__main__': unittest.main()
