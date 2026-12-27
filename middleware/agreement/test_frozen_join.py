"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

frozen_join.py on readings, fleet records and pages made up for the purpose (no third party's content): each thing that keeps a page out of a frozen set, and a page that joins. The pages themselves are read in a real Chromium
where this machine has one (CI has none, and skips that class)."""
import http.server, json, os, stat, subprocess, sys, threading, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frozen_join as fj
import frozen_pages as fp
import test_frozen_pages as fixtures

ADDRESS = 'http://capture-host:18100/'
LIVE = 'https://www.example.test/'


def reading(**over): return {'address': LIVE, 'dialogs': [], 'left': [], 'peakMb': 200, **over}


def dialog(**over): return {'kind': 'confirm', 'text': 'Please allow ads', 'atMs': 1300, 'during': 'load', 'tabStop': 0, 'focus': None, **over}


def record(ended=470, memory=(190, 210), address=ADDRESS, walk_ended_at=ADDRESS):
    marks = [{'event': 'rendererMemory', 'atMs': 1000 * k, 'largestMb': mb} for k, mb in enumerate(memory, 1)]
    marks += [{'event': 'focusEventLog', 'atMs': 400_000, 'collectTargetUrl': walk_ended_at}, {'event': 'browserClosed', 'atMs': 1000 * ended}]
    return {'status': 200, 'capture': {'url': address, 'structure': {'headings': ['A guide, heading, level 1']}, 'diagnostics': marks}}


def failed(fault, error, marks=()): return {'status': 500, 'capture': {'fault': fault, 'error': error, 'diagnostics': list(marks)}}


class LocalStage(unittest.TestCase):
    def test_a_dialog_on_load_is_refused_with_its_kind_text_and_time(self):
        self.assertEqual(fj.local_problem(reading(dialogs=[dialog()])), "opened a dialog: confirm 'Please allow ads' after 1.3 s, during the load")

    def test_a_dialog_on_a_tab_stop_is_refused_naming_the_stop(self):
        found = fj.local_problem(reading(dialogs=[dialog(kind='alert', text='Ajax error', atMs=7600, during='walk', tabStop=27, focus='input#search')]))
        self.assertEqual(found, "opened a dialog: alert 'Ajax error' after 7.6 s, at Tab stop 27, last focus input#search")

    def test_a_renderer_above_the_limit_is_refused_with_its_peak_and_one_at_the_limit_is_not(self):
        self.assertEqual(fj.local_problem(reading(peakMb=1201)), 'held 1201 MB in one renderer (limit 1200 MB)')
        self.assertIsNone(fj.local_problem(reading(peakMb=1200)))

    def test_a_copy_that_leaves_its_address_is_refused_with_where_it_went(self):
        self.assertEqual(fj.local_problem(reading(left=['https://live.test/'])), 'left its own address, for https://live.test/')

    def test_a_copy_that_was_not_read_is_refused_and_never_passed(self):
        self.assertEqual(fj.local_problem(None), 'was not loaded')
        self.assertEqual(fj.local_problem(reading(error='the load had not finished after 45 s')), 'could not be read: the load had not finished after 45 s')
        self.assertEqual(fj.local_problem(reading(peakMb=None)), 'its memory could not be read')

    def test_only_the_pages_the_fidelity_gate_kept_are_loaded_and_the_ones_it_dropped_stay_dropped(self):
        asked = []
        def read(pages): asked.extend(p['address'] for p in pages); return {'a': reading(), 'b': reading(peakMb=1600)}
        found = fj.local({'pages': [{'address': name, 'url': name} for name in 'abc']}, {'kept': ['a', 'b'], 'dropped': [{'address': 'c', 'reason': 'the title differs'}]}, read)
        self.assertEqual(asked, ['a', 'b'])
        self.assertEqual(found, {'kept': ['a'], 'dropped': [{'address': 'c', 'reason': 'the title differs'}, {'address': 'b', 'reason': 'held 1600 MB in one renderer (limit 1200 MB)'}]})


class FleetStage(fixtures.Base):
    def verdict(self, *records):
        for k, found in enumerate(records, 1): self.write(f'records/{fp.capture_fleet.file_name(ADDRESS, k)}', found)
        return fj.fleet(self.path('records'), {'sample': [{'address': ADDRESS}]})

    def refusal(self, *records):
        found = self.verdict(*records)
        self.assertEqual((found['kept'], [d['address'] for d in found['dropped']]), ([], [ADDRESS]))
        return found['dropped'][0]['reason']

    def test_a_page_with_two_whole_captures_joins(self):
        self.assertEqual(self.verdict(record(), record(ended=500, memory=(1500,))), {'kept': [ADDRESS], 'dropped': []})

    def test_a_dialog_record_is_refused_with_its_text_and_time(self):
        met = failed('page-js-dialog', 'page opened a JavaScript confirm dialog: Please allow ads', [{'event': 'jsDialog', 'atMs': 14_600}])
        self.assertEqual(self.refusal(record(), met), 'capture 2 opened a dialog: page opened a JavaScript confirm dialog: Please allow ads (after 14.6 s)')

    def test_a_hard_timeout_record_is_refused(self):
        self.assertIn('capture 1 did not finish inside the 520 s limit: capture exceeded', self.refusal(failed('hard-timeout', 'capture exceeded the hard timeout'), record()))

    def test_a_record_ended_for_its_memory_and_a_whole_one_above_the_limit_are_both_refused(self):
        self.assertIn('capture 1 passed the memory limit: renderer at 2133 MB', self.refusal(failed('renderer-over-limit', 'renderer at 2133 MB'), record()))
        self.assertEqual(self.refusal(record(memory=(200, 1501, 300)), record()), 'capture 1 held 1501 MB in one process (limit 1500 MB)')

    def test_a_capture_that_ended_past_500_s_is_refused(self):
        self.assertEqual(self.refusal(record(), record(ended=501)), 'capture 2 ended at 501 s, past 500 s of the 520 s limit')

    def test_a_page_that_left_its_address_is_refused_at_the_start_and_when_only_the_walk_shows_it(self):
        self.assertIn('capture 1 left its own address: the browser is showing', self.refusal(failed('wrong-page', 'the browser is showing "https://live.test/"'), record()))
        self.assertEqual(self.refusal(record(), record(walk_ended_at='https://live.test/offer')), 'capture 2 left its own address in the Tab walk, for https://live.test/offer')

    def test_a_walk_that_ended_on_the_pages_own_fragment_or_query_has_not_left_it(self):
        self.assertEqual(self.verdict(record(walk_ended_at=ADDRESS + '?tab=2#top'), record())['dropped'], [])

    def test_a_capture_that_cannot_show_its_dialogs_or_where_its_walk_ended_is_refused(self):
        unwatched = record(); unwatched['capture']['diagnostics'].insert(0, {'event': 'jsDialogWatchFailed', 'atMs': 5})
        self.assertEqual(self.refusal(unwatched, record()), 'capture 1 was not watched for dialogs: the worker could not attach')
        self.assertEqual(self.refusal(record(), record(walk_ended_at=None)), 'capture 2 does not say where its Tab walk ended')

    def test_a_page_with_one_record_or_none_is_refused_as_not_captured(self):
        self.assertEqual(self.refusal(record()), 'not captured: 1 of 2 captures are here')
        os.remove(self.path('records', fp.capture_fleet.file_name(ADDRESS, 1)))
        self.assertEqual(self.refusal(), 'not captured: 0 of 2 captures are here')

    def test_a_failure_of_another_kind_and_a_capture_with_no_reading_are_refused(self):
        self.assertIn('capture 1 was not captured: the box left the fleet', self.refusal(failed(None, 'the box left the fleet'), record()))
        self.assertIn('capture 1 was not captured: the worker answered 200 with no reading', self.refusal({'status': 200, 'capture': {}}, record()))
        self.assertIn('capture 1 holds no reading of its memory', self.refusal(record(memory=()), record()))


class Commands(fixtures.Base):
    """frozen_pages.sh's two hooks: `join` on records, and `gate` with a stand-in node that answers for the browser."""
    NODE = '''#!/usr/bin/env python3
import json, os, sys
tool, *args = sys.argv[1:]
pages = json.load(open(args[1] if tool.endswith('frozen_record.mjs') else args[0]))['pages']
if tool.endswith('frozen_record.mjs'): out, found = args[2], [{'address': p['address'], 'title': 'T', 'headings': 1, 'links': 1, 'dialogs': []} for p in pages]
else: out, found = args[1], [{'address': p['address'], 'dialogs': [], 'left': [], 'peakMb': 1600 if 'heavy' in p['address'] else 200} for p in pages]
json.dump({'pages': found}, open(out, 'w'))
'''

    def script(self, *args, path=''):
        env = {**os.environ, 'FROZEN_HOME': self.path('home'), 'DEV_LOOP_BUILDS': 'one=1', 'PATH': path + os.environ['PATH'], 'FROZEN_SERVICE': 'none.service', 'FROZEN_SERVICE_ENV': self.path('none.env')}
        return subprocess.run(['sh', os.path.join(HERE, 'frozen_pages.sh'), *args], capture_output=True, text=True, env=env, timeout=120)

    def test_join_exits_1_naming_each_refused_page_and_0_when_every_page_may_join(self):
        pages = self.write('pages.json', {'sample': [{'address': ADDRESS}]})
        for k, found in enumerate((record(), record(ended=510)), 1): self.write(f'home/records/{fp.capture_fleet.file_name(ADDRESS, k)}', found)
        done = self.script('join', pages)
        self.assertEqual((done.returncode, done.stdout.splitlines()[0]), (1, f'refused {ADDRESS}: capture 2 ended at 510 s, past 500 s of the 520 s limit'))
        self.write(f'home/records/{fp.capture_fleet.file_name(ADDRESS, 2)}', record())
        self.assertEqual(self.script('join', pages).returncode, 0)

    def test_gate_leaves_a_page_the_join_check_refuses_out_of_the_pages_file(self):
        names = ('https://light.test/', 'https://heavy.test/')
        self.write('home/hars/census.json', {'pages': [{'address': name, 'title': 'T', 'headings': 1, 'links': 1} for name in names]})
        self.write('home/serve.json', {'bind': '192.0.2.1', 'pages': [{'address': name, 'port': 18400 + i, 'path': '/', 'url': name} for i, name in enumerate(names)]})
        with open(self.path('home/serve.pid'), 'w') as f: f.write(str(os.getpid()))
        os.makedirs(self.path('home/projects/one/node_modules/@playwright')); os.makedirs(self.path('bin'))
        with open(self.path('bin/node'), 'w') as f: f.write(self.NODE)
        os.chmod(self.path('bin/node'), stat.S_IRWXU)
        done = self.script('gate', self.write('dev.json', {'sample': [{'address': name, 'url': name} for name in names]}), self.path('out.json'), path=self.path('bin') + os.pathsep)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('refused https://heavy.test/: held 1600 MB in one renderer', done.stdout)
        self.assertEqual([p['live'] for p in fp.load(self.path('out.json'))['sample']], ['https://light.test/'])


@unittest.skipUnless(fixtures.NODE, 'no node on this machine')
class BrowserThatFails(fixtures.Base):
    def test_a_browser_that_does_not_start_is_its_own_pages_error_and_every_page_is_answered(self):
        self.write('node_modules/@playwright/test/package.json', {'main': 'index.js'})
        with open(self.path('node_modules/@playwright/test/index.js'), 'w') as f: f.write('exports.chromium = { launch: async () => { throw new Error("no browser started"); } };')
        pages = self.write('pages.json', {'pages': [{'address': name, 'url': 'http://127.0.0.1:9/'} for name in 'ab']})
        subprocess.run([fixtures.NODE, os.path.join(HERE, 'frozen_join.mjs'), pages, self.path('out.json'), '--memory-limit', '1500'], cwd=self.root, check=True, timeout=60)
        found = fp.load(self.path('out.json'))['pages']
        self.assertEqual([(p['address'], fj.local_problem(p)) for p in found], [(name, 'could not be read: no browser started') for name in 'ab'])


@unittest.skipUnless(fixtures.NODE, 'no node on this machine')
class PagesAtOnce(fixtures.Base):
    """A11-1052: how many pages the checks run at once, and what a stopped run keeps."""
    def node(self, program):
        done = subprocess.run([fixtures.NODE, '--input-type=module', '-e', program, *('file://' + os.path.join(HERE, name) for name in ('frozen_join.mjs', 'page_answers.mjs'))], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_eight_pages_run_at_once_and_fewer_where_memory_is_short(self):
        found = self.node('const { pagesAtOnce } = await import(process.argv[2]); console.log(JSON.stringify([64, 12, 4, 0].map((gib) => pagesAtOnce(gib * 1024 ** 3))));')
        self.assertEqual(found, [8, 8, 2, 1])

    def test_a_stopped_run_goes_on_and_a_walk_that_had_not_ended_is_read_once_more_alone(self):
        found = self.node('''const { readPages } = await import(process.argv[1]);
            const asked = [];
            const late = { error: "the walk had not ended after 120 s (90 of 150 Tab stops)" };
            const answers = { "u/slow": [late, { peakMb: 200 }], "u/stuck": [late, late], "u/new": [{ peakMb: 100 }] };
            const saved = { done: { address: "done", url: "u/done", peakMb: 50 } };
            let kept = 0;
            const pages = ["done", "slow", "stuck", "new"].map((name) => ({ address: name, url: `u/${name}` }));
            const found = await readPages(pages, saved, { read: async (url) => { asked.push(url); return answers[url].shift(); }, keep: () => { kept += 1; } }, 2);
            console.log(JSON.stringify({ asked, kept, found }));''')
        self.assertEqual(found['asked'], ['u/slow', 'u/stuck', 'u/new', 'u/slow', 'u/stuck'])
        self.assertEqual(found['kept'], 5)
        self.assertEqual([(p['address'], p.get('peakMb'), 'error' in p) for p in found['found']], [('done', 50, False), ('slow', 200, False), ('stuck', None, True), ('new', 100, False)])

    def test_a_stopped_runs_errors_are_read_again_and_a_dialog_is_never_read_away(self):
        found = self.node('''const { readPages } = await import(process.argv[1]);
            const asked = [];
            const seen = { kind: "alert" };
            const saved = { cut: { address: "cut", url: "u/cut", dialogs: [], left: [], error: "the load failed: closed" },
                            spoke: { address: "spoke", url: "u/spoke", dialogs: [seen], left: [], error: "the walk had not ended after 120 s" } };
            const pages = ["cut", "spoke", "late"].map((name) => ({ address: name, url: `u/${name}` }));
            const read = async (url) => { asked.push(url); return url === "u/late" ? { dialogs: [seen], left: [], error: "the walk had not ended after 120 s" } : { dialogs: [], left: [] }; };
            const found = await readPages(pages, saved, { read, keep: () => {} }, 1);
            console.log(JSON.stringify({ asked, dialogs: found.map((r) => r.dialogs.length) }));''')
        self.assertEqual(found, {'asked': ['u/cut', 'u/late'], 'dialogs': [0, 1, 1]})

    def test_answers_older_than_the_file_that_named_the_pages_are_not_used(self):
        answers, source = self.write('answers.json', {'a': 1}), self.write('pages.json', {})
        program = f'const {{ savedAnswers }} = await import(process.argv[2]); console.log(JSON.stringify(savedAnswers({json.dumps(answers)}, {json.dumps(source)})));'
        os.utime(source, (1, 1))
        self.assertEqual(self.node(program), {'a': 1})
        os.utime(answers, (0, 0))
        self.assertEqual(self.node(program), {})


@unittest.skipUnless(fixtures.NODE and fixtures.playwright_project(), 'no project with @playwright/test on this machine (FROZEN_PROJECT names one)')
class InABrowser(fixtures.Base):
    """frozen_join.mjs in a real Chromium, on pages that each do one thing the fleet loses a capture on."""
    PAGES = {
        'quiet': '<h1>Hi</h1><a href="/x">x</a><input>',
        'onload': '<script>confirm("Please allow ads")</script>',
        'tab-stop': '<a href="/x">x</a><input id="search" onfocus="alert(\'Ajax error\')">',
        'unsaved': '<input id="t"><script>addEventListener("beforeunload", (e) => { if (t.value) e.preventDefault(); })</script>',
        'any-key': '<button onkeydown="location = \'https://live.test/offer\'">Subscribe</button><a href="/x">x</a>',
        'blank': '<a href="/x" onfocus="location = \'about:blank\'">x</a>',
        'second-field': '<input><input oninput="alert(\'typed\')">',
        'hangs': '<a href="/x" onfocus="for (;;);">x</a>',
        'popup': '<button onkeydown="open(\'https://live.test/offer\')">Offer</button><a href="/x">x</a>',
        'own-state': '<div style="height: 3000px">long</div><script>addEventListener("scroll", () => history.replaceState(null, "", scrollY ? "/article-2" : "/own-state"))</script>',
        'own-server': '<script>setTimeout(() => { location = "/quiet"; }, 300)</script>',
    }
    PROGRAM = '''const { readCopy } = await import(process.argv[1]);
        const { createRequire } = await import("node:module");
        const { chromium } = createRequire(process.cwd() + "/")("@playwright/test");
        const times = { watchMs: 5000, longestMs: 12000, afterReloadMs: 1500, settleMs: 300, tabMs: 20, sampleMs: 100 };
        const browser = await chromium.launch();
        const found = await Promise.all(process.argv.slice(3).map(async (name) => [name, await readCopy(browser, process.argv[2] + name, 1500, times)]));
        await browser.close();
        console.log(JSON.stringify(Object.fromEntries(found)));'''

    def test_each_page_is_refused_for_what_it_does_and_the_harmless_ones_join(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(handler):
                body = self.PAGES.get(handler.path[1:])
                handler.send_response(200 if body else 404); handler.send_header('Content-Type', 'text/html'); handler.end_headers()
                handler.wfile.write(('<!doctype html><title>T</title>' + (body or '')).encode())
            def log_message(handler, *_): pass
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        done = subprocess.run([fixtures.NODE, '--input-type=module', '-e', self.PROGRAM, 'file://' + os.path.join(HERE, 'frozen_join.mjs'), f'http://127.0.0.1:{server.server_address[1]}/', *self.PAGES],
                              capture_output=True, text=True, cwd=fixtures.playwright_project(), timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        found = {name: fj.local_problem(seen) for name, seen in json.loads(done.stdout).items()}
        for harmless in ('quiet', 'popup', 'own-state'): self.assertIsNone(found[harmless], harmless)
        self.assertRegex(found['onload'], r"^opened a dialog: confirm 'Please allow ads' after [\d.]+ s, during the load$")
        self.assertRegex(found['tab-stop'], r"^opened a dialog: alert 'Ajax error' after [\d.]+ s, at Tab stop 2")
        self.assertRegex(found['unsaved'], r'^opened a dialog: beforeunload .* during the reload$')
        self.assertEqual(found['any-key'], 'left its own address, for https://live.test/offer')
        self.assertEqual(found['blank'], 'left its own address, for about:blank')
        self.assertRegex(found['second-field'], r"^opened a dialog: alert 'typed' after [\d.]+ s, at Tab stop 2")
        self.assertRegex(found['hangs'], r'^could not be read: the walk had not ended after 12 s \(1 of 150 Tab stops\)$')
        self.assertRegex(found['own-server'], r'^left its own address, for http://127\.0\.0\.1:\d+/quiet$')


if __name__ == '__main__': unittest.main()
