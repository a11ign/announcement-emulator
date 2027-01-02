"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

frozen_pages.py on a HAR, a fleet job and censuses made up for the purpose (no third party's content): a page served the same twice, and what the two sides are made from."""
import functools
import contextlib, glob, hashlib, io, json, os, re, resource, shutil, signal, socket, struct, subprocess, sys, tarfile, tempfile, threading, unittest, urllib.error, urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import frozen_pages as fp
import held_ports

TOOL = os.path.join(HERE, 'frozen_pages.py')
NODE = shutil.which('node')
PAGE = 'https://www.example.test/guide?lang=en'
BOX_HOST = '192.168.50.7'
# the served bytes, not a redirect or a cached copy, are what both sides read
PNG = b'\x89PNG\r\n\x1a\n\x00\xff'

HTML = '''<!doctype html><html lang="en"><head>
<meta http-equiv="Content-Security-Policy" content="default-src https://www.example.test">
<title>A guide</title>
<link rel="stylesheet" href="https://cdn.example.test/site.css" integrity="sha384-abc" crossorigin="anonymous">
</head><body>
<a href="https://www.example.test">Home</a>
<a href="https://www.example.test/next">Next</a>
<img src="//cdn.example.test/logo.png" alt="Logo">
<a href="https://elsewhere.test/away">Away</a>
<script>var api = "https:\\/\\/api.example.test\\/v1"; var lookalike = "https://cdn.example.test.evil.test/x";</script>
</body></html>'''


def entry(url, status=200, mime='text/html', body='', method='GET', headers=(), redirect='', base64=False):
    content = {'mimeType': mime, 'text': body, **({'encoding': 'base64'} if base64 else {})}
    return {'request': {'method': method, 'url': url}, 'response': {'status': status, 'redirectURL': redirect, 'content': content,
                                                                     'headers': [{'name': 'Content-Type', 'value': mime}, *({'name': k, 'value': v} for k, v in headers)]}}


RECORDED = '2026-12-15T22:02:29.774Z'


def har(started=RECORDED):
    import base64 as b64
    return {'log': {**({'pages': [{'startedDateTime': started}]} if started else {}), 'entries': [
        entry(PAGE, 301, redirect='https://www.example.test/guide/?lang=en'),
        entry('https://www.example.test/guide/?lang=en', body=HTML, headers=[('Set-Cookie', 'id=1'), ('Cache-Control', 'max-age=3600'), ('Content-Security-Policy', "default-src 'none'")]),
        entry('https://cdn.example.test/site.css', mime='text/css', body='body { background: url(https://cdn.example.test/bg.png) }'),
        entry('https://cdn.example.test/logo.png', mime='image/png', body=b64.b64encode(PNG).decode(), base64=True),
        entry('https://api.example.test/v1', 302, redirect='/v2', mime='application/json'),
        entry('https://api.example.test/v2', mime='application/json', body='{"home": "https://www.example.test/next"}'),
        entry('https://api.example.test/search', method='POST', mime='application/json', body='[1]'),
        entry('https://cdn.example.test/gone', 302, redirect='https://cdn.example.test/never-recorded', mime='text/plain'),
        entry('https://cdn.example.test/failed', -1, mime='x-unknown'),
        entry('https://consent.trustarc.com/recorded.js', mime='text/javascript', body='banner()'),
        entry('https://cmp.osano.com/recorded.js', mime='text/javascript', body='banner()'),
        entry('https://player.anyclip.com/recorded.js', mime='text/javascript', body='player()'),
    ]}}


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name

    def path(self, *parts): return os.path.join(self.root, *parts)

    def write(self, relative, value):
        fp.write_json(self.path(relative), value); return self.path(relative)

    def built(self):
        out = self.path('snapshots', 'page-000')
        fp.build(self.write('page-000.har', har()), out, PAGE)
        return out, fp.load(os.path.join(out, 'index.json'))

    def body(self, out, index, key):
        with open(os.path.join(out, index['entries'][key]['file']), 'rb') as f: return f.read().decode('utf-8', 'replace')


class Build(Base):
    def test_the_pages_own_origin_is_served_at_the_root_and_another_hosts_under_its_name(self):
        out, index = self.built()
        html = self.body(out, index, 'GET https://www.example.test/guide/?lang=en')
        self.assertIn('<a href="/">Home</a>', html)
        self.assertIn('<a href="/next">Next</a>', html)
        self.assertIn('src="/__o/cdn.example.test/logo.png"', html)
        self.assertIn('href="/__o/cdn.example.test/site.css"', html)
        self.assertIn(r'"\/__o\/api.example.test\/v1"', html)
        self.assertIn('https://elsewhere.test/away', html)      # a host the recording does not hold is not ours to serve
        self.assertIn('https://cdn.example.test.evil.test/x', html)      # nor is one that only begins like one it holds
        self.assertEqual(self.body(out, index, 'GET https://cdn.example.test/site.css'), 'body { background: url(/__o/cdn.example.test/bg.png) }')
        self.assertEqual(self.body(out, index, 'GET https://api.example.test/v2'), '{"home": "/next"}')

    def test_the_shim_is_first_in_the_head_and_what_would_refuse_the_rewritten_files_is_gone(self):
        out, index = self.built()
        html = self.body(out, index, 'GET https://www.example.test/guide/?lang=en')
        self.assertIn('<head><script>(function(){var H=', html)
        self.assertNotIn('Content-Security-Policy', html)
        self.assertNotIn('integrity', html)
        self.assertEqual(index['entries']['GET https://cdn.example.test/logo.png']['contentType'], 'image/png')

    def test_a_redirect_is_resolved_to_its_final_answer_and_one_with_no_recorded_end_is_left_out(self):
        out, index = self.built()
        entries = index['entries']
        self.assertEqual(index['path'], '/guide/?lang=en')
        self.assertEqual(entries[f'GET {PAGE}']['file'], entries['GET https://www.example.test/guide/?lang=en']['file'])
        self.assertEqual(entries['GET https://api.example.test/v1']['file'], entries['GET https://api.example.test/v2']['file'])
        self.assertEqual({e['status'] for e in entries.values()}, {200})
        self.assertNotIn('GET https://cdn.example.test/gone', entries)
        self.assertNotIn('GET https://cdn.example.test/failed', entries)

    def test_the_clock_is_the_time_the_har_was_recorded_and_clock_overrides_it(self):
        _, index = self.built()
        self.assertEqual(index['clock'], RECORDED)
        out = self.path('overridden')
        fp.build(self.path('page-000.har'), out, PAGE, '2026-12-17T10:00:00+02:00')
        self.assertEqual(fp.load(os.path.join(out, 'index.json'))['clock'], '2026-12-17T08:00:00.000Z')

    def test_a_har_with_no_time_has_no_clock_unless_one_is_given(self):
        har_path = self.write('untimed.har', har(started=None))
        fp.build(har_path, self.path('plain'), PAGE)
        self.assertNotIn('clock', fp.load(self.path('plain', 'index.json')))
        fp.build(har_path, self.path('given'), PAGE, '2026-12-17T08:17:54.865Z')
        self.assertEqual(fp.load(self.path('given', 'index.json'))['clock'], '2026-12-17T08:17:54.865Z')

    def test_build_all_passes_the_clock_on_and_refuses_one_it_cannot_read_before_building(self):
        self.write('hars/page-000.har', har())
        self.write('hars/census.json', {'pages': [{'address': PAGE, 'har': 'page-000.har'}]})
        fp.build_all(self.path('hars'), self.path('snapshots'), '2026-12-17T08:17:54.865Z')
        self.assertEqual(fp.load(self.path('snapshots', 'page-000', 'index.json'))['clock'], '2026-12-17T08:17:54.865Z')
        with self.assertRaisesRegex(ValueError, 'last tuesday'): fp.build_all(self.path('hars'), self.path('refused'), 'last tuesday')
        self.assertFalse(os.path.exists(self.path('refused')))

    def test_a_page_with_no_html_answer_has_no_snapshot(self):
        with self.assertRaisesRegex(ValueError, 'no HTML answer'):
            fp.build(self.write('broken.har', {'log': {'entries': [entry(PAGE, -1)]}}), self.path('nothing'))

    def test_build_all_names_each_page_it_could_not_save(self):
        self.write('hars/page-000.har', har())
        self.write('hars/census.json', {'pages': [{'address': PAGE, 'har': 'page-000.har'}, {'address': 'https://down.test/', 'har': 'page-001.har', 'error': 'the page answered 403'}]})
        self.assertEqual(fp.build_all(self.path('hars'), self.path('snapshots')), [('https://down.test/', 'the page answered 403')])
        self.assertEqual(fp.snapshot_dirs(self.path('snapshots')), [self.path('snapshots', 'page-000')])


class SetClock(Base):
    def snapshots(self):
        self.built()
        fp.build(self.path('page-000.har'), self.path('snapshots', 'page-001'), PAGE, '2026-12-01T00:00:00Z')
        return self.path('snapshots')

    def hashes(self):
        found = {}
        for f in sorted(glob.glob(self.path('snapshots', '*', '*'))):
            if f.endswith('index.json'): continue
            with open(f, 'rb') as body: found[f] = hashlib.sha256(body.read()).hexdigest()
        return found

    def test_every_snapshot_gets_the_instant_and_no_body_file_changes(self):
        root, before = self.snapshots(), self.hashes()
        self.assertTrue(before)
        self.assertEqual(fp.set_clock(root, '2026-12-17T08:17:54.865Z'), 2)
        for name in ('page-000', 'page-001'): self.assertEqual(fp.load(self.path('snapshots', name, 'index.json'))['clock'], '2026-12-17T08:17:54.865Z')
        self.assertEqual(self.hashes(), before)
        self.assertEqual(glob.glob(self.path('snapshots', '*', '*.tmp')), [])      # each index was written aside and moved into place

    def test_every_snapshot_gets_the_timers_mode_and_no_body_file_changes_and_the_clock_stays(self):
        root, before = self.snapshots(), self.hashes()
        clock = fp.load(self.path('snapshots', 'page-000', 'index.json'))['clock']
        self.assertEqual(fp.set_timers(root, 'frozen'), 2)
        for name in ('page-000', 'page-001'): self.assertEqual(fp.load(self.path('snapshots', name, 'index.json'))['timers'], 'frozen')
        self.assertEqual(fp.load(self.path('snapshots', 'page-000', 'index.json'))['clock'], clock)
        self.assertEqual(self.hashes(), before)
        self.assertEqual(fp.set_timers(root, 'live'), 2)
        self.assertEqual(fp.load(self.path('snapshots', 'page-001', 'index.json'))['timers'], 'live')
        self.assertEqual(glob.glob(self.path('snapshots', '*', '*.tmp')), [])

    def test_the_timers_command_prints_how_many_it_set_and_a_mode_it_does_not_know_fails_naming_it_and_changes_nothing(self):
        root = self.snapshots()
        done = subprocess.run([sys.executable, TOOL, 'set-timers', root, 'frozen'], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, '2 snapshots set'))
        index = fp.load(self.path('snapshots', 'page-000', 'index.json'))
        refused = subprocess.run([sys.executable, TOOL, 'set-timers', root, 'slow'], capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("'slow'", refused.stderr)
        self.assertEqual(fp.load(self.path('snapshots', 'page-000', 'index.json')), index)

    def test_the_command_prints_how_many_it_set_and_an_unreadable_instant_fails_naming_it_and_changes_nothing(self):
        root = self.snapshots()
        done = subprocess.run([sys.executable, TOOL, 'set-clock', root, '2026-12-17T08:17:54Z'], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, '2 snapshots set'))
        index = fp.load(self.path('snapshots', 'page-000', 'index.json'))
        refused = subprocess.run([sys.executable, TOOL, 'set-clock', root, 'the 17th'], capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("'the 17th'", refused.stderr)
        self.assertEqual(fp.load(self.path('snapshots', 'page-000', 'index.json')), index)


class SetClockFromRecords(Base):
    OTHER = 'https://www.example.test/other'

    def home(self, records):
        """Two snapshots (PAGE on port 18400, OTHER on 18401), a serve.json, and a records folder of {name: capturedAt}."""
        fp.build(self.write('page-000.har', har()), self.path('snapshots', 'page-000'), PAGE)
        fp.build(self.path('page-000.har'), self.path('snapshots', 'page-001'), self.OTHER)
        serve = self.write('serve.json', {'pages': [{'address': PAGE, 'port': 18400}, {'address': self.OTHER, 'port': 18401}]})
        for name, captured_at in records.items(): self.write(f'records/{name}', {'capturedAt': captured_at, 'status': 'ok'})
        return self.path('snapshots'), serve, self.path('records')

    def clock(self, name): return fp.load(self.path('snapshots', name, 'index.json')).get('clock')

    def test_each_snapshot_gets_the_earliest_capturedAt_of_its_own_pages_records(self):
        root, serve, records = self.home({
            'capture-host-18400-aaaa.f1.json': '2026-12-19T19:30:10.500Z', 'capture-host-18400-aaaa.f2.json': '2026-12-19T19:28:20.737Z',
            'capture-host-18401-bbbb.f1.json': '2026-12-19T19:40:00Z', 'capture-host-18401-bbbb.f2.json': '2026-12-19T19:45:00Z',
            'capture-host-184010-cccc.f1.json': '2026-12-19T10:00:00Z'})       # another port that starts the same: not page 18401's
        self.assertEqual(fp.set_clock_from_records(root, serve, records), (2, []))
        self.assertEqual((self.clock('page-000'), self.clock('page-001')), ('2026-12-19T19:28:20.737Z', '2026-12-19T19:40:00.000Z'))

    def test_a_page_with_no_record_is_named_and_left_alone_and_no_body_file_or_other_key_changes(self):
        root, serve, records = self.home({'capture-host-18400-aaaa.f1.json': '2026-12-19T19:28:20.737Z'})
        before, first = (fp.load(self.path('snapshots', n, 'index.json')) for n in ('page-001', 'page-000'))
        bodies = sorted(f for f in glob.glob(self.path('snapshots', 'page-000', '*')) if not f.endswith('index.json'))
        sizes = [os.path.getsize(f) for f in bodies]
        self.assertEqual(fp.set_clock_from_records(root, serve, records), (1, [self.OTHER]))
        self.assertEqual(fp.load(self.path('snapshots', 'page-001', 'index.json')), before)
        self.assertEqual({k: v for k, v in fp.load(self.path('snapshots', 'page-000', 'index.json')).items() if k != 'clock'}, {k: v for k, v in first.items() if k != 'clock'})
        self.assertEqual([os.path.getsize(f) for f in bodies], sizes)
        self.assertEqual(glob.glob(self.path('snapshots', '*', '*.tmp')), [])

    def test_a_bad_capturedAt_fails_naming_the_file_and_changes_nothing(self):
        root, serve, records = self.home({'capture-host-18400-aaaa.f1.json': '2026-12-19T19:28:20.737Z', 'capture-host-18401-bbbb.f1.json': 'yesterday'})
        before = [fp.load(self.path('snapshots', n, 'index.json')) for n in ('page-000', 'page-001')]
        refused = subprocess.run([sys.executable, TOOL, 'set-clock-from-records', root, serve, records], capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn('capture-host-18401-bbbb.f1.json', refused.stderr)
        self.assertEqual([fp.load(self.path('snapshots', n, 'index.json')) for n in ('page-000', 'page-001')], before)

    def test_the_command_prints_the_unrecorded_pages_then_how_many_it_set(self):
        root, serve, records = self.home({'capture-host-18400-aaaa.f1.json': '2026-12-19T19:28:20.737Z'})
        done = subprocess.run([sys.executable, TOOL, 'set-clock-from-records', root, serve, records], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.splitlines()), (0, [f'no record of {self.OTHER}: its clock is left as it was', '1 snapshots set']))


class Rewriting(unittest.TestCase):
    def rewrite(self, text): return fp.rewrite_references(text, {'own.test'}, {'cdn.test'})

    def test_only_where_a_value_begins_so_that_a_scripts_comment_stays_a_comment(self):
        left = 'x();//cdn.test/lib.js\n  // see https://own.test/a\n<p>Visit https://own.test today</p>'
        self.assertEqual(self.rewrite(left), left)
        self.assertEqual(self.rewrite('srcset="//cdn.test/a 1x, //cdn.test/b 2x" url(//cdn.test/c) data-x="&quot;https://cdn.test/d&quot;"'),
                         'srcset="/__o/cdn.test/a 1x, /__o/cdn.test/b 2x" url(/__o/cdn.test/c) data-x="&quot;/__o/cdn.test/d&quot;"')

    def test_an_own_origin_with_nothing_after_it(self):
        self.assertEqual(self.rewrite('base="https://own.test"'), 'base="/"')                       # an attribute's whole value
        self.assertEqual(self.rewrite('fetch("https://own.test" + path)'), 'fetch("" + path)')      # a script's prefix
        self.assertEqual(self.rewrite('"https://own.test?q=1"'), '"/?q=1"')
        self.assertEqual(self.rewrite('"https://own.test//a"'), '"/.//a"')

    def test_an_escaped_own_origin_that_nothing_follows_is_left_so_that_a_pattern_is_not_made_a_comment(self):
        self.assertEqual(self.rewrite(r'"https:\/\/own.test"'), r'"https:\/\/own.test"')
        self.assertEqual(self.rewrite(r'"https:\/\/own.test\/a"'), r'"\/a"')

    def test_a_default_port_is_the_same_origin_and_another_port_is_not(self):
        self.assertEqual(self.rewrite('"https://cdn.test:443/a" "https://cdn.test:8443/a"'), '"/__o/cdn.test/a" "https://cdn.test:8443/a"')


@unittest.skipUnless(NODE, 'node is not on this host')
class Shim(unittest.TestCase):
    def run_shim(self):
        script = fp.shim({'own.test'}, {'cdn.test'}).removeprefix('<script>').removesuffix('</script>')
        program = '''const vm = require("vm"); const asked = [];
        class XHR { open(m, u) { asked.push(u); } }
        const context = { fetch: (i) => asked.push(typeof i === "string" ? i : i.url), XMLHttpRequest: XHR, URL, Request, location: new URL("http://capture-host:18100/p"), JSON };
        context.window = context;      // as in a browser, the global is the window
        vm.createContext(context); vm.runInContext(process.argv[1], context);
        for (const u of ["https://own.test/a?b=1", "https://cdn.test/c", "https://other.test/d", "e", "https:/__o/cdn.test/f"]) { context.fetch(u); new XHR().open("GET", u); }
        const urls = vm.runInContext(`[new URL("").href, new URL("/__o/cdn.test/x").href, new URL("y", "").href, new URL("https://other.test/z").href, (() => { try { return new URL("relative").href; } catch { return "refused"; } })(), new URL("/a") instanceof URL, typeof URL.createObjectURL]`, context);
        console.log(JSON.stringify({ asked, urls, random: vm.runInContext("[Math.random(), Math.random(), Math.random()]", context) }));'''
        return json.loads(subprocess.run([NODE, '-e', program, script], capture_output=True, text=True, check=True).stdout)

    def test_fetch_and_xhr_are_rewritten_as_the_served_text_is_and_random_is_the_same_each_load(self):
        first, second = self.run_shim(), self.run_shim()
        expected = ['/a?b=1', '/__o/cdn.test/c', 'https://other.test/d', 'e', '/__o/cdn.test/f']
        self.assertEqual(first['asked'], [u for u in expected for _ in range(2)])
        self.assertEqual(first['random'], second['random'])
        self.assertEqual(len(set(first['random'])), 3)

    def test_new_url_takes_what_the_rewriting_left_with_no_origin_and_still_refuses_a_relative_path(self):
        self.assertEqual(self.run_shim()['urls'], ['http://capture-host:18100/', 'http://capture-host:18100/__o/cdn.test/x', 'http://capture-host:18100/y', 'https://other.test/z', 'refused', True, 'function'])


CLOCK = '2026-12-17T08:17:54.865Z'
DAY_BEFORE, LATER = '2026-12-16T12:00:00Z', '2026-12-20T12:00:00Z'


@unittest.skipUnless(NODE, 'node is not on this host')
class ClockScript(unittest.TestCase):
    def run_clock(self, real_now):
        """What a page sees where the browser's own clock reads `real_now`, at load and 1500 ms on."""
        script = fp.clock_script(CLOCK).removeprefix('<script>').removesuffix('</script>')
        program = '''const vm = require("vm"); const context = { JSON }; context.globalThis = context; vm.createContext(context);
        vm.runInContext(`var real = Date.parse(${JSON.stringify(process.argv[2])}); var NativeDate = Date; Date.now = () => real;`, context);
        vm.runInContext(process.argv[1], context);
        const read = (code) => vm.runInContext(code, context);
        const sample = () => read(`[new Date().toISOString(), Date.now()]`);
        const first = sample(); read("real += 1500"); const later = sample();
        console.log(JSON.stringify({ first, later, epoch: read("new Date(0).getTime()"), utc: read("Date.UTC(2020,0,1)"), parsed: read("Date.parse('2020-01-01T00:00:00Z')"),
          given: read("new Date(2020, 5, 17).getFullYear()"), instance: read("new Date() instanceof Date"), nativeInstance: read("new NativeDate() instanceof Date"),
          called: read("typeof Date()"), calledAt: read("Date().slice(0, 15)"), parts: read("new Date(2020, 0).getMonth()"), length: read("Date.length"), name: read("Date.name"), proto: read("Date.prototype === NativeDate.prototype"), ctor: read("new Date().constructor === Date && Date.prototype.constructor === Date"), keys: read("Object.keys(Date)"), own: read("['UTC','parse','now'].every(k => Date.hasOwnProperty(k)) && !Date.hasOwnProperty('caller')") }));'''
        return json.loads(subprocess.run([NODE, '-e', program, script, real_now], capture_output=True, text=True, check=True).stdout)

    def test_the_clock_starts_at_its_instant_whatever_day_the_page_is_read_and_keeps_running(self):
        for day in (DAY_BEFORE, LATER):
            found = self.run_clock(day)
            self.assertEqual(found['first'][0], CLOCK, day)
            self.assertEqual(found['first'][1], 1797495474865, day)
            self.assertEqual(found['later'][1] - found['first'][1], 1500, day)
            self.assertEqual(found['later'][0], '2026-12-17T08:17:56.365Z', day)
        self.assertEqual(self.run_clock(DAY_BEFORE)['first'], self.run_clock(LATER)['first'])

    def test_a_date_given_arguments_and_the_statics_are_the_browsers_own_and_the_type_is_kept(self):
        found = self.run_clock(LATER)
        self.assertEqual((found['epoch'], found['utc'], found['parsed']), (0, 1577836800000, 1577836800000))
        self.assertEqual((found['given'], found['parts']), (2020, 0))
        self.assertTrue(found['instance'])
        self.assertTrue(found['nativeInstance'])
        self.assertTrue(found['proto'])
        self.assertEqual((found['length'], found['name']), (7, 'Date'))
        self.assertTrue(found['ctor'])      # d.constructor is the page's Date
        self.assertEqual(found['keys'], [])      # as natively: no enumerable property
        self.assertTrue(found['own'])

    def test_date_called_without_new_is_the_clocks_string(self):
        found = self.run_clock(LATER)
        self.assertEqual(found['called'], 'string')
        self.assertEqual(found['calledAt'], 'Thu Dec 17 2026')      # the host's zone is UTC; 17 December holds from UTC-8 to UTC+14


@unittest.skipUnless(NODE, 'node is not on this host')
class TimersScript(unittest.TestCase):
    def run_timers(self):
        """The script run beside a fake event loop: which callbacks run by 5 s of fake time, and whether a cleared long timer's id clears."""
        script = fp.timers_script().removeprefix('<script>').removesuffix('</script>')
        program = '''const vm = require("vm"); const context = { JSON, Number }; context.window = context; vm.createContext(context);
        vm.runInContext(`var now = 0, queue = [], next = 1, ran = [];
          function delay(d) { d = +d || 0; d = isFinite(d) ? d | 0 : 0; return d < 0 ? 0 : d }      // a browser's: 32 bits, so a longer one wraps
          function add(f, d, every, rest) { var id = next++; d = delay(d); queue.push({ id, f, rest, at: now + d, every: every ? d : 0 }); return id }
          window.setTimeout = function (f, d) { return add(f, d, false, [].slice.call(arguments, 2)) }; window.setInterval = function (f, d) { return add(f, d, true, [].slice.call(arguments, 2)) };
          window.clearTimeout = window.clearInterval = function (id) { queue = queue.filter(function (t) { return t.id !== id }) };
          function advance(ms) { var end = now + ms; for (;;) { queue.sort(function (a, b) { return a.at - b.at }); var t = queue[0]; if (!t || t.at > end) break;
            queue.shift(); now = t.at; t.f.apply(null, t.rest); if (t.every) { t.at += t.every; queue.push(t) } } now = end }`, context);
        vm.runInContext(process.argv[1], context);
        vm.runInContext(`setTimeout(function () { ran.push("t0") }, 0); setTimeout(function () { ran.push("t500") }, 500); setTimeout(function () { ran.push("t999") }, 999.9);
          setTimeout(function () { ran.push("t1000") }, 1000); setTimeout(function () { ran.push("t2000") }, 2000); setTimeout(function () { ran.push("tstr") }, "3000"); setTimeout(function () { ran.push("twrap") }, 4294967296); setTimeout(function () { ran.push("tinf") }, Infinity);
          setInterval(function () { ran.push("i2000") }, 2000); setInterval(function () { ran.push("i400") }, 400); setTimeout(function () { ran.push("tnone") });
          var id = setTimeout(function () { ran.push("cleared") }, 4000); var again = setTimeout(function () { ran.push("cleared too") }, 100); clearTimeout(id); clearTimeout(again);
          var args = []; setTimeout(function (a, b) { args.push(a, b) }, 10, 1, 2); advance(5000)`, context);
        console.log(JSON.stringify({ ran: vm.runInContext("ran", context), args: vm.runInContext("args", context), id: vm.runInContext("typeof id", context) }));'''
        return json.loads(subprocess.run([NODE, '-e', program, script], capture_output=True, text=True, check=True).stdout)

    def test_a_timer_of_a_second_or_more_never_runs_and_a_shorter_one_runs_as_before(self):
        found = self.run_timers()
        self.assertEqual(found['ran'].count('i400'), 12)      # every 400 ms for 5 s
        for name in ('t0', 't500', 't999', 'tnone'): self.assertIn(name, found['ran'])
        for name in ('t1000', 't2000', 'tstr', 'i2000'): self.assertNotIn(name, found['ran'])
        for name in ('twrap', 'tinf'): self.assertIn(name, found['ran'])      # past the longest delay a browser fires at once, as before
        self.assertEqual(found['args'], [1, 2])      # the arguments after the delay still reach a short timer

    def test_a_long_timer_has_an_id_and_clearing_it_or_a_short_one_works(self):
        found = self.run_timers()
        self.assertEqual(found['id'], 'number')
        for name in ('cleared', 'cleared too'): self.assertNotIn(name, found['ran'])


class IntervalsScript(unittest.TestCase):
    """A11-838: how many live intervals one callback may have."""
    def run_intervals(self, program):
        """The value of `program`, run after the script beside a fake `setInterval` whose live timers are `timers` and which `tick()` runs once each."""
        script = fp.intervals_script(fp.MAX_INTERVALS_PER_CALLBACK).removeprefix('<script>').removesuffix('</script>')
        host = """const vm = require("vm"); const context = {}; context.window = context; vm.createContext(context);
        vm.runInContext(`var next = 1, timers = new Map(); window.setInterval = function (f) { var id = next++; timers.set(id, [f, [].slice.call(arguments, 2)]); return id };
          window.clearInterval = window.clearTimeout = function (id) { timers.delete(Number(id)) };
          function tick() { Array.from(timers.values()).forEach(function (t) { t[0].apply(null, t[1]) }) }`, context);
        vm.runInContext(process.argv[1], context); console.log(JSON.stringify(vm.runInContext(process.argv[2], context)));"""
        return json.loads(subprocess.run([NODE, '-e', host, script, program], capture_output=True, text=True, check=True).stdout)

    def test_a_callback_that_arms_itself_again_on_every_tick_is_held_at_the_limit(self):
        self.assertEqual(self.run_intervals('var again = function () { setInterval(again, 1000) }; again(); for (var i = 0; i < 6; i++) tick(); timers.size'), 8)

    def test_a_page_with_a_few_intervals_is_untouched_and_their_arguments_reach_them(self):
        self.assertEqual(self.run_intervals('var got = []; for (let i = 0; i < 20; i++) setInterval(function (a) { got.push(a) }, 1000, i); tick(); [timers.size, got.length, got[19]]'), [20, 20, 19])

    def test_a_cleared_interval_frees_a_place_and_a_refused_id_clears_nothing(self):
        for clear in ('clearInterval', 'clearTimeout'):
            found = self.run_intervals(f'var f = function () {{}}, ids = []; for (var i = 0; i < 9; i++) ids.push(setInterval(f, 1000)); {clear}(ids[8]); var held = timers.size; {clear}(ids[0]); var freed = timers.size; setInterval(f, 1000); setInterval(f, 1000); [ids[8] < 0, held, freed, timers.size]')
            self.assertEqual(found, [True, 8, 7, 8], clear)


class ConsentScripts(unittest.TestCase):
    def test_each_vendor_is_blocked_and_a_lookalike_is_not(self):
        for url in ('https://cdn.cookielaw.org/scripttemplates/202605.1.0/otBannerSdk.js', 'https://geolocation.onetrust.com/cookieconsentpub/v1/geo/location',
                    'https://atl-onetrust-wrapper.atlassian.com/x.js', 'https://consent.cookiebot.eu/uc.js', 'https://consent.trustarc.com/asset/notice.js/v/625134d',
                    'https://sdk.privacy-center.org/loader.js', 'https://cmp.inmobi.com/tcfv2/cmp2.js', 'https://web.cmp.usercentrics.eu/ui/loader.js',
                    'https://cmp.osano.com/a1/b2/osano.js', 'https://osano.com/x.js',
                    'https://www.example.test/assets/otSDKStub.js', 'https://www.example.test/a/OPTANON.js?x=1'):
            self.assertTrue(fp.is_consent_script(url), url)
        for url in ('https://dfcdn.ucas.com/5.9.6/global/cookiebot.css', 'https://www.example.test/cookies-policy', 'https://notcookielaw.org/x.js', 'https://notosano.com/osano.js', 'https://osano.com.example.org/osano.js',
                    'https://www.atlassian.com/x.js', 'https://www.example.test/guide?lang=en'):
            self.assertFalse(fp.is_consent_script(url), url)

    def test_a_script_name_is_matched_in_the_path_never_the_host_or_query(self):
        self.assertFalse(fp.is_consent_script('https://www.example.test/guide?optanon=1'))
        self.assertFalse(fp.is_consent_script('https://optanon.example.test/x.js'))


class VideoPlayers(unittest.TestCase):
    def test_the_anyclip_player_is_blocked_on_every_host_and_a_lookalike_is_not(self):
        for url in ('https://player.anyclip.com/anyclip-widget/lre-widget/prod/v1/src/lre.js', 'https://marketplace.anyclip.com/v1/ads', 'https://anyclip.com/x', 'https://user-sync-api.anyclip.com/sync'):
            self.assertTrue(fp.is_blocked_player(url), url)
        for url in ('https://anyclip.com.example.org/', 'https://notanyclip.com/', 'https://www.example.test/anyclip.com/lre.js', 'https://www.example.test/guide'):
            self.assertFalse(fp.is_blocked_player(url), url)


class Served(Base):
    """A snapshot of a made-up recording, served in this process."""
    def get(self, port, path, method='GET', data=None, headers=()):
        request = urllib.request.Request(f'http://127.0.0.1:{port}{path}', method=method, data=data, headers=dict(headers))
        try:
            with urllib.request.urlopen(request, timeout=10) as r: return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            with e: return e.code, e.headers, e.read()

    def serve_har(self, page, listed, address=PAGE):
        """(port, path, snapshot directory) of the page recorded as `page`, served with `listed` in ONE_STATE_PAGES."""
        out = self.path('snapshots', 'page-000')
        fp.build(self.write('page-000.har', page), out, address)
        with mock.patch.dict(fp.ONE_STATE_PAGES, listed): ((server, served),) = fp.servers_for(self.path('snapshots'), '127.0.0.1', 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        return served['port'], served['path'], out


class Serve(Served):
    def start(self, clock=True, timers=None, open_files=None):
        """`open_files`: how many the process may have open as it starts, of the many the system allows it."""
        out, index = self.built()
        if not clock: index = {k: v for k, v in index.items() if k != 'clock'}
        if timers: index = {**index, 'timers': timers}
        if not clock or timers: self.write('snapshots/page-000/index.json', index)
        served = self.path('serve.json')
        server = subprocess.Popen([sys.executable, TOOL, 'serve', self.path('snapshots'), '--bind', '127.0.0.1', '--base-port', '0', '--out', served], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                  preexec_fn=None if open_files is None else lambda: resource.setrlimit(resource.RLIMIT_NOFILE, (open_files, resource.getrlimit(resource.RLIMIT_NOFILE)[1])))
        def stop():
            if server.poll() is None: server.kill(); server.wait()
            server.stdout.close()
        self.addCleanup(stop)
        self.assertEqual(server.stdout.readline().strip(), f'ready 1 pages, {1 if clock else 0} with a clock, {1 if timers == "frozen" else 0} with frozen timers')
        return server, fp.load(served)['pages'][0]

    def test_a_page_is_answered_while_more_connections_are_open_than_the_process_started_with(self):
        server, page = self.start(open_files=64)
        for _ in range(100):
            held = socket.create_connection(('127.0.0.1', page['port']), timeout=10); self.addCleanup(held.close)
        self.assertEqual(self.get(page['port'], page['path'])[0], 200)

    def test_the_same_bytes_twice_404_for_what_was_not_recorded_no_redirect_and_it_stops_on_sigterm(self):
        server, page = self.start()
        self.assertEqual(page['address'], PAGE)
        self.assertEqual(page['path'], '/guide/?lang=en')
        first, second = self.get(page['port'], page['path']), self.get(page['port'], page['path'])
        self.assertEqual(first[0], 200)
        self.assertEqual(first[2], second[2])
        self.assertIn(b'<title>A guide</title>', first[2])
        for header in ('Set-Cookie', 'Strict-Transport-Security'): self.assertIsNone(first[1][header])
        self.assertEqual(first[1]['Cache-Control'], 'no-store')
        self.assertEqual(first[1]['Content-Security-Policy'], fp.CONTENT_SECURITY_POLICY)
        self.assertEqual(self.get(page['port'], '/guide?lang=en')[::2], (200, first[2]))      # the recorded redirect, answered with its end
        self.assertEqual(self.get(page['port'], '/__o/cdn.example.test/logo.png')[::2], (200, PNG))
        self.assertEqual(self.get(page['port'], '/__o/api.example.test/search', 'POST', b'q=1')[::2], (200, b'[1]'))
        for missing in ('/nothing', '/__o/cdn.example.test/gone', '/__o/elsewhere.test/away'):
            self.assertEqual(self.get(page['port'], missing)[::2], (404, b''))
        server.send_signal(signal.SIGTERM)
        self.assertEqual(server.wait(timeout=10), 0)
        with self.assertRaises(OSError): socket.create_connection(('127.0.0.1', page['port']), timeout=2).close()

    def test_a_snapshot_with_a_clock_sends_its_html_with_the_clock_script_first_in_the_head_and_everything_else_as_it_is(self):
        server, page = self.start()
        out, index = self.path('snapshots', 'page-000'), fp.load(self.path('snapshots', 'page-000', 'index.json'))
        status, headers, html = self.get(page['port'], page['path'])
        saved = self.body(out, index, 'GET https://www.example.test/guide/?lang=en').encode()
        self.assertEqual(status, 200)
        self.assertIn(b'<head>' + fp.clock_script(RECORDED).encode() + b'<script>(function(){var H=', html)
        self.assertEqual(html, fp.insert_first_in_head(saved.decode(), fp.clock_script(RECORDED)).encode())
        self.assertEqual(int(headers['Content-Length']), len(html))
        self.assertGreater(len(html), len(saved))
        self.assertEqual(self.get(page['port'], '/__o/cdn.example.test/site.css')[2], self.body(out, index, 'GET https://cdn.example.test/site.css').encode())
        self.assertEqual(self.get(page['port'], '/__o/api.example.test/v2')[2], self.body(out, index, 'GET https://api.example.test/v2').encode())
        self.assertEqual(self.get(page['port'], '/__o/cdn.example.test/logo.png')[2], PNG)

    def test_a_frozen_snapshot_sends_the_timers_script_after_the_clock_and_before_the_shim_once(self):
        server, page = self.start(timers='frozen')
        saved = self.body(self.path('snapshots', 'page-000'), fp.load(self.path('snapshots', 'page-000', 'index.json')), 'GET https://www.example.test/guide/?lang=en')
        html = self.get(page['port'], page['path'])[2]
        self.assertEqual(html, fp.insert_first_in_head(saved, fp.clock_script(RECORDED) + fp.timers_script()).encode())
        self.assertIn(b'<head>' + fp.clock_script(RECORDED).encode() + fp.timers_script().encode() + b'<script>(function(){var H=', html)
        self.assertEqual(html.count(fp.timers_script().encode()), 1)
        self.assertNotIn(fp.timers_script().encode(), self.get(page['port'], '/__o/cdn.example.test/site.css')[2])      # not a style sheet
        self.assertNotIn(fp.timers_script().encode(), self.get(page['port'], '/__o/api.example.test/v2')[2])      # not JSON

    def test_a_frozen_snapshot_with_no_clock_sends_only_the_timers_script_and_a_live_one_sends_none(self):
        server, page = self.start(clock=False, timers='frozen')
        self.assertIn(b'<head>' + fp.timers_script().encode() + b'<script>(function(){var H=', self.get(page['port'], page['path'])[2])
        server, page = self.start(timers='live')
        self.assertNotIn(b'setInterval', self.get(page['port'], page['path'])[2])

    def test_a_snapshot_with_no_clock_sends_its_html_exactly_as_saved(self):
        server, page = self.start(clock=False)
        out, index = self.path('snapshots', 'page-000'), fp.load(self.path('snapshots', 'page-000', 'index.json'))
        status, headers, html = self.get(page['port'], page['path'])
        self.assertEqual(html, self.body(out, index, 'GET https://www.example.test/guide/?lang=en').encode())
        self.assertEqual(int(headers['Content-Length']), len(html))
        self.assertNotIn(b'Date.parse', html)

    def test_consent_scripts_answer_an_empty_204_even_when_recorded(self):
        server, page = self.start()
        for method, path, data in (('GET', '/__o/cdn.cookielaw.org/scripttemplates/otSDKStub.js', None), ('POST', '/__o/consent.trustarc.com/analytics', b'x'),
                                   ('GET', '/assets/otBannerSdk.js', None), ('GET', '/__o/consent.trustarc.com/recorded.js', None),
                                   ('GET', '/__o/cmp.osano.com/recorded.js', None)):
            status, headers, body = self.get(page['port'], path, method, data)
            self.assertEqual((status, body, headers['Content-Length'], headers['Content-Type']), (204, b'', None, None), path)
            self.assertEqual((headers['Cache-Control'], headers['Content-Security-Policy']), ('no-store', fp.CONTENT_SECURITY_POLICY))
        for method in ('DELETE', 'PATCH'): self.assertEqual(self.get(page['port'], '/__o/cdn.cookielaw.org/otSDKStub.js', method, b'x')[::2], (204, b''), method)
        self.assertEqual(self.get(page['port'], page['path'])[0], 200)
        self.assertEqual(self.get(page['port'], '/nothing')[0], 404)

    def test_the_anyclip_player_answers_an_empty_204_even_when_recorded_and_other_entries_keep_their_bytes(self):
        server, page = self.start()
        for method, path, data in (('GET', '/__o/player.anyclip.com/lre.js', None), ('POST', '/__o/marketplace.anyclip.com/v1/ads', b'x'), ('GET', '/__o/player.anyclip.com/recorded.js', None)):
            status, headers, body = self.get(page['port'], path, method, data)
            self.assertEqual((status, body, headers['Content-Length'], headers['Content-Type']), (204, b'', None, None), path)
        out, index = self.path('snapshots', 'page-000'), fp.load(self.path('snapshots', 'page-000', 'index.json'))
        self.assertEqual(self.get(page['port'], '/__o/cdn.example.test/site.css')[::2], (200, self.body(out, index, 'GET https://cdn.example.test/site.css').encode()))

    def test_a_page_listed_for_one_state_is_served_without_its_script_and_with_frozen_timers_and_no_other_page_is(self):
        out, index = self.built()
        script = 'GET https://cdn.example.test/app.1a2b.js'
        recorded = {**index['entries']['GET https://cdn.example.test/site.css'], 'contentType': 'text/javascript'}
        index = {**index, 'entries': {**index['entries'], script: recorded}}
        self.write('snapshots/page-000/index.json', index)      # recorded, so that only the list can make it a 404
        listed = {PAGE: {'unserved_scripts': ('app.',), 'timers': 'frozen'}}
        with mock.patch.dict(fp.ONE_STATE_PAGES, listed):
            self.assertTrue(fp.is_unserved_script(PAGE, 'https://cdn.example.test/app.1a2b.js'))
            self.assertFalse(fp.is_unserved_script(PAGE, 'https://cdn.example.test/app.1a2b.css'))
            self.assertFalse(fp.is_unserved_script(PAGE, 'https://cdn.example.test/site.css'))
            self.assertFalse(fp.is_unserved_script('https://other.test/', 'https://cdn.example.test/app.1a2b.js'))
            self.assertEqual(fp.timers_of(index), 'frozen')
            self.assertEqual(fp.timers_of({**index, 'address': 'https://other.test/'}), index.get('timers'))
            ((server, page),) = fp.servers_for(self.path('snapshots'), '127.0.0.1', 0)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            self.assertEqual(self.get(page['port'], '/__o/cdn.example.test/app.1a2b.js')[::2], (404, b''))
            self.assertEqual(self.get(page['port'], '/__o/cdn.example.test/site.css')[0], 200)
            self.assertIn(fp.timers_script().encode(), self.get(page['port'], page['path'])[2])

    def test_the_pages_captures_drew_in_two_states_are_listed(self):
        self.assertTrue(fp.is_unserved_script('https://www.bobsredmill.com/', 'https://www.bobsredmill.com/cpresources/8c0295a0/js/formie.js?v=1796898216'))
        self.assertTrue(fp.is_unserved_script('https://www.homedepot.com/', 'https://assets.thdstatic.com/experiences/my-homepage/HomepageMetadataContainer.8868abb7.js'))
        for address in ('https://www.justice.gov/', 'https://www.vitacost.com/'):
            self.assertEqual(fp.timers_of({'address': address}), 'frozen', address)

    AD_LOADER = '<script data-x="1">var words = "Please allow ads"; confirm(words)</script>'
    TABLE = """<script>var settings = {"total_items":1142}</script><table class="t" id="datatable"><thead><tr><th>Date</th><th>Name</th></tr></thead><tbody>
<tr><td class="d" headers="a"><time datetime="2026-12-14">12/14/2026</time> </td><td><a href="/one">One &amp; co</a></td></tr>
<tr><td>12/13/2026</td><td></td></tr></tbody></table>"""

    def serve_listed(self, listed, added=''):
        """The port and path of the made-up page with `added` in its body, listed in ONE_STATE_PAGES as `listed`, and its document as it was saved."""
        page = har()
        page['log']['entries'][1]['response']['content']['text'] = HTML.replace('</body>', added + '</body>')
        port, path, out = self.serve_har(page, listed)
        return port, path, self.body(out, fp.load(os.path.join(out, 'index.json')), 'GET https://www.example.test/guide/?lang=en')

    def test_only_a_page_listed_with_a_limit_gets_the_intervals_script_after_the_clock_and_the_timers(self):
        script = fp.intervals_script(8)
        with mock.patch.dict(fp.ONE_STATE_PAGES, {PAGE: {'max_intervals_per_callback': 8, 'timers': 'frozen'}}):
            port, path, saved = self.serve_listed({})
            self.assertEqual(self.get(port, path)[2].decode(), fp.insert_first_in_head(saved, fp.clock_script(RECORDED) + fp.timers_script() + script))
        self.assertNotIn(script, self.get(port, path)[2].decode())      # the same page, no longer listed

    def test_a_listed_inline_script_is_left_out_once_and_everything_else_keeps_its_bytes(self):
        port, path, saved = self.serve_listed({PAGE: {'removed_inline_scripts': ('Please allow ads',)}}, self.AD_LOADER)
        self.assertIn(self.AD_LOADER, saved)
        html = self.get(port, path)[2].decode()
        self.assertEqual(html, fp.insert_first_in_head(saved.replace(self.AD_LOADER, ''), fp.clock_script(RECORDED)))
        self.assertIn('var lookalike', html)      # the page's other inline script
        self.assertEqual(self.get(port, '/guide?lang=en')[2].decode(), html)      # the address that redirected to it

    def test_a_listed_inline_script_that_no_script_or_two_hold_stops_the_server_naming_the_page(self):
        for added, count in (('<p>Please allow ads</p><script src="/a.js">Please allow ads</script>', 0), (self.AD_LOADER * 2, 2)):
            with self.assertRaisesRegex(ValueError, f'{re.escape(PAGE)}: {count} inline scripts'): self.serve_listed({PAGE: {'removed_inline_scripts': ('Please allow ads',)}}, added)

    def test_a_listed_request_is_answered_with_the_tables_own_rows_and_no_draw(self):
        port, path, saved = self.serve_listed({PAGE: {'answers': {'/views/ajax': 'datatable'}}}, self.TABLE)
        status, headers, body = self.get(port, '/views/ajax?draw=2&start=0')
        self.assertEqual((status, headers['Content-Type'], headers['Cache-Control']), (200, 'application/json; charset=utf-8', 'no-store'))
        self.assertEqual(json.loads(body), {'recordsTotal': 1142, 'recordsFiltered': 1142, 'data': [['<time datetime="2026-12-14">12/14/2026</time>', '<a href="/one">One &amp; co</a>'], ['12/13/2026', '']]})
        for other in ('/views/ajax/more', '/views', '/__o/cdn.example.test/views/ajax'): self.assertEqual(self.get(port, other)[0], 404, other)
        self.assertEqual(self.get(port, '/views/ajax', 'POST', b'draw=2')[0], 404)
        self.assertEqual(self.get(port, path)[2].decode(), fp.insert_first_in_head(saved, fp.clock_script(RECORDED)))      # the document is as it was

    def test_a_page_that_is_not_listed_answers_no_request_of_its_own(self):
        port, _, _ = self.serve_listed({}, self.TABLE)
        self.assertEqual(self.get(port, '/views/ajax?draw=2')[0], 404)

    def serve_script_edit(self, edit, script='if (host !== own) leave(); start()', names=('app.1a2b.js',)):
        """The port of the made-up page with a script of each of `names`, listed with `edit` where there is one."""
        page = har()
        page['log']['entries'] += [entry(f'https://cdn.example.test/{name}', mime='text/javascript', body=f'{script}//{name}') for name in names]
        return self.serve_har(page, {PAGE: {'script_edits': edit}} if edit else {})[0]

    def test_a_listed_script_edit_changes_that_text_alone_and_only_for_the_page_that_lists_it(self):
        edit = {'/app.': (('leave();', ';'),)}
        port = self.serve_script_edit(edit)
        self.assertEqual(self.get(port, '/__o/cdn.example.test/app.1a2b.js')[2], b'if (host !== own) ; start()//app.1a2b.js')
        self.assertEqual(self.get(port, '/__o/cdn.example.test/site.css')[0], 200)
        self.assertEqual(self.get(self.serve_script_edit(None), '/__o/cdn.example.test/app.1a2b.js')[2], b'if (host !== own) leave(); start()//app.1a2b.js')

    def test_a_script_edit_whose_file_or_text_is_not_there_once_stops_the_server_naming_the_page(self):
        edit = {'/app.': (('leave();', ';'),)}
        for more, reason in (({'names': ()}, '0 recorded scripts'), ({'names': ('app.1.js', 'app.2.js')}, '2 recorded scripts'), ({'script': 'start()'}, '0 times'), ({'script': 'leave();leave();'}, '2 times')):
            with self.assertRaisesRegex(ValueError, f'{re.escape(PAGE)}: .*{reason}'): self.serve_script_edit(edit, **more)

    def test_a_script_takes_every_edit_listed_for_it(self):
        port = self.serve_script_edit({'/app.': (('leave();', ';'), ('start()', 'begin()'))})
        self.assertEqual(self.get(port, '/__o/cdn.example.test/app.1a2b.js')[2], b'if (host !== own) ; begin()//app.1a2b.js')

    def test_two_entries_for_one_script_stop_the_server_and_neither_is_lost_in_silence(self):
        with self.assertRaisesRegex(ValueError, f'{re.escape(PAGE)}: two entries are of the script at {re.escape(repr("/app.1a"))}'):
            self.serve_script_edit({'/app.': (('leave();', ';'),), '/app.1a': (('start()', ''),)})

    def test_a_request_target_that_is_no_address_is_a_404_and_not_a_dropped_connection(self):
        port, _, _ = self.serve_listed({})
        with socket.create_connection(('127.0.0.1', port), timeout=5) as s:
            s.sendall(b'GET http://[x HTTP/1.1\r\nHost: a.test\r\nConnection: close\r\n\r\n')
            self.assertTrue(s.recv(100).startswith(b'HTTP/1.1 404 '))

    def test_a_listed_table_that_the_document_lacks_or_that_has_no_rows_or_total_stops_the_server_naming_the_page(self):
        for added in ('', self.TABLE.replace('"total_items":1142', ''), re.sub(r'<tbody>.*</tbody>', '<tbody></tbody>', self.TABLE, flags=re.S)):
            with self.assertRaisesRegex(ValueError, f'{re.escape(PAGE)}: the document has no table'): self.serve_listed({PAGE: {'answers': {'/views/ajax': 'datatable'}}}, added)

    def test_the_pages_the_fleet_lost_on_every_capture_are_listed(self):
        self.assertEqual(fp.ONE_STATE_PAGES['https://www.businessinsider.com/'], {'max_intervals_per_callback': 8})
        self.assertEqual(fp.ONE_STATE_PAGES['https://www.euronews.com/'], {'removed_inline_scripts': ('Please allow ads on this site',), 'unserved_scripts': ('/gra7/Qgh79b/',)})
        self.assertEqual(fp.ONE_STATE_PAGES['https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts'], {'answers': {'/datatables/views/ajax': 'datatable'}})

    def test_the_page_that_left_for_its_live_address_and_asked_before_a_reload_is_listed(self):
        self.assertEqual(fp.ONE_STATE_PAGES['https://regex101.com/'], {'script_edits': {'/static/bundle.': (
            ('case"redirect":return void xe();', 'case"redirect":return;'), ('(e=>{n()&&e.preventDefault()},[n])', '(e=>{},[n])'))}})

    def test_the_page_whose_button_left_on_any_key_is_listed_and_still_answers_a_press(self):
        (part, ((held, served),)), = fp.ONE_STATE_PAGES['https://www.bostonglobe.com/']['script_edits'].items()
        self.assertEqual((part, held, served), ('/pf/dist/components/combinations/default.js', 'onClick:i,onKeyDown:i,children:r', 'onClick:i,children:r'))

    def test_every_interface_is_refused(self):
        self.built()
        for bind in ('0.0.0.0', '::', ''):
            with self.assertRaisesRegex(ValueError, 'every interface'): fp.servers_for(self.path('snapshots'), bind, 0)


class RecordedPortsByPlace(Served):
    """A11-1241: `serve --base-port` numbers by place, so a home that lost a snapshot would put its other pages on other pages' recorded ports."""
    ADDRESSES = [f'https://example.test/{name}' for name in ('one', 'two', 'three')]

    def setUp(self):
        super().setUp()
        for i, address in enumerate(self.ADDRESSES):
            fp.build(self.write(f'page-00{i}.har', har()), self.path('snapshots', f'page-00{i}'), address)
        self.base = self.free_block()

    def free_block(self):
        for base in range(21000, 29000, 10):
            held = []
            try:
                for port in range(base, base + len(self.ADDRESSES)): held.append(socket.create_server(('127.0.0.1', port)))
                return base
            except OSError: pass
            finally:
                for each in held: each.close()
        self.fail('no free ports')

    def record(self, *folder):
        self.write(os.path.join(*folder, 'serve.json'), {'pages': [{'address': address, 'port': self.base + i} for i, address in enumerate(self.ADDRESSES)]})

    def start(self, base_port=None, out=('serve.json',)):
        """(the first line the server says, the server). A server that ends says none."""
        errors = open(self.path('errors.log'), 'w'); self.addCleanup(errors.close)
        server = subprocess.Popen([sys.executable, TOOL, 'serve', self.path('snapshots'), '--bind', '127.0.0.1', '--base-port', str(self.base if base_port is None else base_port), '--out', self.path(*out)],
                                  stdout=subprocess.PIPE, stderr=errors, text=True)
        def stop():
            if server.poll() is None: server.kill(); server.wait()
            server.stdout.close()
        self.addCleanup(stop)
        return server.stdout.readline().strip(), server

    def said(self):
        with open(self.path('errors.log')) as f: return f.read()

    def assertRefused(self, record_folder, **start):
        line, server = self.start(**start)
        self.assertEqual((line, server.wait(timeout=30) != 0), ('', True))
        self.assertIn(f'{record_folder}/serve.json records other pages or ports', self.said())
        self.assertIn('--recorded', self.said())
        for port in range(self.base, self.base + len(self.ADDRESSES)):
            with self.assertRaises(OSError): socket.create_connection(('127.0.0.1', port), timeout=5)

    def test_a_home_that_lost_a_snapshot_is_not_renumbered(self):
        self.record()
        shutil.rmtree(self.path('snapshots', 'page-000'))
        self.assertRefused(self.root)

    def test_the_record_beside_the_snapshots_counts_where_out_is_elsewhere(self):
        self.record()
        shutil.rmtree(self.path('snapshots', 'page-000'))
        self.assertRefused(self.root, out=('elsewhere', 'serve.json'))

    def test_the_record_beside_out_counts_too(self):
        self.record('elsewhere')
        shutil.rmtree(self.path('snapshots', 'page-000'))
        self.assertRefused(self.path('elsewhere'), out=('elsewhere', 'serve.json'))

    def test_a_home_as_it_was_recorded_is_served_and_nothing_is_said(self):
        self.record()
        self.assertTrue(self.start()[0].startswith('ready 3 pages'))
        self.assertNotIn('serve.json', self.said())

    def test_a_first_start_is_served_and_says_that_the_pages_are_numbered_by_place(self):
        self.assertTrue(self.start()[0].startswith('ready 3 pages'), self.said())
        self.assertIn(f'numbered by place from port {self.base}', self.said())

    def test_links_to_a_homes_snapshots_in_a_folder_of_their_own_are_served_on_any_ports(self):
        os.rename(self.path('snapshots'), self.path('kept'))
        self.write('serve.json', {'pages': [{'address': self.ADDRESSES[0], 'port': self.base + 100}]})      # the home's record, beside kept/
        os.makedirs(self.path('own', 'snapshots'))
        for name in os.listdir(self.path('kept')): os.symlink(self.path('kept', name), self.path('own', 'snapshots', name))
        os.rename(self.path('own'), self.path('elsewhere'))
        server = subprocess.Popen([sys.executable, TOOL, 'serve', self.path('elsewhere', 'snapshots'), '--bind', '127.0.0.1', '--base-port', str(self.base), '--out', self.path('elsewhere', 'serve.json')], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(server.stdout.close); self.addCleanup(server.wait); self.addCleanup(server.kill)
        self.assertTrue(server.stdout.readline().startswith('ready 3 pages'))
        self.assertEqual(self.get(self.base, '/guide/?lang=en')[0], 200)

    def test_ephemeral_ports_with_nothing_recorded_say_nothing_of_numbering(self):
        self.assertTrue(self.start(base_port=0)[0].startswith('ready 3 pages'), self.said())
        self.assertNotIn('numbered by place', self.said())

    def test_ephemeral_ports_are_given_whatever_is_recorded(self):
        self.record()
        shutil.rmtree(self.path('snapshots', 'page-000'))
        self.assertTrue(self.start(base_port=0)[0].startswith('ready 2 pages'), self.said())
        self.assertNotIn('numbered by place', self.said())


class HungUp(Served):
    """A browser that closes the connection before it is done is no fault and is not logged; any other exception still is."""
    LARGE = 32 * 1024 * 1024     # bytes: more than the socket buffers hold, so the server is still writing when the client goes

    def setUp(self):
        super().setUp()
        self.port, self.page_path, _ = self.serve_har(har(), {})
        self.ended = threading.Event()
        shutdown_request = fp.SnapshotServer.shutdown_request
        def ended(server, request):     # runs after handle_error: whatever the server logs is printed by now
            shutdown_request(server, request); self.ended.set()
        self.enterContext(mock.patch.object(fp.SnapshotServer, 'shutdown_request', ended))
        self.printed = self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def connect(self):
        client = socket.create_connection(('127.0.0.1', self.port), timeout=10); self.addCleanup(client.close)
        return client

    def request(self): return f'GET {self.page_path} HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n'.encode()

    def reset(self, client):
        """Close with a reset, as a browser that drops a connection does."""
        client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0)); client.close()

    def logged(self):
        self.assertTrue(self.ended.wait(10), 'the server did not end the request')
        return self.printed.getvalue()

    def assert_no_exception_block(self):
        printed = self.logged()
        self.assertNotIn('Exception occurred', printed)
        self.assertNotIn('Traceback', printed)

    def test_a_reset_while_a_reply_is_written_is_not_logged(self):
        self.enterContext(mock.patch.object(fp, 'body_bytes', lambda handler, name: b'x' * self.LARGE))
        client = self.connect(); client.sendall(self.request())
        self.assertTrue(client.recv(1024))
        self.reset(client)
        self.assert_no_exception_block()

    def test_a_reset_while_a_request_is_read_is_not_logged(self):
        client = self.connect(); client.sendall(self.request()[:-2])
        self.reset(client)
        self.assertEqual(self.logged(), '')

    def test_a_broken_pipe_while_a_reply_is_written_is_not_logged(self):
        closed = threading.Event()
        def body_once_closed(handler, name):
            closed.wait(10); return b'x' * self.LARGE
        self.enterContext(mock.patch.object(fp, 'body_bytes', body_once_closed))
        client = self.connect(); client.sendall(self.request()); client.close(); closed.set()
        self.assert_no_exception_block()

    def test_another_exception_is_logged(self):
        def unreadable(handler, name): raise ValueError('a fault in the handler')
        self.enterContext(mock.patch.object(fp, 'body_bytes', unreadable))
        self.connect().sendall(self.request())
        printed = self.logged()
        self.assertIn('Exception occurred', printed)
        self.assertIn('ValueError: a fault in the handler', printed)


class HandlersOwnScripts(Served):
    """A11-937's cut server is a handler with a `with_scripts` of its own: what it returns is what is served."""
    def test_a_subclass_shapes_the_html_the_server_sends(self):
        out, index = self.built()
        class Cut(fp.SnapshotHandler):
            def with_scripts(self, body): return super().with_scripts(body) + b'<!--cut-->'
            def log_message(self, *args): pass
        server = fp.SnapshotServer(('127.0.0.1', 0), functools.partial(Cut, snapshot=out, index=index, repairs=fp.page_repairs(out, index)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        self.assertTrue(self.get(server.server_address[1], index['path'])[2].endswith(b'<!--cut-->'))


class MirroredRootPaths(Served):
    """A11-963: a frame saved from another host asks for its files by a root path."""
    FRAME = '/__o/frame.example.test/widget'
    ON = {PAGE: {'mirrored_root_paths': True}}
    # (path, Referer path) of what only the rule answers, or must not
    ASKED = (('/assets/app.js', FRAME), ('/assets/style.css?v=1', FRAME), ('/assets/app.js', None), ('/assets/app.js', '/guide'), ('/assets/app.js', '/__o/cdn.example.test/site.css'), ('/never.js', FRAME))

    def recording(self):
        page = har()
        page['log']['entries'] += [
            entry('https://frame.example.test/widget', body='<html><head><script src="/assets/app.js"></script></head></html>'),
            entry('https://frame.example.test/assets/app.js', mime='text/javascript', body='frame()'),
            entry('https://frame.example.test/assets/style.css?v=1', mime='text/css', body='p {}'),
            entry('https://www.example.test/shared.js', mime='text/javascript', body='own()'),
            entry('https://frame.example.test/shared.js', mime='text/javascript', body='theirs()'),
            entry('https://cmp.osano.com/banner.js', mime='text/javascript', body='banner()'),
        ]
        return page

    def served(self, listed):
        patched = mock.patch.dict(fp.ONE_STATE_PAGES, listed)      # for the whole test: the switch is read at each request
        patched.start(); self.addCleanup(patched.stop)
        return self.serve_har(self.recording(), {})

    def ask(self, port, path, referer=None):
        status, headers, body = self.get(port, path, headers={'Referer': f'http://127.0.0.1:{port}{referer}'} if referer else {})
        return status, {name: value for name, value in headers.items() if name != 'Date'}, body

    def test_a_held_file_is_found_by_the_mirrored_documents_referer_with_and_without_a_query(self):
        port = self.served(self.ON)[0]
        self.assertEqual(self.ask(port, '/assets/app.js', self.FRAME)[::2], (200, b'frame()'))
        self.assertEqual(self.ask(port, '/assets/style.css?v=1', self.FRAME)[::2], (200, b'p {}'))
        self.assertEqual(self.ask(port, '/assets/app.js', '/__o/frame.example.test')[::2], (200, b'frame()'))      # the frame at its host's root, no slash

    def test_a_file_held_at_the_root_wins(self):
        port = self.served(self.ON)[0]
        self.assertEqual(self.ask(port, '/shared.js', self.FRAME)[::2], (200, b'own()'))

    def test_a_file_held_nowhere_and_a_referer_that_does_not_name_its_host_are_404(self):
        port = self.served(self.ON)[0]
        for path, referer in self.ASKED[2:]:
            self.assertEqual(self.ask(port, path, referer)[::2], (404, b''), (path, referer))
        self.assertEqual(self.get(port, '/assets/app.js', headers={'Referer': 'http://[x'})[0], 404)

    def test_a_blocked_host_stays_blocked(self):
        port = self.served(self.ON)[0]
        self.assertEqual(self.ask(port, '/banner.js', '/__o/cmp.osano.com/frame')[::2], (204, b''))

    def test_with_the_switch_off_every_answer_is_the_one_given_without_a_referer(self):
        port = self.served({})[0]
        for path, referer in (*self.ASKED, ('/shared.js', self.FRAME), ('/banner.js', '/__o/cmp.osano.com/frame'), ('/guide?lang=en', self.FRAME)):
            self.assertEqual(self.ask(port, path, referer), self.ask(port, path), (path, referer))
        self.assertEqual(self.ask(port, '/assets/app.js', self.FRAME)[::2], (404, b''))

    def test_the_served_hash_is_another_with_the_switch_on_and_the_same_with_it_off(self):
        out = self.served({})[2]
        def hashed(listed):
            with mock.patch.dict(fp.ONE_STATE_PAGES, listed): return fp.served_hash(out, *fp.loaded_snapshot(out))

        index, repairs = fp.loaded_snapshot(out)
        answer = functools.partial(fp.own_answer, out, index, repairs, functools.partial(fp.with_scripts, index))
        self.assertEqual(hashed({}), fp.served_by.page_hash(fp.recorded_requests(out), answer, fp.CONTENT_SECURITY_POLICY))      # as it was before the rule
        self.assertNotEqual(hashed(self.ON), hashed({}))

    def test_the_switch_is_on_for_the_page_captured_again_alone_and_its_frames_router_is_told_its_base(self):
        self.assertEqual([address for address, listed in fp.ONE_STATE_PAGES.items() if listed.get('mirrored_root_paths')], ['https://www.census.gov/'])
        self.assertEqual(fp.ONE_STATE_PAGES['https://www.census.gov/'], {'mirrored_root_paths': True, 'script_edits': {'/assets/index-f7c57a57.js': (
            ('il=aCe({history:Tye("/")', 'il=aCe({history:Tye("/__o/data.census.gov/")'),)}})


class DocumentOrigin(Served):
    SHORT, PORTAL = 'https://short.example.test/', 'https://portal.example.test'
    REFRESH = f'<html><head><meta http-equiv="refresh" content="0;URL={PORTAL}/"></head><body></body></html>'
    LISTED = {SHORT: {'document_origin': PORTAL}}

    def recording(self, document=None):
        return {'log': {'entries': [
            entry(self.SHORT, body=self.REFRESH),
            entry('https://short.example.test/own.txt', mime='text/plain', body='own'),
            document or entry(f'{self.PORTAL}/', body='<html><head><link rel="stylesheet" href="/assets/site.css"></head><body><h1>Portal</h1></body></html>'),
            entry(f'{self.PORTAL}/assets/site.css', mime='text/css', body='h1 {}'),
        ]}}

    def served(self, listed, document=None):
        return self.serve_har(self.recording(document), listed, self.SHORT)[0]

    def test_the_pages_address_answers_the_listed_origins_document_and_its_root_relative_files(self):
        port = self.served(self.LISTED)
        status, _, html = self.get(port, '/')
        self.assertEqual(status, 200)
        self.assertIn(b'<h1>Portal</h1>', html)
        self.assertNotIn(b'http-equiv="refresh"', html)
        self.assertEqual(self.get(port, '/assets/site.css')[::2], (200, b'h1 {}'))
        self.assertEqual(self.get(port, '/own.txt')[::2], (200, b'own'))      # the address's own origin still answers
        self.assertEqual(self.get(port, '/__o/portal.example.test/assets/site.css')[::2], (200, b'h1 {}'))

    def test_a_page_that_is_not_listed_keeps_its_own_document_and_404s_the_other_origins_files(self):
        port = self.served({})
        self.assertIn(b'http-equiv="refresh"', self.get(port, '/')[2])
        self.assertEqual(self.get(port, '/assets/site.css')[::2], (404, b''))

    def test_an_origin_with_no_html_document_recorded_stops_the_server_naming_the_page(self):
        for document in (entry(f'{self.PORTAL}/elsewhere', body='<html></html>'), entry(f'{self.PORTAL}/', 404, body='<html></html>'), entry(f'{self.PORTAL}/', mime='text/plain', body='no')):
            with self.assertRaisesRegex(ValueError, f'{re.escape(self.SHORT)}: no HTML document with status 200 is recorded at {re.escape(self.PORTAL)}/'): self.served(self.LISTED, document)

    def test_hawaii_gov_is_served_as_the_portal_it_goes_on_to(self):
        self.assertEqual(fp.ONE_STATE_PAGES['https://hawaii.gov/'], {'document_origin': 'https://portal.ehawaii.gov'})


class Gate(unittest.TestCase):
    def page(self, address, title='T', headings=10, links=100, **more): return {'address': address, 'title': title, 'headings': headings, 'links': links, **more}

    def test_kept_within_20_percent_and_dropped_beyond_it_or_with_another_title(self):
        live = {'pages': [self.page(a) for a in ('edge', 'headings', 'links', 'title', 'unserved')] + [{'address': 'down', 'error': 'the page answered 503'}, self.page('none', headings=0)]}
        snapshot = {'pages': [self.page('edge', headings=8, links=120), self.page('headings', headings=13), self.page('links', links=79), self.page('title', title='Just a moment'), self.page('down'), self.page('none', headings=1)]}
        result = fp.check(live, snapshot)
        self.assertEqual(result['kept'], ['edge'])
        reasons = {d['address']: d['reason'] for d in result['dropped']}
        self.assertEqual(sorted(reasons), ['down', 'headings', 'links', 'none', 'title', 'unserved'])
        self.assertIn('headings 13, live 10', reasons['headings'])
        self.assertIn('links 79, live 100', reasons['links'])
        self.assertIn('the live load failed: the page answered 503', reasons['down'])

    def test_a_snapshot_that_sends_the_window_off_its_server_is_dropped_though_it_counts_the_same(self):
        live = {'pages': [self.page('away'), self.page('stays')]}
        snapshot = {'pages': [self.page('away', left=['https://away.test/']), self.page('stays', left=[])]}
        result = fp.check(live, snapshot)
        self.assertEqual(result['kept'], ['stays'])
        self.assertEqual(result['dropped'], [{'address': 'away', 'reason': 'the snapshot navigated off its server, to https://away.test/'}])


class GateDialogs(unittest.TestCase):
    """A11-739: a page that opens a JavaScript dialog on load, live or from its served copy, is no exam page."""
    page = Gate.page

    def test_a_dialog_on_either_load_drops_the_page_and_names_its_kinds_and_a_census_with_none_is_as_before(self):
        live = {'pages': [self.page(a, dialogs=d) for a, d in (('live', ['confirm']), ('served', []), ('both', ['alert']), ('quiet', []))] + [self.page('before')]}
        snapshot = {'pages': [self.page('live', dialogs=[]), self.page('served', dialogs=['confirm', 'prompt']), self.page('both', dialogs=['alert', 'confirm']), self.page('quiet', dialogs=[]), self.page('before')]}
        result = fp.check(live, snapshot)
        self.assertEqual(result['kept'], ['quiet', 'before'])
        self.assertEqual({d['address']: d['reason'] for d in result['dropped']},
                         {'live': 'opens a JavaScript dialog on load (confirm)', 'served': 'opens a JavaScript dialog on load (confirm, prompt)', 'both': 'opens a JavaScript dialog on load (alert, confirm)'})

    def test_a_page_that_failed_to_load_says_so_before_any_dialog(self):
        reason = fp.fidelity_problem({'address': 'a', 'error': 'the page answered 503', 'dialogs': ['alert']}, self.page('a'))
        self.assertEqual(reason, 'the live load failed: the page answered 503')


class CensusDialogHandling(unittest.TestCase):
    def test_a_confirm_is_dismissed_and_listed_and_a_beforeunload_is_accepted_and_not_listed(self):
        program = """const { readPage } = await import(process.argv[1]);
        let handler;
        const answers = [];
        const dialog = (type) => ({ type: () => type, dismiss: async () => { answers.push(type + ":dismiss"); }, accept: async () => { answers.push(type + ":accept"); } });
        const frame = {};
        const page = { on: (_, h) => { handler = h; }, mainFrame: () => frame, url: () => "http://box.test:18100/", waitForLoadState: async () => {}, waitForTimeout: async () => {}, evaluate: async () => ({ title: "T" }),
          goto: async () => { for (const t of ["confirm", "beforeunload", "alert", "prompt"]) await handler(dialog(t)); return { status: () => 200 }; } };
        const browser = { newContext: async () => ({ newPage: async () => page, close: async () => {} }) };
        const found = await readPage(browser, "http://box.test:18100/");
        console.log(JSON.stringify({ answers, dialogs: found.dialogs }));"""
        tool = 'file://' + os.path.join(HERE, 'frozen_record.mjs')
        found = json.loads(subprocess.run([NODE, '--input-type=module', '-e', program, tool], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(found, {'answers': ['confirm:dismiss', 'beforeunload:accept', 'alert:dismiss', 'prompt:dismiss'], 'dialogs': ['confirm', 'alert', 'prompt']})


class Census(unittest.TestCase):
    def test_a_held_load_refuses_another_host_and_names_the_window_navigation_only(self):
        program = """const { readPage } = await import(process.argv[1]);
        const asked = [["http://box.test:18100/a.js", false], ["https://cdn.test/b.js", false], ["https://away.test/", true]];
        const done = [];
        let handler;
        const frame = {};
        const page = { on: () => {}, mainFrame: () => frame, url: () => "http://box.test:18100/", waitForLoadState: async () => {}, waitForTimeout: async () => {}, evaluate: async () => false,
          goto: async () => { for (const [url, navigation] of asked) await handler({ request: () => ({ url: () => url, isNavigationRequest: () => navigation, frame: () => frame }), continue: async () => done.push("continue"), abort: async () => done.push("abort") }); return { status: () => 200 }; } };
        const browser = { newContext: async () => ({ newPage: async () => page, route: async (_, h) => { handler = h; }, close: async () => {} }) };
        const found = await readPage(browser, "http://box.test:18100/", { held: true });
        console.log(JSON.stringify({ done, left: found.left }));"""
        tool = 'file://' + os.path.join(HERE, 'frozen_record.mjs')
        found = json.loads(subprocess.run([NODE, '--input-type=module', '-e', program, tool], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(found, {'done': ['continue', 'abort', 'abort'], 'left': ['https://away.test/']})


def playwright_project():
    """A directory with @playwright/test and its Chromium, which frozen_record.mjs loads from where it runs (a dev-loop or exam project of this host), or None."""
    where = os.environ.get('FROZEN_PROJECT')
    found = [where] if where else sorted(glob.glob(os.path.expanduser('~/.local/share/a11ign/*/projects/*')))
    return next((d for d in found if d and os.path.isdir(os.path.join(d, 'node_modules', '@playwright', 'test')) and not d.endswith('-old-walk')), None)


@unittest.skipUnless(NODE and playwright_project(), 'no project with @playwright/test on this machine (FROZEN_PROJECT names one)')
class CensusDialogsInABrowser(Base):
    """A real Chromium, a local page that opens `confirm()` as it loads and one that does not: the census says which."""
    def test_a_page_that_confirms_on_load_lists_it_and_a_quiet_page_lists_none(self):
        pages = {'confirms.html': '<!doctype html><title>C</title><h1>Hi</h1><a href="/x">x</a><script>if (confirm("Please disable your ad blocker")) document.title = "C yes"</script>',
                 'quiet.html': '<!doctype html><title>Q</title><h1>Hi</h1><a href="/x">x</a>'}
        for name, html in pages.items():
            with open(self.path(name), 'w', encoding='utf-8') as f: f.write(html)
        port = held_ports.block(self, 1)
        server = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1', '--directory', self.path('.')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(server.wait); self.addCleanup(server.kill)      # cleanups run last in, first out
        for _ in range(50):
            with contextlib.suppress(OSError):
                socket.create_connection(('127.0.0.1', port), timeout=0.2).close(); break
        serve = self.write('serve.json', {'pages': [{'address': name, 'url': f'http://127.0.0.1:{port}/{name}'} for name in pages]})
        done = subprocess.run([NODE, os.path.join(HERE, 'frozen_record.mjs'), 'census', serve, self.path('census.json'), '--concurrency', '2'], capture_output=True, text=True, cwd=playwright_project(), timeout=180)
        self.assertEqual(done.returncode, 0, done.stderr)
        found = {p['address']: p for p in fp.load(self.path('census.json'))['pages']}
        self.assertEqual(found['confirms.html']['dialogs'], ['confirm'])
        self.assertEqual(found['quiet.html']['dialogs'], [])
        self.assertEqual(found['confirms.html']['title'], 'C')      # the dialog was dismissed, not accepted


DEV = {'sample': [{'url': PAGE, 'address': PAGE, 'round': 'agreement-round-2', 'title': 'A guide'}, {'url': 'https://b.test/', 'address': 'https://b.test/', 'round': 'agreement-round-3'}]}
SERVED = {'bind': BOX_HOST, 'pages': [{'address': PAGE, 'port': 18100, 'path': '/guide/?lang=en'}, {'address': 'https://b.test/', 'port': 18101, 'path': '/'}]}


class DevPages(Base):
    def round(self, name, pages):
        """A committed round: {address: whether the fleet captured it}."""
        round_dir, records_dir = self.path(name), self.path(f'{name}-records')
        fp.write_json(os.path.join(round_dir, fp.records.PAGES), {'sample': [{'url': a, 'address': a} for a in pages]})
        names = {a: fp.records.names_of(a) for a in pages}
        for address, ok in pages.items():
            for n in names[address]: self.write(f'{name}-records/{n}', {'status': 200, 'capture': {'structure': {}}} if ok else {'status': 500, 'capture': {'error': 'no page'}})
        self.write(f'{name}-records/{fp.records.PENDING}/fj-20261215T000000Z-abc123.json', {'job': 'fj-20261215T000000Z-abc123', 'submittedAt': '2026-12-15T00:00:00Z', 'names': {a: dict(zip('12', n)) for a, n in names.items()}})
        fp.records.pack(records_dir, round_dir)
        return round_dir

    def test_each_rounds_pages_in_the_order_given_and_only_the_captured_ones_of_a_round_so_named(self):
        four = self.round('agreement-round-4', {'https://d.test/': True, 'https://lost.test/': False})
        two = self.round('agreement-round-2', {'https://b.test/': True, 'https://failed.test/': False})
        found = fp.dev_pages([four, two], ['agreement-round-4'])['sample']
        self.assertEqual([(p['address'], p['round']) for p in found],
                         [('https://d.test/', 'agreement-round-4'), ('https://b.test/', 'agreement-round-2'), ('https://failed.test/', 'agreement-round-2')])
        with self.assertRaisesRegex(ValueError, 'is in agreement-round-2 and in agreement-round-2'): fp.dev_pages([two, two])


class Pages(unittest.TestCase):
    def test_the_committed_file_says_capture_host_keeps_the_live_address_and_holds_the_kept_pages_only(self):
        named, real = fp.frozen_pages(DEV, SERVED, kept={PAGE})
        [page], [actual] = named['sample'], real['sample']
        self.assertEqual((page['url'], page['address'], page['live'], page['round'], page['title']),
                         ('http://capture-host:18100/guide/?lang=en',) * 2 + (PAGE, 'agreement-round-2', 'A guide'))
        self.assertEqual(actual['url'], f'http://{BOX_HOST}:18100/guide/?lang=en')
        self.assertNotIn(BOX_HOST, json.dumps(named))
        self.assertEqual([(p['url'], p['address']) for p in fp.live_pages(named)['sample']], [(PAGE, PAGE)])
        self.assertEqual(len(fp.frozen_pages(DEV, SERVED)[0]['sample']), 2)


class PagesWithViewports(Base):
    """A11-644: the frozen pages file, written again once a capture's records are here, carries the viewport each page's records say."""
    def test_the_command_puts_each_pages_recorded_viewport_on_both_files_and_writes_none_without_records(self):
        named, real = fp.frozen_pages(DEV, SERVED, kept={PAGE})
        address = named['sample'][0]['url']
        for n in fp.records.names_of(address): self.write(f'records/{n}', {'status': 200, 'capture': {'environment': {'innerWidth': 1920, 'innerHeight': 1009}}})
        dev, served = self.write('dev.json', DEV), self.write('serve.json', SERVED)
        for extra, expected in (([], None), (['--records', self.path('records')], {'width': 1920, 'height': 1009})):
            done = subprocess.run([sys.executable, TOOL, 'pages', dev, served, self.path('out.json'), '--real', self.path('real.json'), *extra], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual([p.get('viewport') for p in fp.load(self.path('out.json'))['sample']][:1], [expected])
            self.assertEqual([p.get('viewport') for p in fp.load(self.path('real.json'))['sample']][:1], [expected])


class RefuseAddress(Base):
    def test_the_address_is_found_in_a_file_and_inside_a_packed_record_and_capture_host_is_not(self):
        self.write('clean/figures.json', {'url': 'http://capture-host:18100/'})
        self.assertEqual(fp.holding(self.path('clean'), BOX_HOST), [])
        record = json.dumps({'capture': {'transcript': [f'link, http://{BOX_HOST}/a']}}).encode()
        os.makedirs(self.path('dirty'))
        with tarfile.open(self.path('dirty', 'fleet-records.tar.gz'), 'w:gz') as archive:
            entry = tarfile.TarInfo('a.f1.json'); entry.size = len(record); archive.addfile(entry, io.BytesIO(record))
        self.write('dirty/bars.txt', {'url': f'http://{BOX_HOST}:18100/'})
        self.assertEqual(fp.holding(self.path('dirty'), BOX_HOST), ['bars.txt', 'fleet-records.tar.gz: a.f1.json'])
        with self.assertRaisesRegex(SystemExit, 'commit none of them'): fp.main(['refuse-address', self.path('dirty'), BOX_HOST])

    def test_a_results_folder_with_folders_in_it_is_searched_all_the_way_down(self):
        self.write('nested/held-out/160/devtools-linux/misses.json', {'misses': [f'link, http://{BOX_HOST}/a']})
        self.assertEqual(fp.holding(self.path('nested'), BOX_HOST), ['held-out/160/devtools-linux/misses.json'])


class NameReport(unittest.TestCase):
    TEXT = f'keyboard walk of http://{BOX_HOST}:18100/ {BOX_HOST}0 1{BOX_HOST} {BOX_HOST}.4 https://b.test/ at {BOX_HOST}.'
    NAMED = f'keyboard walk of http://capture-host:18100/ {BOX_HOST}0 1{BOX_HOST} {BOX_HOST}.4 https://b.test/ at capture-host.'

    def test_only_the_given_host_is_renamed_in_the_titles_and_inside_the_attachments(self):
        import base64
        prediction = {'predictedSpeech': [{'text': f'link, {BOX_HOST}:18100'}], 'sweeps': []}
        attachment = {'name': 'predicted-nvda-speech.json', 'contentType': 'application/json', 'body': base64.b64encode(json.dumps(prediction).encode()).decode()}
        binary = {'name': 'shot', 'contentType': 'image/png', 'body': base64.b64encode(PNG).decode()}
        report = {'suites': [{'specs': [{'title': self.TEXT, 'tests': [{'results': [{'attachments': [attachment, binary]}]}]}]}], 'errors': [], 'stats': {'duration': 1.5}}
        found = json.loads(fp.name_report(json.dumps(report), BOX_HOST))
        [spec] = found['suites'][0]['specs']
        self.assertEqual(spec['title'], self.NAMED)
        said, shot = spec['tests'][0]['results'][0]['attachments']
        self.assertEqual(fp.measure.attached(said)['predictedSpeech'][0]['text'], 'link, capture-host:18100')
        self.assertEqual(base64.b64decode(shot['body']), PNG)
        self.assertEqual(found['stats'], {'duration': 1.5})


class Collect(Base):
    REAL = f'http://{BOX_HOST}:18100/'
    NAMED = 'http://capture-host:18100/'

    def job(self, consistent=True):
        captures = []
        for k in (1, 2):
            self.write(f'job/p{k}.json', {'capturedAt': '2026-12-15T00:00:00.000Z', 'worker': f'a11y-worker-{k}', 'status': 200, 'capture': {'url': self.REAL}})
            captures.append({'page': self.REAL, 'pass': k, 'box': f'a11y-worker-{k}', 'status': 'done', 'file': f'p{k}.json'})
        self.write('job/manifest.json', {'job': 'fj-20261215T000000Z-abc123', 'label': 'A11-630', 'pages': [self.REAL], 'captures': captures, 'submittedAt': '2026-12-15T00:00:00.000Z',
                                          'agreement': {'consistent': consistent, 'mismatches': [] if consistent else ['edge differs']}})
        return self.path('job')

    def test_each_pass_under_the_name_measure_py_reads_for_the_named_address(self):
        fp.collect(self.job(), self.path('records'))
        names = fp.records.names_of(self.NAMED)
        self.assertEqual(sorted(n for n in os.listdir(self.path('records')) if n.endswith('.json')), sorted(names))
        with open(self.path('records', names[0])) as f: self.assertNotIn(BOX_HOST, f.read())
        pending = fp.load(self.path('records', fp.records.PENDING, 'fj-20261215T000000Z-abc123.json'))
        self.assertEqual(pending['names'], {self.NAMED: {'1': names[0], '2': names[1]}})
        self.assertEqual(pending['submittedAt'], '2026-12-15T00:00:00.000Z', 'when the job was submitted, not when it was collected')

    def test_a_job_whose_boxes_disagreed_writes_nothing(self):
        with self.assertRaisesRegex(SystemExit, 'do not agree on every version'): fp.collect(self.job(consistent=False), self.path('records'))
        self.assertFalse(os.path.exists(self.path('records')))


class Sides(Base):
    def test_the_frozen_round_and_the_live_round_of_the_same_pages_with_their_committed_records(self):
        named, _ = fp.frozen_pages(DEV, SERVED, kept={PAGE})
        pages = self.write('frozen-pages.json', named)
        for folder, address, job in (('frozen', named['sample'][0]['address'], 'fj-20261215T000000Z-aaa111'), ('round', PAGE, 'fj-20261214T000000Z-bbb222')):
            names = fp.records.names_of(address)
            for name in names: self.write(f'{folder}-records/{name}', {'status': 200, 'capture': {'side': folder}})
            self.write(f'{folder}-records/{fp.records.PENDING}/{job}.json', {'job': job, 'label': 'A11-1', 'submittedAt': '2026-12-14T00:00:00Z', 'names': {address: dict(zip('12', names))}})
        committed = self.path('results', 'agreement-round-2')
        fp.write_json(os.path.join(committed, fp.records.PAGES), {'sample': [{'url': PAGE}]})
        fp.records.pack(self.path('round-records'), committed)
        fp.make_sides(pages, self.path('results'), self.path('frozen-records'), self.path('score'))
        for side, address in (('frozen', named['sample'][0]['url']), ('live', PAGE)):
            round_dir, records_dir = fp.round_dirs(self.path('score'), side)
            self.assertEqual(fp.records.pages_of(round_dir), [address])
            self.assertEqual(sorted(fp.records.records_in(round_dir)), sorted(fp.records.names_of(address)))
            self.assertTrue(all(os.path.exists(os.path.join(records_dir, n)) for n in fp.records.names_of(address)))


@unittest.skipUnless(NODE, 'node is not on this host')
class Read(Base):
    """frozen_pages.sh read, with a stand-in for `npx playwright test` that says which Chromium build it ran in."""

    def read(self, ran_in):
        stub = self.path('bin', 'npx')
        os.makedirs(self.path('bin')); os.makedirs(self.path('home', 'projects', '1.0'))
        with open(stub, 'w') as f:
            f.write('#!/bin/sh\nmkdir -p test-results/announcement-emulator\necho \'{"suites": []}\' > test-results/report.json\n'
                    f'echo \'{{"workers": [{{"startup": {{"chromium": "{ran_in}"}}}}]}}\' > test-results/announcement-emulator/run.json\n')
        os.chmod(stub, 0o755)
        pages = self.write('frozen-pages.json', fp.frozen_pages(DEV, SERVED)[0])
        env = {**os.environ, 'FROZEN_HOME': self.path('home'), 'DEV_LOOP_BUILDS': '1.0=1', 'WORKERS': '1', 'PATH': self.path('bin') + os.pathsep + os.environ['PATH']}
        return subprocess.run(['sh', os.path.join(HERE, 'frozen_pages.sh'), 'read', 'live', pages], env=env, capture_output=True, text=True)

    def test_a_reading_in_the_build_asked_for_is_kept(self):
        self.assertEqual(self.read('1.0').returncode, 0)
        self.assertTrue(os.path.exists(self.path('home', 'readings', 'live', '1.0', 'report.json')))

    def test_a_reading_that_is_not_kept_leaves_no_earlier_one_to_be_scored_in_its_place(self):
        earlier = self.write('home/readings/live/1.0/report.json', {'earlier': True})
        done = self.read('2.0')
        self.assertEqual(done.returncode, 1)
        self.assertIn('not kept', done.stderr)
        self.assertFalse(os.path.exists(earlier))


class Figures(Base):
    def test_each_side_and_the_pages_compared_on_both(self):
        named, _ = fp.frozen_pages(DEV, SERVED)
        pages = self.write('frozen-pages.json', named)
        a, b = (p['address'] for p in named['sample'])
        def agreement(first, second, comparable):
            rows = [{'address': first, 'kind': 'fleet-vs-passive', 'ok': True}, {'address': first, 'kind': 'fleet-vs-passive', 'ok': False}, {'address': first, 'kind': 'fleet-differs', 'ok': False},
                    {'address': second, 'kind': 'fleet-vs-passive', 'ok': True}]
            return {'status': {first: {'status': 'comparable'}, second: {'status': 'comparable' if comparable else 'not comparable'}}, 'rows': rows}
        self.write('score/live/work/held-out/160/devtools-linux/agreement.json', agreement(PAGE, 'https://b.test/', False))
        self.write('score/frozen/work/held-out/160/devtools-linux/agreement.json', agreement(a, b, True))
        for side in fp.FIGURE_SIDES: self.write(f'score/{side}/round/held-out/160/devtools-linux/rates.json', {'ceiling': {'agreed': 9, 'units': 10}})
        bar = {'build': '160', 'reading': 'devtools-linux', 'pages': 2, 'agreed': 2, 'units': 3, 'withFleetDiffers': {'agreed': 2, 'units': 4}, 'classes': [{'group': 'unexplained, stops', 'count': 1, 'pages': {a: 1}}]}
        with mock.patch.object(fp.records, 'bars', return_value=[bar]): found = fp.figures(pages, self.path('score'))
        frozen = found['sides']['frozen']['160']
        self.assertEqual((frozen['rate'], frozen['withFleetDiffers']['rate'], frozen['fleetSelf']['rate'], frozen['classes'][0]['share']), (66.7, 50.0, 90.0, 33.3))
        same = found['samePages']['160']
        self.assertEqual((same['pages'], same['live'], same['frozen']), (1, fp.share(1, 2), fp.share(1, 2)))
        self.assertEqual(same['byRound'], {'agreement-round-2': {'pages': 1, 'live': fp.share(1, 2), 'frozen': fp.share(1, 2)},
                                           'agreement-round-3': {'pages': 0, 'live': fp.share(0, 0), 'frozen': fp.share(0, 0)}})
        self.assertIn('| 160 | agreement-round-2 | 1 | 50.0% (1 of 2) | 50.0% (1 of 2) |', fp.table(found))
        self.assertIn('| 160 | frozen | 2 | 66.7% (2 of 3) | 50.0% (2 of 4) | 90.0% (9 of 10) |', fp.table(found))


if __name__ == '__main__': unittest.main()
