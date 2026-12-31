"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1197_page_time.py'   (from the repository root)

A11-1197: a page's time starts when its container has begun. Two loops of a queue take a page each and read it with the real `copy_limit.py` in a container of a stand-in cluster, which admits one copy at once and the
other some seconds later. The pages take the same time. What a cluster and a browser do is stood in for."""
import glob, json, os, subprocess, sys, tempfile, threading, unittest

import quiet_monitoring  # noqa: F401
from monitor import events

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = '160.0.8195.19'
ADMITTED_AFTER = 3
PAGE_SECONDS = 1

# `create` leaves a process that waits $ADMITTED_AFTER seconds, notes when it starts the container, and runs the Job's own `hold` with the page's command in place of the limit's read-back, which needs a cgroup
KUBECTL = '''import json, os, subprocess, sys, time
if sys.argv[1] == 'admit':
    time.sleep(float(os.environ['ADMITTED_AFTER']))
    with open(os.path.join(os.environ['HOME'], 'started-' + os.environ['FORESAY_COPY']), 'w') as f: f.write(str(time.time()))
    command = json.loads(sys.argv[2])
    hold, inside = command[:command.index('--') + 1], command[command.index('--') + 1:]
    status, page = inside[inside.index('--status') + 1], inside[inside.index('--') + 1:]
    with open(status, 'w') as f: json.dump({'kills': 0, 'peakMb': 1}, f)      # read once the copy has ended
    subprocess.run([sys.executable, *hold[1:], *page])
elif sys.argv[1] == 'create':
    command = json.load(sys.stdin)['spec']['template']['spec']['containers'][0]['command']
    subprocess.Popen([sys.executable, __file__, 'admit', json.dumps(command)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
elif sys.argv[1:3] == ['get', 'pods']: print(json.dumps({'items': []}))
'''

# the run of a page: it leaves what page_queue.py asks of a whole one
PAGE = f'sleep {PAGE_SECONDS}; mkdir -p "$0" test-results/announcement-emulator; echo {{}} > "$0/report.json"; echo \'{{"workers": []}}\' > "$0/run.json"'


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


class PageTime(unittest.TestCase):
    """One reading of two pages, read once for all the tests."""
    @classmethod
    def setUpClass(cls):
        held = tempfile.TemporaryDirectory(); cls.addClassCleanup(held.cleanup)
        cls.home = os.path.realpath(held.name)
        kubectl = os.path.join(cls.home, 'kubectl.py')
        with open(kubectl, 'w', encoding='utf-8') as f: f.write(KUBECTL)
        cls.queue, cls.log, cls.events = (os.path.join(cls.home, name) for name in ('queue.json', 'copies.log', 'events'))
        os.mkdir(cls.events)
        cls.env = {**os.environ, 'HOME': cls.home, 'KUBECTL': f'{sys.executable} {kubectl}', 'FORESAY_COPY_IN': 'pod', 'FORESAY_COPY_QUEUE': 'default', 'FORESAY_COPY_IMAGE': 'an-image:1',
                   'COPY_LIMIT_LOG': cls.log, events.FOLDER: cls.events}
        files = [os.path.join(cls.home, f'pages-{n}.json') for n in (0, 1)]
        for n, file in enumerate(files):
            with open(file, 'w', encoding='utf-8') as f: json.dump([{'address': f'http://capture-host:{18100 + n}/'}], f)
        cls.page_queue('init', '--build', BUILD, '--copies', '2', '--say', os.path.join(cls.home, 'read.log'), '--copies-log', cls.log, *files)
        cls.said = {}
        loops = [threading.Thread(target=cls.loop, args=(copy, wait)) for copy, wait in ((1, 0), (2, ADMITTED_AFTER))]
        for loop in loops: loop.start()
        for loop in loops: loop.join()

    @classmethod
    def page_queue(cls, verb, *words):
        first = [words[0], cls.queue] if verb == 'take' else [cls.queue, *words]
        return subprocess.run([sys.executable, os.path.join(HERE, 'page_queue.py'), verb, *first], env=cls.env, cwd=cls.home, capture_output=True, text=True, check=True, timeout=60).stdout.strip()

    @classmethod
    def loop(cls, copy, admitted_after):
        """As dev_loop.sh's `copy_loop`, for one page."""
        file = cls.page_queue('take', str(copy)).split()[1]
        project = os.path.join(cls.home, f'project-{copy}'); os.mkdir(project)
        run = subprocess.run([sys.executable, os.path.join(HERE, 'copy_limit.py'), 'run', '--workers', '1', '--each-mib', '100', '--', 'sh', '-c', PAGE, file.removesuffix('.json')], cwd=project,
                             env={**cls.env, 'FORESAY_COPY': str(copy), 'ADMITTED_AFTER': str(admitted_after)}, capture_output=True, text=True, check=False, timeout=60)
        cls.said[copy] = run.stderr
        cls.page_queue('done', str(copy), file, str(run.returncode))

    def test_a_page_that_waited_for_room_has_the_time_of_one_that_did_not(self):
        pages = load(self.queue)['pages'].values()
        self.assertEqual([page['state'] for page in pages], ['kept', 'kept'], self.said)
        first, second = (page['seconds'] for page in pages)
        self.assertLess(abs(first - second), 1, (first, second))

    def test_the_monitoring_is_told_of_a_copy_once_its_container_has_begun(self):
        found = []
        for path in glob.glob(os.path.join(self.events, '*.jsonl')):
            with open(path, encoding='utf-8') as f: found += map(json.loads, f)
        with open(os.path.join(self.home, 'started-2'), encoding='utf-8') as f: started = float(f.read())
        starts = sorted(event['t'] for event in found if event['e'] == 'copy-start')
        self.assertEqual(len(starts), 2, found)
        self.assertGreaterEqual(starts[1], started)


if __name__ == '__main__': unittest.main()
