"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1173_earlier_probes.py'

A11-1173: `earlier_probes.mjs` over a browser and suite functions that are only said: a page it cannot measure, its cache, the pages it leaves alone; and when `earlier_probes.sh` runs it at all.
What the probes' Tabs do to a real page is in `sample-suite/tests/fixtures/a11-1173-walk-start.spec.ts`."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring                  # noqa: E402,F401

# A browser that opens nothing: a page's scroll position after the probes is what `after` says for its address, and an address it does not know cannot be opened.
DRIVE = """
const [tool, given] = process.argv.slice(2);
const { measure, snapshotsOf } = await import(tool);
const { pages, after, cacheDir, serve, version, code, kill } = JSON.parse(given);
const { writeFileSync } = await import("node:fs");
const opened = [];
const browser = { version: () => version, newContext: async (use) => {
  let at;
  return { close: async () => {}, newPage: async () => ({ waitForTimeout: async () => {}, evaluate: async () => after[at], goto: (address) => { at = address; opened.push([address, use.viewport ?? null]); } }) };
} };
const none = async () => {};
const suite = { newPage: (context) => context.newPage(), holdKeysFromThePage: none, asCaptured: none, scrollThrough: none, SETTLE_MS: 0, placeAfterProbes: (page) => page.evaluate(),
  openPage: async (page, address) => { if (kill) writeFileSync(kill, "oom 1\\noom_kill 1\\n"); if (!(address in after)) throw new Error("no page"); page.goto(address); return { page }; } };
const found = await measure(pages, { browser, suite, use: {}, code, cacheDir, snapshotOf: snapshotsOf(serve) }, 2);
console.log(JSON.stringify({ ...found, opened }));
"""


def page(port, **walk_start):
    return {'address': f'http://127.0.0.1:{port}/', 'viewport': {'width': 800, 'height': 600}, **({'walkStart': walk_start} if walk_start else {})}


class Measure(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.serve = os.path.join(self.root, 'serve.json')
        self.served({18100: 'aaa', 18101: 'bbb'})

    def served(self, pages):
        with open(self.serve, 'w') as f: json.dump({'pages': [{'port': port, 'served': digest} for port, digest in pages.items()]}, f)

    def measure(self, pages, after, version='160', code='c', env=None, kill=None):
        given = {'pages': pages, 'after': {p['address']: after[i] for i, p in enumerate(pages) if i in after}, 'cacheDir': os.path.join(self.root, 'cache'), 'serve': [self.serve, os.path.join(self.root, 'none.json')], 'version': version, 'code': code, 'kill': kill}
        done = subprocess.run(['node', '--input-type=module', '-e', DRIVE, '--', 'drive', os.path.join(HERE, 'earlier_probes.mjs'), json.dumps(given)], capture_output=True, text=True, timeout=60, env={**os.environ, **(env or {})})
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout.splitlines()[-1]), done.stderr

    def test_the_measured_place_is_written_beside_the_sweeps_and_other_pages_are_left_as_they_are(self):
        pages = [page(18100, scrollY=1409, earlierTabs=[8, 8]), page(18101, scrollY=50), page(18102)]
        found, _ = self.measure(pages, {0: 0, 1: 7, 2: 7})
        self.assertEqual(found['sample'], [{**pages[0], 'walkStart': {'scrollY': 0, 'earlierTabs': [8, 8], 'sweptTo': 1409}}, pages[1], pages[2]])
        self.assertEqual(found['tally'], {'pages': 1, 'moved': 1, 'cached': 0, 'failed': 0})
        self.assertEqual(found['opened'], [[pages[0]['address'], {'width': 800, 'height': 600}]])

    def test_a_page_that_cannot_be_measured_keeps_its_scroll_and_says_so_and_is_not_cached(self):
        pages = [page(18100, scrollY=1409, earlierTabs=[8])]
        found, said = self.measure(pages, {})
        self.assertEqual(found['sample'][0]['walkStart'], {'scrollY': 1409, 'earlierTabs': [8], 'earlierProbes': 'failed'})
        self.assertEqual(found['tally']['failed'], 1)
        self.assertIn('was not measured', said)
        again, _ = self.measure(found['sample'], {0: 3})
        self.assertEqual(again['sample'][0]['walkStart'], {'scrollY': 3, 'earlierTabs': [8], 'sweptTo': 1409})

    def test_a_failure_after_an_earlier_measurement_goes_back_to_the_sweeps(self):
        pages = [page(18100, scrollY=0, earlierTabs=[8], sweptTo=1409)]
        found, _ = self.measure(pages, {}, version='159')
        self.assertEqual(found['sample'][0]['walkStart'], {'scrollY': 1409, 'earlierTabs': [8], 'sweptTo': 1409, 'earlierProbes': 'failed'})

    def test_a_page_whose_tab_was_ended_at_the_memory_limit_is_noted_for_the_limit_as_its_own(self):
        notes = os.path.join(self.root, 'notes'); os.mkdir(notes)
        events = os.path.join(self.root, 'memory.events')
        with open(events, 'w') as f: f.write('oom 0\noom_kill 0\n')
        env = {'COPY_LIMIT_NOTES': notes, 'COPY_LIMIT_EVENTS': events}
        self.measure([page(18100, scrollY=1, earlierTabs=[8])], {}, env=env)
        self.assertEqual(os.listdir(notes), [], 'no process was ended')
        self.measure([page(18100, scrollY=1, earlierTabs=[8])], {}, env=env, kill=events)
        [name] = os.listdir(notes)
        with open(os.path.join(notes, name)) as f: note = json.load(f)
        self.assertEqual((note['from'], note['to'], note['over']), (0, 1, True))

    def test_a_second_reading_takes_the_answer_from_the_cache_and_starts_again_from_the_sweeps(self):
        pages = [page(18100, scrollY=1409, earlierTabs=[8])]
        first, _ = self.measure(pages, {0: 12})
        for given in (pages, first['sample']):
            found, _ = self.measure(given, {})
            self.assertEqual(found['sample'], first['sample'])
            self.assertEqual((found['tally']['cached'], found['opened']), (1, []))

    def test_anything_the_answer_depends_on_has_it_measured_again(self):
        pages = [page(18100, scrollY=1409, earlierTabs=[8])]
        self.measure(pages, {0: 12})
        others = {'sweeps': [page(18100, scrollY=1500, earlierTabs=[8])], 'tabs': [page(18100, scrollY=1409, earlierTabs=[7])],
                  'viewport': [{**pages[0], 'viewport': {'width': 801, 'height': 600}}]}
        for name, other in others.items():
            self.assertEqual(self.measure(other, {0: 5})[0]['tally']['cached'], 0, name)
        self.assertEqual(self.measure(pages, {0: 5}, version='159')[0]['tally']['cached'], 0, 'build')
        self.assertEqual(self.measure(pages, {0: 5}, code='d')[0]['tally']['cached'], 0, 'code')
        self.served({18100: 'ccc'})
        self.assertEqual(self.measure(pages, {0: 5})[0]['tally']['cached'], 0, 'snapshot')

    def test_a_page_no_serve_file_names_is_measured_each_time(self):
        pages = [page(19999, scrollY=1409, earlierTabs=[8])]
        self.measure(pages, {0: 12})
        self.assertEqual(self.measure(pages, {0: 13})[0]['sample'][0]['walkStart']['scrollY'], 13)


    def test_a_write_that_is_stopped_leaves_no_file_under_the_answer_s_name(self):
        """A11-1197: readings side by side share the cache. `ulimit -f 0` stops every write to a file."""
        pages = [page(18100, scrollY=1409, earlierTabs=[8])]
        given = {'pages': pages, 'after': {pages[0]['address']: 12}, 'cacheDir': os.path.join(self.root, 'cache'), 'serve': [self.serve], 'version': '160', 'code': 'c'}
        subprocess.run(['sh', '-c', 'ulimit -f 0; exec "$@"', 'sh', 'node', '--input-type=module', '-e', DRIVE, '--', 'drive', os.path.join(HERE, 'earlier_probes.mjs'), json.dumps(given)], capture_output=True, timeout=60)
        self.assertEqual([name for name in os.listdir(given['cacheDir']) if name.endswith('.json')], [])


class Shell(unittest.TestCase):
    """`earlier_probes.sh` with `copy_limit.sh` said: what it would run."""

    def run_it(self, pages, **env):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); root = d.name
        for name in ('earlier_probes.sh',):
            with open(os.path.join(HERE, name)) as f, open(os.path.join(root, name), 'w') as out: out.write(f.read())
        with open(os.path.join(root, 'copy_limit.sh'), 'w') as f: f.write('pwd; printf "%s\\n" "$@"; echo "log=${COPY_LIMIT_LOG:-none}"\n')
        project = os.path.join(root, 'project'); os.makedirs(project)
        with open(os.path.join(root, 'pages.json'), 'w') as f: json.dump(pages, f)
        done = subprocess.run(['sh', os.path.join(root, 'earlier_probes.sh'), project, 'pages.json', '/cache', '4', '/a/serve.json', '/b/serve.json'], cwd=root, capture_output=True, text=True, timeout=60, env={**{k: v for k, v in os.environ.items() if not k.startswith('FORESAY_COPY')}, 'COPY_LIMIT_LOG': '/a/copies.log', **env})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.splitlines(), os.path.realpath(root)

    def test_it_runs_the_tool_in_the_project_under_the_copy_s_limit(self):
        said, root = self.run_it({'sample': [page(18100, scrollY=1, earlierTabs=[8])]})
        self.assertEqual(said[0], os.path.join(root, 'project'))
        self.assertEqual(said[1:4], ['4', 'node', os.path.join(root, 'earlier_probes.mjs')])
        self.assertEqual(said[4:], [os.path.join(root, 'pages.json'), '/cache', '--concurrency', '4', '--serve', '/a/serve.json', '--serve', '/b/serve.json', 'log=none'])

    def test_it_opens_one_page_at_a_time_where_its_one_copy_waits_in_the_cluster_s_queue(self):
        pages = {'sample': [page(18100, scrollY=1, earlierTabs=[8])]}
        for env, workers in (({'FORESAY_COPY_IN': 'pod', 'FORESAY_COPY_QUEUE': 'default'}, '1'), ({'FORESAY_COPY_IN': 'pod'}, '4'), ({'FORESAY_COPY_QUEUE': 'default'}, '4')):
            with self.subTest(env=env):
                said, _ = self.run_it(pages, **env)
                self.assertEqual((said[1], said[said.index('--concurrency') + 1]), (workers, workers))

    def test_it_runs_nothing_where_no_page_has_earlier_tabs(self):
        self.assertEqual(self.run_it({'sample': [page(18100, scrollY=1)]})[0], [])


if __name__ == '__main__': unittest.main()
