"""A11-1136: `explain`, on small generated pages and captures."""
import contextlib, io, json, os, tempfile, unittest
from unittest import mock

from two_readers import __main__, check, compare, explain, moments, page_code, records
from two_readers.design import GUIDEPUP, OWN

PORT, ADDRESS, EPOCH = 18900, 'https://made-up.example/', 1_800_000_000_000
LOAD = 1000      # the capture-clock time of the page's load


def a_record(start=5, transcript=('A page',), links=(), stops=(), focus=(), presses=(), steps=(), probe=None, status=200):
    """One capture. `start` is the page's age, in seconds, when the read-through and the walk start; `focus` is [(ms after the start, type, name)]."""
    at = LOAD + start * 1000
    diagnostics = [{'event': 'pageSettled', 'atMs': LOAD, 'waitedMs': 0}, {'event': 'focusEventListenerEarlyInstall', 'atMs': at - 10, 'already': False}, {'event': 'afterStart', 'atMs': at},
                   {'event': 'readThrough', 'atMs': at + 1000}, {'event': 'sweep', 'type': 'link', 'atMs': at + 2000, 'prevMs': 500, 'nextMs': 500}, {'event': 'walkStartReload', 'atMs': at + 2000}]
    if presses: diagnostics.append({'event': 'walkPresses', 'atMs': at + 9000, 'walkEndedAtMs': EPOCH + at + 9000, 'pressTimes': [EPOCH + at + 2000 + p for p in presses]})
    diagnostics += [{'event': 'focusOrder', 'atMs': at + 9001}, {'event': 'focusEventLog', 'atMs': at + 9002}]
    if steps: diagnostics.append({'event': 'ownNvdaRecord', 'atMs': at + 9003, 'steps': [{'sentAtEpochMs': EPOCH + at + ms, 'key': key, 'utterances': [{'phrase': phrase}]} for ms, key, phrase in steps]})
    zero = at - 10
    log = [{'type': kind, 'name': name, 'atMs': at + ms - zero} for ms, kind, name in focus]
    capture = {'structure': {'headings': [], 'landmarks': [], 'formFields': [], 'graphics': [], 'links': list(links), 'lists': [], 'frames': []},
               'interaction': {'focusOrder': list(stops), 'focusEvents': {'log': log}, **(probe or {})}, 'transcript': list(transcript), 'environment': {'workerCode': 'w0rk'}, 'diagnostics': diagnostics}
    return {'status': status, 'capture': capture}


def write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def job(folder, name, reader, records, body=None):
    """One fetched job under `folder` with a capture of the page for each record."""
    entries = []
    for i, record in enumerate(records):
        write_json(os.path.join(folder, name, f'{i}.json'), record)
        entries.append({'page': f'http://h:{PORT}/', 'pass': i + 1, 'box': 'b1', 'status': 'done', 'file': f'{i}.json', 'startedAt': '2026-12-28T01:00:00Z', 'finishedAt': '2026-12-28T01:01:00Z'})
    write_json(os.path.join(folder, name, 'manifest.json'), {'job': name, 'body': {'screenReaderBackend': reader, **(body or {})}, 'captures': entries})


def home(folder, html='<html><body></body></html>', scripts=()):
    """A home with one saved page and its scripts."""
    snapshot = os.path.join(folder, 'home', 'snapshots', 'page-000')
    entries = {}
    for i, (url, mime, text) in enumerate([(ADDRESS, 'text/html', html), *((f'{ADDRESS}{i}.js', 'application/javascript', s) for i, s in enumerate(scripts))]):
        os.makedirs(snapshot, exist_ok=True)
        with open(os.path.join(snapshot, f'f{i}'), 'w', encoding='utf-8') as f: f.write(text)
        entries[f'GET {url}'] = {'status': 200, 'contentType': mime, 'file': f'f{i}'}
    write_json(os.path.join(snapshot, 'index.json'), {'address': ADDRESS, 'path': '/', 'origins': [ADDRESS.rstrip('/')], 'entries': entries})
    write_json(os.path.join(folder, 'home', 'serve.json'), {'pages': [{'port': PORT, 'path': '/', 'address': ADDRESS}]})
    return os.path.join(folder, 'home')


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = temporary.name
        self.records = os.path.join(self.folder, 'records')
        self.jobs = os.path.join(self.records, 't', 'jobs')

    def set_of(self, guidepup, own, folder=None, stamp='1'):
        folder = folder or self.jobs
        job(folder, f'fj-{stamp}-g', GUIDEPUP, guidepup)
        job(folder, f'fj-{stamp}-o', OWN, own)

    def run_explain(self, *args, **page):
        out = os.path.join(self.folder, 'out')
        said = io.StringIO()
        with contextlib.redirect_stdout(said): explain.main([str(PORT), *args, '--records', self.records, '--homes', home(self.folder, **page), '--out', out])
        summary = said.getvalue()
        full, data = summary.strip().split('\n')[-2:]
        with open(full, encoding='utf-8') as f: full_text = f.read()
        with open(data, encoding='utf-8') as f: return json.load(f), full_text, summary

    def unit(self, result, channel):
        return next(u for u in result['units'] if u['channel'] == channel)


class Clock(Case):
    def clock(self, age): return a_record(start=age, transcript=['A page', f'Current Time 0:{age - 1:02d}'])

    def test_a_clock_that_follows_the_start_of_a_channel(self):
        self.set_of([self.clock(a) for a in (5, 8, 11)], [self.clock(a) for a in (20, 23, 26)])
        result, full, _ = self.run_explain('transcript', '1')
        fit = result['units'][0]['time']['channel start']
        self.assertEqual(result['units'][0]['changes as'], 'clock')
        self.assertEqual((fit['fit'], fit['of'], fit['offset s'], fit['reader alone']), (6, 6, 1, 2))
        self.assertNotIn('cannot tell time from the reader', fit)
        self.assertIn('channel start: 6 of 6 follow', full)

    def test_where_the_reader_explains_it_as_well_it_says_so(self):
        self.set_of([self.clock(5)] * 3, [self.clock(20)] * 3)
        result, full, _ = self.run_explain('transcript', '1')
        fit = result['units'][0]['time']['channel start']
        self.assertEqual((fit['fit'], fit['reader alone'], fit['cannot tell time from the reader']), (6, 6, True))
        self.assertIn('cannot tell time from the reader', full)

    def test_a_paced_capture_that_missed_its_pace_is_marked_and_not_counted_as_ours(self):
        self.set_of([self.clock(5)] * 3, [self.clock(20)] * 3)
        late = self.clock(20)
        late['capture']['diagnostics'].append({'event': 'ownPace', 'atMs': 99999, 'checkpoints': [{'event': 'afterStart', 'nth': 1, 'askedAgeMs': 5000, 'ageMs': 20000}]})
        job(os.path.join(self.records, 'other', 'jobs'), 'fj-9-p', OWN, [late], body={'ownPace': {}})
        result, full, _ = self.run_explain('transcript', '1')
        self.assertEqual(result['captures'], {GUIDEPUP: 3, OWN: 3, explain.PACED: 1})
        paced = next(c for c in result['units'][0]['captures'] if c['group'] == explain.PACED)
        self.assertEqual(paced['pace'], ['afterStart  1 was 15.0 s late'])
        self.assertIn('did not hold its pace', full)


BOX = '''<div id="consent_box" role="dialog" aria-label="Newsletter offer"><button id="close_it">Close</button></div>'''
KEYS = """/* document.addEventListener('keydown', function(){ consent_box.focus() }) */
var help = "call document.addEventListener('keydown', consent_box)", slash = /consent_box['"]/, half = 4 / 2;
var box = '%s';
document.addEventListener('keydown',function(e){if(e.key==='Tab'){var t=document.getElementById('consent_box');if(t){e.preventDefault();t.focus()}}},{once:!0});
document.addEventListener('keyup', function (e) { document.querySelector('video').pause() });
""" % BOX.replace('"', '\\"')


class OneTimeListener(Case):
    """The element exists only in a script's string, and its page moves the focus to it at the first Tab, once."""
    def dialog(self):
        stops = ['Close, button, focused', 'Newsletter offer, dialog, focused', 'Next, link, focused']
        focus = [(2100, 'focusin', 'Close'), (2101, 'focusout', 'Close'), (2101, 'focusin', 'Newsletter offer')]
        return a_record(stops=stops, focus=focus, presses=(90, 1000, 2000))

    def plain(self):
        return a_record(stops=['Close, button, focused', 'Next, link, focused'], focus=[(2100, 'focusin', 'Close')], presses=(90, 1000))

    def test_the_listener_and_the_point_where_the_readers_part(self):
        self.set_of([self.plain()] * 3, [self.dialog()] * 3)
        result, _, summary = self.run_explain(scripts=[KEYS])
        unit = next(u for u in result['units'] if u['phrase'] == 'Newsletter offer, dialog, focused')
        code = unit['code']
        self.assertEqual(code['elements'], [{'tag': 'div', 'in': 'a string in a script', 'id': 'consent_box'}])
        self.assertEqual([(p['kind'], p['line'], p.get('once'), p.get('options')) for p in code['places']], [('listener', 4, True, '{once:!0}')])      # not the comment's, not the string's
        self.assertEqual([(p['kind'], p['line']) for p in code['on the whole page']], [('listener', 5)])
        parted = unit['side by side']['first parting']
        self.assertEqual((parted['after'], parted[OWN]), ('focus focusin Close', 'focus focusout Close'))
        own = {item['what']: item['ms'] for item in unit['side by side']['readers'][OWN]['items']}
        self.assertEqual(own['focusin Newsletter offer'] - own['focusin Close'], 1)
        self.assertNotIn('found', unit)
        self.assertIn('line 4 column 9: listener once', summary)

    def test_the_summary_holds_no_page_word_and_no_address(self):
        self.set_of([self.plain()] * 3, [self.dialog()] * 3)
        _, full, summary = self.run_explain(scripts=[KEYS])
        for word in ('Newsletter', 'offer', 'Close', 'made-up', 'example/', 'video'):
            self.assertNotIn(word, summary.replace(self.folder, ''))
        self.assertIn('Newsletter offer', full)


FIGURE = '''<a href="#" class="wide"><div data-ranking-item data-ranking-target="10"><span data-ranking-number>0</span><span>TH</span></div><p>IN TOWN</p></a>
<span class="wide">1</span><span class="wide">2</span><span class="wide">3</span><span class="wide">4</span><span class="wide">5</span><span class="wide">6</span>'''
COUNT = """document.querySelectorAll("[data-ranking-item]").forEach((item) => {
  const number = item.querySelector("[data-ranking-number]");
  const COUNT_MS = 600;
  const count = (to) => { window.requestAnimationFrame(() => { number.textContent = to }) };
  new IntersectionObserver((entries) => { entries.forEach((entry) => count(entry.isIntersecting ? 10 : 0)) }).observe(item);
});
window.addEventListener("resize", () => {});
"""


class CountByScrolling(Case):
    def figure(self, n):
        return a_record(links=[f'{n}TH, IN TOWN, heading, level 3, link'], stops=['10 TH IN TOWN, link, focused'])

    def test_the_count_its_observer_and_the_channel_that_disagrees(self):
        self.set_of([self.figure(1)] * 3, [self.figure(10)] * 3)
        result, full, _ = self.run_explain(html=FIGURE, scripts=[COUNT])
        unit = self.unit(result, 'links')
        places = {(p['kind'], p['line']): p for p in unit['code']['places']}
        self.assertEqual(sorted(places), [('observer', 5), ('timer', 4)])
        self.assertEqual(places[('observer', 5)]['constants'], ['COUNT_MS = 600'])
        self.assertIn('data-ranking-number', places[('observer', 5)]['names'])      # named by its data attribute alone
        self.assertEqual((unit['code']['names dropped'], 'wide' in unit['code']['names']), (['wide'], False))      # seven elements have that class
        self.assertEqual(unit['changes as'], 'count')
        self.assertTrue(unit['readers disagree across channels'])
        self.assertIn("also guidepup, stops: '10 TH IN TOWN, link, focused' in 3", full)

    def test_a_capture_without_key_times_prints_missing(self):
        self.set_of([self.figure(1)] * 3, [self.figure(10)] * 3)
        _, full, _ = self.run_explain('links', '0', html=FIGURE, scripts=[COUNT])
        self.assertIn(moments.NO_KEY_TIMES, full)


class NothingToFind(Case):
    def test_a_unit_with_no_cause_says_so(self):
        self.set_of([a_record(links=['Offer, link'])] * 3, [a_record()] * 3)
        result, full, summary = self.run_explain()
        self.assertEqual([u.get('found') for u in result['units']], [explain.NO_CAUSE])
        for said in (full, summary): self.assertIn(f'{explain.NO_CAUSE}. Looked at: ', said)


class Sets(Case):
    def links(self, *words): return a_record(links=list(words))

    def two_sets(self):
        """The older set, its captures in subfolders, separates the readers on `First`; a newer one on `Second`."""
        self.set_of([self.links('First, link')] * 3, [self.links()] * 3, folder=os.path.join(self.jobs, 'round1'))
        self.set_of([self.links('Second, link')] * 3, [self.links()] * 3, folder=os.path.join(self.records, 'new', 'jobs'), stamp='2')

    def test_the_newest_set_by_default_and_the_one_jobs_names(self):
        self.two_sets()
        result, _, _ = self.run_explain()
        self.assertEqual((result['set'], [u['phrase'] for u in result['units']]), (os.path.join(self.records, 'new', 'jobs'), ['Second, link']))
        result, _, _ = self.run_explain('--jobs', self.jobs)
        self.assertEqual([u['phrase'] for u in result['units']], ['First, link'])
        self.assertEqual(result['captures'], {GUIDEPUP: 6, OWN: 6})      # the other set is further evidence

    def test_void_and_failed_captures_are_not_used(self):
        self.two_sets()
        job(os.path.join(self.records, 'void', 'jobs'), 'fj-9-v', OWN, [self.links()])
        job(os.path.join(self.records, 'loose'), 'fj-9-f', OWN, [a_record(status=500)])
        result, _, _ = self.run_explain()
        self.assertEqual(result['captures'], {GUIDEPUP: 6, OWN: 6})
        self.assertEqual(result['captures that did not succeed'], [f'fj-9-f {PORT} own b1 pass 1'])

    def test_no_set_of_three_a_reader_is_said(self):
        self.set_of([self.links('A, link')], [self.links()])
        with self.assertRaisesRegex(SystemExit, 'no set holds 3'): self.run_explain()

    def test_output_inside_a_checkout_is_refused(self):
        self.two_sets()
        os.makedirs(os.path.join(self.folder, 'out', '.git'))
        with self.assertRaisesRegex(SystemExit, 'inside a git checkout'): self.run_explain()
        self.assertEqual(os.listdir(os.path.join(self.folder, 'out')), ['.git'])

    def test_a_unit_that_fails_is_named_with_its_error(self):
        self.two_sets()
        result, full, _ = self.run_explain('links', '7')
        self.assertEqual(result['units'][0]['error'], 'ValueError: the set has no such unit')
        self.assertIn('failed: ValueError', full)


class Compare(Case):
    def compare(self, *flags):
        """`two_readers compare` over the set, every capture of it counted."""
        self.set_of([a_record(links=['Offer, link'])] * 3, [a_record()] * 3)
        counted = {PORT: {reader: [c for _, c in explain.kept(self.jobs, {PORT}) if c.reader == reader] for reader in (GUIDEPUP, OWN)}}
        out, detail = os.path.join(self.folder, 'report.json'), os.path.join(self.folder, 'compared', 'words.json')
        os.makedirs(os.path.dirname(detail), exist_ok=True)
        errors = io.StringIO()
        with mock.patch.object(records, 'current', return_value={}), mock.patch.object(__main__, 'counted_of', return_value=(counted, [], [])), mock.patch.object(check, 'edge_notice_count', return_value={}), \
             mock.patch.object(__main__.design, 'design', return_value={'compared': [PORT], 'apart': []}), mock.patch.object(__main__.design, 'development_pages'), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
            __main__.main(['compare', self.jobs, '--code', 'c', '--homes', home(self.folder), '--out', out, '--detail', detail, '--records', self.records, *flags])
        return out, os.path.join(self.folder, 'compared', 'explain', str(PORT)), errors.getvalue()

    def test_every_unit_that_separates_the_readers_is_explained_beside_the_detail(self):
        _, folder, errors = self.compare()
        with open(os.path.join(folder, 'links-0.json'), encoding='utf-8') as f: result = json.load(f)
        self.assertEqual([(u['channel'], u['number'], u['phrase']) for u in result['units']], [('links', 0, 'Offer, link')])
        self.assertEqual(errors, '')

    def test_keys_asks_the_comparison_and_explain_to_press_and_without_it_neither_does(self):
        for flags, asked in (((), set()), (('--keys',), {'compare', 'explain'})):
            with self.subTest(flags=flags), mock.patch.object(compare, 'compare', wraps=compare.compare) as compared, mock.patch.object(explain, 'explain', wraps=explain.explain) as explained:
                self.compare(*flags)
                self.assertEqual({name for name, call in (('compare', compared), ('explain', explained)) if call.call_args.kwargs['pressed']}, asked)

    def test_a_unit_explain_fails_on_is_named_and_the_report_is_still_written(self):
        with mock.patch.object(explain, 'explain_unit', side_effect=KeyError('gone')): out, _, errors = self.compare()
        self.assertTrue(os.path.exists(out))
        self.assertIn(f"{PORT} links 0: not explained, KeyError\n", errors)      # no message: it can quote the page


class NoVerdict(Case):
    def test_neither_the_text_nor_the_json_says_whose_the_difference_is(self):
        self.set_of([a_record(links=['A, link'])] * 3, [a_record(links=['B, link'])] * 3)
        result, summary, full = self.run_explain()
        self.assertTrue(result['units'])
        self.assertEqual([u for u in result['units'] if 'class' in u], [])
        for label in ('candidate', 'caused by a reader'):
            self.assertNotIn(label, summary + full)


class Repeated(Case):
    def test_the_key_is_the_one_of_the_units_own_occurrence(self):
        steps = [(100, 'down', 'More, link'), (300, 'down', 'Between'), (700, 'down', 'More, link')]
        said = a_record(transcript=['More, link', 'Between', 'More, link'], steps=steps, presses=(1,))
        self.set_of([a_record(transcript=['More, link', 'Between'])] * 3, [said] * 3)
        result, _, _ = self.run_explain('transcript', '2')
        own = next(c for c in result['units'][0]['captures'] if c['group'] == OWN)
        self.assertEqual(result['units'][0]['time']['key at the unit']['ages'], [5.7, 5.7])
        self.assertEqual([k['age s'] for k in own['keys']], [5.1, 5.3, 5.7])


class Unreadable(Case):
    def test_a_job_folder_that_cannot_be_read_is_left_out_and_named(self):
        self.set_of([a_record(links=['A, link'])] * 3, [a_record()] * 3)
        os.makedirs(os.path.join(self.records, 'broken'))
        with open(os.path.join(self.records, 'broken', 'manifest.json'), 'w') as f: f.write('{"job": ')
        with contextlib.redirect_stderr(io.StringIO()) as errors: result, _, _ = self.run_explain()
        self.assertEqual(result['captures'], {GUIDEPUP: 3, OWN: 3})
        self.assertIn('left out, JSONDecodeError', errors.getvalue())


class Code(unittest.TestCase):
    def test_brackets_inside_strings_templates_comments_and_expressions_are_not_code(self):
        script = page_code.Script("function f(a) { var s = ')}', t = `}${a ? '{' : `)`}(`, r = /[)}]\\//g; // )}\n /* { */ return a / 2 }")
        self.assertEqual(script.functions(), [(script.text.index('f('), len(script.text))])

    def test_the_words_that_name_nothing_are_dropped(self):
        self.assertEqual(page_code.parts('Menu, navigation landmark, list, with 5 items, level 3, \uf004 Pause, link'), ['Menu', 'Pause'])
        self.assertEqual(page_code.parts('control: "Search tabs, button, focused"'), ['Search tabs'])

    def test_a_setting_names_the_code_where_no_element_has_the_label(self):
        with tempfile.TemporaryDirectory() as folder:
            script = "var s = 'touchstart click'; function toggle(o) { el.bind(s, function () { el.html(o.pauseText) }) }"
            found = home(folder, '<html><script type="application/json">{"pauseText":"Pause"}</script></html>', [script])
            saved = page_code.SavedPage(page_code.find_snapshot(PORT, '/', [found]))
            code = saved.for_unit(['\uf004 Pause, link'], set(), False)
        self.assertEqual(code['names'], ['pauseText'])
        self.assertEqual([p['kind'] for p in code['places']], ['listener'])

    def test_one_age_separates_two_states(self):
        found = moments.fit('state', [('guidepup', 100, 'Play'), ('guidepup', 110, 'Play'), ('own', 50, 'Pause'), ('own', 120, 'Play')])
        self.assertEqual((found['fit'], found['of'], found['reader alone']), (4, 4, 3))


class Fits(unittest.TestCase):
    def test_a_value_that_counts_down_follows_the_age(self):
        found = moments.fit('clock', [('own', age, 30 - age) for age in (2, 5, 9, 14)])
        self.assertEqual((found['fit'], found['of'], found['value'], found['offset s']), (4, 4, 'plus', 30))

    def test_captures_of_one_age_are_not_split(self):
        found = moments.fit('state', [('guidepup', 1, 'a'), ('guidepup', 5, 'a'), ('guidepup', 5, 'b'), ('own', 5, 'b')])
        self.assertEqual(found['fit'], 3)


if __name__ == '__main__': unittest.main()
