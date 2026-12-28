"""A11-1070: a test never reports to the real monitoring (monitor/README.md). Every test module that names a reading's scripts imports this (monitor/test_quiet.py holds that). It gives what the test run starts a settings
file that is not there, so that no sender starts, and a folder for passes and state of the run's own. A test that wants a report names its own settings file and folder."""
import atexit, os, shutil, tempfile

FOLDER = tempfile.mkdtemp(prefix='foresay-quiet-')
atexit.register(shutil.rmtree, FOLDER, ignore_errors=True)
os.environ['FORESAY_MONITOR'] = os.path.join(FOLDER, 'no-settings.json')
os.environ['FORESAY_MONITOR_HOME'] = os.path.join(FOLDER, 'monitor')
os.environ.pop('FORESAY_EVENTS', None)      # a test run under a pass that reports says nothing into that pass's folder
