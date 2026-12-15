"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

The rule of middleware/results/agreement-round-2/rule.md on candidates and DOM readings made up for the purpose."""
import glob, http.server, json, os, subprocess, sys, tempfile, threading, unittest, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import select_round_pages as sr

# a Chromium Playwright installed, and the @playwright/test dom_features.mjs imports: CI's Python job has neither, and skips
CHROMES = sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome')))
DRIVER = os.path.isdir(os.path.join(sr.ROOT, 'middleware/node_modules/@playwright/test'))


def candidate(category, n): return {'url': f'https://{category}{n}.example/', 'category': category, 'why': 'made up'}


def checked(features=(), tab_stops=20, text_fields=1):
    return {'tabStops': tab_stops, 'textFields': text_fields, 'title': 't', 'features': list(features), 'consent': False}


def world(per_category=8, features=None):
    """Candidates in every category, each passing the DOM test, with the features `features(category, place)` names (place is 0 for the first in the rule's order)."""
    candidates = [candidate(c, n) for c in sr.CATEGORIES for n in range(per_category)]
    open_to, _ = sr.in_order(candidates, {})
    checks = {c['url']: checked(features(category, place) if features else sr.FEATURES) for category, listed in open_to.items() for place, c in enumerate(listed)}
    return candidates, open_to, checks


class Order(unittest.TestCase):
    def test_a_category_is_in_the_order_of_the_hash_of_the_address_and_not_of_the_list(self):
        candidates = [candidate('gov', n) for n in range(6)]
        forward, _ = sr.in_order(candidates, {})
        backward, _ = sr.in_order(candidates[::-1], {})
        self.assertEqual(forward, backward)
        self.assertEqual([c['url'] for c in forward['gov']], sorted((c['url'] for c in candidates), key=sr.order))

    def test_two_candidates_on_one_host_are_refused_with_or_without_www(self):
        with self.assertRaisesRegex(ValueError, 'one host'): sr.in_order([candidate('gov', 1), {'url': 'https://www.gov1.example/x', 'category': 'news'}], {})

    def test_a_category_the_rule_does_not_name_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'not a category'): sr.in_order([candidate('sport', 1)], {})


class Excluded(unittest.TestCase):
    def root(self, files):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        for path in (*sr.FITTED_ON, *files):
            full = os.path.join(d.name, path); os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w') as f: f.write(json.dumps(files.get(path, [])))
        return d.name

    def test_the_host_of_an_address_in_any_of_the_files_is_excluded_without_its_www(self):
        root = self.root({'q3/results/corpus.json': [{'url': 'https://WWW.Corpus.example/a'}], 'middleware/results/x/deep/misses.json': {'expected': 'see http://spoken.example/y, link'},
                          'middleware/sample-suite/tests/structure/pages.json': [{'address': 'https://suite.example/'}]})
        hosts = sr.excluded_hosts(root)
        self.assertTrue({'corpus.example', 'spoken.example', 'suite.example', 'tfl.gov.uk'} <= set(hosts), hosts)
        self.assertEqual(hosts['corpus.example'], 'q3/results/corpus.json')

    def test_this_rounds_own_folder_excludes_nothing(self):
        root = self.root({f'{sr.ROUND}/candidates.json': {'candidates': [{'url': 'https://fresh.example/'}]}})
        self.assertNotIn('fresh.example', sr.excluded_hosts(root))

    def test_the_repositorys_own_fitted_pages_are_excluded(self):
        hosts = sr.excluded_hosts()
        self.assertTrue({'w3.org', 'gov.uk', 'sheffield.ac.uk', 'caselaw.nationalarchives.gov.uk', 'en.wikipedia.org'} <= set(hosts))

    def test_a_candidate_on_an_excluded_host_is_rejected_with_where_it_came_from_and_is_not_asked_for(self):
        candidates, _, checks = world()
        sample, rejected, _ = sr.select(candidates, {'gov0.example': 'q3/results/corpus.json'}, {u: c for u, c in checks.items() if u != 'https://gov0.example/'})
        self.assertNotIn('https://gov0.example/', [p['url'] for p in sample])
        self.assertIn('q3/results/corpus.json', next(r['why'] for r in rejected if r['url'] == 'https://gov0.example/'))


class Selection(unittest.TestCase):
    def test_the_first_five_kept_of_each_category_are_taken_with_their_place_and_reason(self):
        candidates, open_to, checks = world()
        first = open_to['gov'][0]['url']
        checks[first] = checked(tab_stops=9)
        checks[open_to['gov'][1]['url']] = {'error': 'net::ERR_NAME_NOT_RESOLVED'}
        sample, rejected, short = sr.select(candidates, {}, checks)
        self.assertEqual(len(sample), 25)
        gov = [p for p in sample if p['category'] == 'gov']
        self.assertEqual([(p['url'], p['order']) for p in gov], [(c['url'], place) for place, c in enumerate(open_to['gov'], 1)][2:7])
        self.assertEqual({p['reason'] for p in sample}, {'quota'})
        whys = {r['url']: r['why'] for r in rejected}
        self.assertIn('fewer than 10 tab stops', whys[first])
        self.assertEqual(next(r['tabStops'] for r in rejected if r['url'] == first), 9)
        self.assertIn('ERR_NAME_NOT_RESOLVED', whys[open_to['gov'][1]['url']])
        self.assertIn('quota', whys[open_to['gov'][7]['url']])
        self.assertEqual(len(sample) + len(rejected), len(candidates))
        self.assertEqual(short, [])

    def test_a_page_of_the_sample_is_read_by_the_corpus_test_and_by_measure(self):
        candidates, _, checks = world()
        sample, _, _ = sr.select(candidates, {}, checks)
        self.assertTrue(all(p['url'] == p['address'] for p in sample))

    def test_a_short_feature_takes_the_next_page_that_has_it_the_categories_in_turn(self):
        # `tables` is only on the sixth and seventh pages of education and news
        candidates, open_to, checks = world(features=lambda category, place: [f for f in sr.FEATURES if f != 'tables'] + (['tables'] if category in ('education', 'news') and place >= 5 else []))
        sample, _, short = sr.select(candidates, {}, checks)
        added = [p for p in sample if p['reason'] != 'quota']
        self.assertEqual([(p['category'], p['order'], p['reason']) for p in added], [('education', 6, 'coverage: tables'), ('news', 6, 'coverage: tables'), ('education', 7, 'coverage: tables')])
        self.assertEqual(short, [])

    def test_a_feature_no_candidate_has_is_recorded_as_short_and_the_rule_is_not_relaxed(self):
        candidates, _, checks = world(features=lambda category, place: ['forms'])
        sample, _, short = sr.select(candidates, {}, checks)
        self.assertEqual(len(sample), 25)
        self.assertEqual(short, ['tables', 'long lists', 'dialogs', 'live regions'])

    def test_coverage_stops_at_thirty_pages(self):
        # every feature is on one page each past the quota of every category, more than thirty could hold
        candidates, _, checks = world(per_category=12, features=lambda category, place: [sr.FEATURES[(sr.CATEGORIES.index(category) + place) % 5]] if place >= 5 else [])
        sample, _, short = sr.select(candidates, {}, checks)
        self.assertEqual(len(sample), sr.MOST)
        self.assertTrue(short)


class LaterRound(unittest.TestCase):
    """Round 3 (A11-612) reads the same rule with its own folder, a quota of six and a cap of thirty-five."""
    ROUND_3 = 'middleware/results/agreement-round-3'

    def root(self, files):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        for path in (*sr.FITTED_ON, *files):
            full = os.path.join(d.name, path); os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'w') as f: f.write(json.dumps(files.get(path, [])))
        return d.name

    def test_a_later_round_excludes_the_pages_and_candidates_of_the_earlier_ones_and_not_its_own(self):
        root = self.root({'middleware/results/agreement-round-1/held-out-pages.json': {'sample': [{'url': 'https://one.example/'}]},
                          'middleware/results/agreement-round-2/candidates.json': {'candidates': [{'url': 'https://two-candidate.example/'}]},
                          'middleware/results/agreement-round-2/held-out-pages.json': {'sample': [{'url': 'https://two.example/'}]},
                          f'{self.ROUND_3}/candidates.json': {'candidates': [{'url': 'https://three.example/'}]}})
        hosts = sr.excluded_hosts(root, self.ROUND_3)
        self.assertTrue({'one.example', 'two.example', 'two-candidate.example'} <= set(hosts), hosts)
        self.assertNotIn('three.example', hosts)

    def test_round_twos_own_folder_still_excludes_nothing_by_default(self):
        root = self.root({'middleware/results/agreement-round-2/candidates.json': {'candidates': [{'url': 'https://two.example/'}]},
                          f'{self.ROUND_3}/candidates.json': {'candidates': [{'url': 'https://three.example/'}]}})
        hosts = sr.excluded_hosts(root)
        self.assertNotIn('two.example', hosts)
        self.assertIn('three.example', hosts)

    def test_the_repositorys_committed_round_two_hosts_are_excluded_from_round_three(self):
        hosts = sr.excluded_hosts(sr.ROOT, self.ROUND_3)
        with open(os.path.join(sr.ROOT, sr.ROUND, 'held-out-pages.json'), encoding='utf-8') as f: pages = [p['url'] for p in json.load(f)['sample']]
        self.assertTrue(pages and all(sr.host_of(p) in hosts for p in pages))

    def test_a_quota_of_six_takes_thirty_pages_and_the_cap_of_thirty_five_stops_coverage(self):
        candidates, _, checks = world(per_category=12, features=lambda category, place: [sr.FEATURES[(sr.CATEGORIES.index(category) + place) % 5]] if place >= 6 else [])
        sample, _, short = sr.select(candidates, {}, checks, 6, 35)
        self.assertEqual(len(sample), 35)
        self.assertEqual(sum(p['reason'] == 'quota' for p in sample), 30)
        self.assertEqual([sum(p['category'] == c and p['reason'] == 'quota' for p in sample) for c in sr.CATEGORIES], [6] * 5)
        self.assertTrue(short)      # five more pages cannot give five features three pages each: the cap holds, and the shortfall is recorded

    def test_the_defaults_are_round_twos_five_and_thirty(self):
        candidates, _, checks = world(per_category=12)
        self.assertEqual(len(sr.select(candidates, {}, checks)[0]), 25)

    def test_a_round_folder_is_found_from_the_root_from_middleware_or_as_an_absolute_path(self):
        want = 'middleware/results/agreement-round-2'
        self.assertEqual(sr.round_dir_of(os.path.join(sr.ROOT, want)), want)
        self.assertEqual(sr.round_dir_of(want), want)
        with self.assertRaisesRegex(ValueError, 'no round folder'): sr.round_dir_of('results/no-such-round')

    def test_the_rule_the_sample_names_is_the_rounds_own(self):
        self.assertEqual(sr.rule_of(self.ROUND_3), 'results/agreement-round-3/rule.md')
        self.assertEqual(sr.rule_of(sr.ROUND), 'results/agreement-round-2/rule.md')


class Redirects(unittest.TestCase):
    """A11-626: a page is listed under its final address, and a candidate that redirects away is dropped. No network: `resolve` is a lookup."""
    def run_select(self, nominated, finals, excluded=None, checks=None):
        """select() on `nominated` (a list of (address, category)), with `finals` ({address: final}); every kept page passes the DOM test unless `checks` says otherwise."""
        candidates = [{'url': u, 'category': c, 'why': 'made up'} for u, c in nominated]
        asked = []
        def resolve(address): asked.append(address); return finals.get(address, address)
        seen = set()
        class Checks(dict):
            def __missing__(self, address): seen.add(address); return checked()
        got = sr.select(candidates, excluded or {}, Checks(checks or {}), resolve=resolve)
        return got, asked, seen

    def test_a_www_to_apex_redirect_is_kept_under_its_final_address_and_the_nominated_one_is_kept_beside_it(self):
        (sample, rejected, _), _, seen = self.run_select([('https://www.news1.example/', 'news')], {'https://www.news1.example/': 'https://news1.example/'})
        self.assertEqual([(p['url'], p['address'], p['candidate']) for p in sample], [('https://news1.example/', 'https://news1.example/', 'https://www.news1.example/')])
        self.assertEqual((rejected, seen), ([], {'https://news1.example/'}))

    def test_a_redirect_to_another_host_is_dropped_with_the_final_address_and_its_dom_is_never_read(self):
        (sample, rejected, _), _, seen = self.run_select([('https://www.shop1.example/', 'commerce')], {'https://www.shop1.example/': 'https://global.shop1.example/'})
        self.assertEqual((sample, seen), ([], set()))
        self.assertEqual(rejected, [{'url': 'https://www.shop1.example/', 'category': 'commerce', 'final': 'https://global.shop1.example/', 'why': 'redirects to https://global.shop1.example/: another host'}])

    def test_a_redirect_to_another_path_of_the_host_is_dropped(self):
        (sample, rejected, _), _, seen = self.run_select([('https://www.shop2.example/', 'commerce')], {'https://www.shop2.example/': 'https://www.shop2.example/store/shop2/storefront'})
        self.assertEqual((sample, seen), ([], set()))
        self.assertIn('another page of its site', rejected[0]['why'])

    def test_what_the_fleet_does_not_count_as_another_page_is_kept(self):
        for final in ('https://www.a.example/index.html', 'https://www.a.example', 'https://a.example/index', 'http://a.example/?utm=1#top', 'https://A.example/'):
            with self.subTest(final=final):
                (sample, rejected, _), _, _ = self.run_select([('https://www.a.example/', 'gov')], {'https://www.a.example/': final})
                self.assertEqual((len(sample), rejected), (1, []))
        self.assertTrue(sr.same_path('/a/b.HTM', '/a/b/'))
        self.assertFalse(sr.same_path('/a/b', '/a/c'))

    def test_the_order_is_that_of_the_nominated_address_whatever_the_final_one(self):
        nominated = [(f'https://www.gov{n}.example/', 'gov') for n in range(6)]
        by_nominated = sorted((u for u, _ in nominated), key=sr.order)
        finals = {u: u.replace('www.', '') for u, _ in nominated}      # the apex addresses, which the hash orders differently
        self.assertNotEqual(sorted(finals, key=lambda u: sr.order(finals[u])), by_nominated)
        (sample, _, _), _, _ = self.run_select(nominated, finals)
        self.assertEqual([p['candidate'] for p in sample], by_nominated[:5])
        self.assertEqual([p['order'] for p in sample], [1, 2, 3, 4, 5])

    def test_a_final_host_that_is_an_excluded_host_is_dropped_with_the_exclusions_reason(self):
        (sample, rejected, _), _, _ = self.run_select([('https://www.news2.example/', 'news')], {'https://www.news2.example/': 'https://fitted.example/'}, {'fitted.example': 'q3/results/corpus.json'})
        self.assertEqual(sample, [])
        self.assertIn('q3/results/corpus.json', rejected[0]['why'])
        self.assertIn('redirects to https://fitted.example/', rejected[0]['why'])

    def test_a_candidate_that_cannot_be_resolved_is_dropped_and_says_why(self):
        def resolve(address): raise OSError('timed out')
        sample, rejected, _ = sr.select([{'url': 'https://www.gone.example/', 'category': 'gov'}], {}, {}, resolve=resolve)
        self.assertEqual((sample, [r['why'] for r in rejected]), ([], ['not resolved: timed out']))

    def test_the_place_is_in_the_order_of_the_nominated_candidates_a_dropped_one_included(self):
        nominated = [(f'https://www.gov{n}.example/', 'gov') for n in range(6)]
        second = sorted((u for u, _ in nominated), key=sr.order)[1]
        (sample, _, _), _, _ = self.run_select(nominated, {second: 'https://global.example/'})
        self.assertEqual([p['order'] for p in sample], [1, 3, 4, 5, 6])

    def test_where_a_candidate_was_sent_does_not_exclude_that_host_from_a_later_round(self):
        root = Excluded.root(self, {'middleware/results/agreement-round-4/held-out-pages.json': {'sample': [{'url': 'https://kept.example/'}], 'rejected': [
            {'url': 'https://www.shop.example/', 'final': 'https://global.shop.example/', 'why': 'redirects to https://global.shop.example/: another host'}]}})
        hosts = sr.excluded_hosts(root, 'middleware/results/agreement-round-5')
        self.assertIn('kept.example', hosts)
        self.assertIn('shop.example', hosts)
        self.assertNotIn('global.shop.example', hosts)

    def test_the_whole_rule_resolves_each_candidate_once_and_reads_each_final_address_once(self):
        candidates = [candidate(c, n) for c in sr.CATEGORIES for n in range(7)]
        finals = {candidates[0]['url']: 'https://www.gov0.example/index.html'}
        asked, read = [], []
        def resolve(address): asked.append(address); return finals.get(address, address)
        def read_page(address): read.append(address); return checked()
        sample, rejected, _, redirects = sr.run(candidates, {}, resolve, read_page)
        self.assertEqual(sorted(asked), sorted(c['url'] for c in candidates))
        self.assertEqual(len(read), len(set(read)))
        self.assertEqual((len(sample) + len(rejected), redirects), (len(candidates), {'kept': 1, 'dropped': 0}))

    def test_every_candidate_is_asked_once_and_an_excluded_host_is_not_asked(self):
        (_, _, _), asked, _ = self.run_select([('https://www.news3.example/', 'news'), ('https://fitted2.example/', 'gov')], {}, {'fitted2.example': 'x'})
        self.assertEqual(asked, ['https://www.news3.example/'])

    def test_the_counts_are_the_kept_under_another_address_and_the_dropped_for_a_redirect(self):
        candidates = [candidate('news', n) for n in range(5)]
        finals = {candidates[0]['url']: 'https://www.news0.example/', candidates[1]['url']: 'https://news1.example/other', candidates[2]['url']: 'https://elsewhere.example/', candidates[3]['url']: 'https://news3.example/index.html'}
        open_to, _ = sr.in_order(candidates, {})
        followed, rejected, counts = sr.follow(open_to, {}, lambda a: finals.get(a, a))
        self.assertEqual(counts, {'kept': 2, 'dropped': 2})
        self.assertEqual(sorted(c['url'] for c in followed['news']), sorted(['https://www.news0.example/', 'https://news3.example/index.html', candidates[4]['url']]))
        self.assertEqual(len(rejected), 2)

    def test_a_resolved_file_that_misses_a_candidate_fails_and_names_it(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'resolved.json')
            with open(path, 'w') as f: json.dump({'https://a.example/': 'https://a.example/'}, f)
            self.assertEqual(sr.load_resolved(path, ['https://a.example/']), {'https://a.example/': 'https://a.example/'})
            with self.assertRaisesRegex(ValueError, r'does not resolve: https://b\.example/, https://c\.example/'): sr.load_resolved(path, ['https://a.example/', 'https://b.example/', 'https://c.example/'])

    def test_resolving_from_this_machine_follows_redirects_and_a_failure_is_raised_from_the_lookup(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/start': self.send_response(302); self.send_header('Location', '/end'); self.end_headers()
                else: self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
            def log_message(self, *args): pass
        server = http.server.HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        base = f'http://127.0.0.1:{server.server_port}'
        lookup = sr.resolve_all([f'{base}/start', 'http://127.0.0.1:1/'], 2, lambda a: sr.resolve_address(a, timeout=5))
        self.assertEqual(lookup(f'{base}/start'), f'{base}/end')
        with self.assertRaises(OSError): lookup('http://127.0.0.1:1/')

    def test_round_fours_six_lost_pages_three_are_kept_at_their_apex_address_and_three_are_dropped(self):
        with open(os.path.join(HERE, 'fixtures/round-4-redirects.json'), encoding='utf-8') as f: six = json.load(f)['candidates']
        self.assertEqual(len(six), 6)
        finals = {c['url']: c['final'] for c in six}
        (sample, rejected, _), _, _ = self.run_select([(c['url'], c['category']) for c in six], finals)
        self.assertEqual({p['candidate']: p['url'] for p in sample}, {'https://www.slate.com/': 'https://slate.com/', 'https://www.time.com/': 'https://time.com/', 'https://www.duckduckgo.com/': 'https://duckduckgo.com/'})
        self.assertEqual(sorted(r['url'] for r in rejected), ['https://www.aldi.us/', 'https://www.eddiebauer.com/', 'https://www.llbean.com/'])
        self.assertTrue(all(r['why'].startswith('redirects to ') for r in rejected))


class RuleTemplate(unittest.TestCase):
    def test_the_template_says_a_url_mismatch_is_not_retried_and_the_script_names_the_template(self):
        with open(os.path.join(HERE, 'rule-template.md'), encoding='utf-8') as f: text = f.read()
        self.assertIn('is not retaken', text)
        self.assertIn('not the page requested', text)
        self.assertIn('rule-template.md', sr.__doc__)


class Check(unittest.TestCase):
    def test_a_page_that_fails_the_dom_test_is_not_read_for_its_features(self):
        asked = []
        def read(script, address, chrome): asked.append(script); return {'tabStops': 3, 'textFields': 0, 'title': 't'}
        self.assertEqual(sr.refusal(sr.check('https://a.example/', 'chrome', read)), 'fewer than 10 tab stops or no text field')
        self.assertEqual(asked, ['dom_check.mjs'])

    def test_a_page_that_passes_holds_both_readings(self):
        def read(script, address, chrome): return {'tabStops': 30, 'textFields': 1, 'title': 't'} if script == 'dom_check.mjs' else {'features': ['forms'], 'consent': True}
        got = sr.check('https://a.example/', 'chrome', read)
        self.assertEqual((got['tabStops'], got['features'], got['consent']), (30, ['forms'], True))

    def test_a_failed_node_run_says_its_error_and_not_the_node_version_printed_last(self):
        stderr = 'file:///x.mjs:9\n  await page.goto(address);\n\n\x1b[31mpage.goto: Timeout 60000ms exceeded.\x1b[0m\n    at file:///x.mjs:9\n\nNode.js v24.21.0\n'
        self.assertEqual(sr.failure(stderr), 'page.goto: Timeout 60000ms exceeded.')

    def test_a_page_that_cannot_be_opened_says_why_in_one_line(self):
        def read(script, address, chrome): raise RuntimeError('page.goto: net::ERR_FAILED\nCall log:')
        self.assertEqual(sr.check('https://a.example/', 'chrome', read), {'error': 'page.goto: net::ERR_FAILED'})


@unittest.skipUnless(CHROMES and DRIVER, 'no Chromium of Playwright\'s, or no @playwright/test in middleware/')
class Features(unittest.TestCase):
    def read(self, html):
        address = 'data:text/html,' + urllib.parse.quote(html)
        done = subprocess.run(['node', os.path.join(HERE, 'dom_features.mjs'), address, CHROMES[-1]], capture_output=True, text=True, timeout=120, cwd=os.path.join(sr.ROOT, 'middleware'), check=True)
        return json.loads(done.stdout)

    def test_each_feature_and_a_consent_notice_are_read_from_the_dom(self):
        got = self.read('<table><tr><th>a</th></tr></table><input><select></select><textarea></textarea><ul>' + '<li>x</li>' * 50 + '</ul><dialog></dialog><div aria-live="polite"></div>'
                        '<div>We use cookies. <button>Accept</button></div>')
        self.assertEqual((got['features'], got['consent']), (list(sr.FEATURES), True))

    def test_what_falls_short_is_not_a_feature_and_a_footers_cookie_link_is_not_a_notice(self):
        got = self.read('<table><tr><td>a</td></tr></table><input><input type="hidden"><input type="submit"><ul>' + '<li>x</li>' * 49 + '</ul><main><button>Search</button></main><footer><a href="/c">Cookies</a></footer>')
        self.assertEqual((got['features'], got['consent']), ([], False))


if __name__ == '__main__': unittest.main()
