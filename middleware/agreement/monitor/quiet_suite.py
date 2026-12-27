"""A11-1070: runs the whole suite of middleware/agreement in a home folder whose settings name a stand-in store, and fails where the store was sent anything, or the suite did not run. A test that fails only for the made-up home (a user unit is looked up in the real one)
is printed by unittest and does not fail this check: the suite's own run judges the tests. From the repository root:

    python3 middleware/agreement/monitor/quiet_suite.py [unittest's options]"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
AGREEMENT = os.path.dirname(HERE)
sys.path.insert(0, AGREEMENT)
from monitor import store      # noqa: E402


def main(options):
    stand_in = store.Store()
    with tempfile.TemporaryDirectory() as home:
        settings = os.path.join(home, '.config', 'a11ign', 'foresay-monitor.json')
        os.makedirs(os.path.dirname(settings))
        with open(settings, 'w', encoding='utf-8') as f: json.dump(stand_in.config(address='http://127.0.0.1'), f)      # with no address a settings file sends nothing
        env = {k: v for k, v in os.environ.items() if not k.startswith('FORESAY_')}
        status = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', AGREEMENT, '-t', AGREEMENT, '-p', 'test_*.py', *options], env={**env, 'HOME': home}).returncode
    stand_in.close()
    print(f'quiet suite: the suite ended with {status}, and the store of the home folder was sent {len(stand_in.bodies)} requests')
    for path, body in stand_in.bodies[:5]: print(path, body[:200])
    return 1 if stand_in.bodies or status not in (0, 1) else 0      # 1 is unittest's own for a test that failed


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
