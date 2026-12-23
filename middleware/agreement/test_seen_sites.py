"""A11-908. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_seen_sites.py'   (from the repository root)"""
import contextlib, io, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seen_sites as seen


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


class Sites(unittest.TestCase):
    def test_the_site_is_the_registrable_domain_and_the_shorter_one_where_in_doubt(self):
        for host, site in (('www.example.org', 'example.org'), ('news.bbc.co.uk', 'bbc.co.uk'), ('a.b.gov.au', 'b.gov.au'), ('city.on.ca', 'on.ca'), ('co.uk', 'co.uk'), ('WWW.Hel.FI.', 'hel.fi')):
            self.assertEqual(seen.site_of(host), site, host)

    def test_addresses_and_own_names_are_no_site(self):
        for host in ('192.168.1.1', '::1', 'capture-host', 'localhost', 'box.local', 'agents.tail1.ts.net'): self.assertTrue(seen.no_site(host), host)
        self.assertFalse(seen.no_site('example.org'))


class Excluded(unittest.TestCase):
    def setUp(self):
        self.root, self.home = tempfile.mkdtemp(prefix='ae-seen-'), tempfile.mkdtemp(prefix='ae-home-')
        for path in seen.rounds.FITTED_ON: write(os.path.join(self.root, path), [])
        write(os.path.join(self.root, 'middleware/agreement/banner_state.py'), '')
        self.exam = os.path.join(self.root, 'middleware/results/production-exam-7')
        write(os.path.join(self.root, 'middleware/results/production-exam-6/candidates.json'), {'candidates': [{'url': 'https://six.example/'}]})
        write(os.path.join(self.root, 'middleware/results/x/plans.json'), {'https://key.example/a': 1})
        write(os.path.join(self.root, 'middleware/results/x/resolved.json'), {'final': 'https://final.example/'})
        write(os.path.join(self.root, 'q3/results/run/corpus.json'), ['https://q3.example/'])
        write(os.path.join(self.exam, 'candidates.json'), ['https://own.example/'])
        write(os.path.join(self.home, 'dev-loop/dev-pages.json'), ['https://saved.example/', 'http://192.168.0.9:18000/', 'http://capture-host:18000/'])
        write(os.path.join(self.home, 'dev-loop/report.json'), ['https://report.example/'])
        write(os.path.join(self.home, 'production-exam-7/pages.json'), ['https://own-home.example/'])

    def test_every_source_is_read_and_the_exams_own_folders_are_not(self):
        found = seen.excluded(self.root, self.exam, self.home)
        for host in ('six.example', 'key.example', 'final.example', 'q3.example', 'saved.example'): self.assertIn(host, found)
        for host in ('own.example', 'own-home.example', 'report.example', '192.168.0.9', 'capture-host'): self.assertNotIn(host, found)
        self.assertEqual(found['six.example'], 'middleware/results/production-exam-6/candidates.json')
        self.assertEqual(found['saved.example'], '~/.local/share/a11ign/dev-loop/dev-pages.json')


class Written(unittest.TestCase):
    def test_an_address_is_found_however_it_is_written(self):
        for text in ('"see https://seen.example, then"', '"HTTPS://seen.example/"', '"https:\\/\\/seen.example\\/"', '"(https://seen.example]"', 'https://www.seen.example; more'):
            self.assertIn('seen.example', seen.hosts_in(text), text)
        self.assertIn('m\u00fcller.example', seen.hosts_in('"https://m\\u00fcller.example/"'))

    def test_an_earlier_exams_list_still_excludes_its_bare_hosts(self):
        root, home = tempfile.mkdtemp(prefix='ae-seen-'), tempfile.mkdtemp(prefix='ae-home-')
        for path in seen.rounds.FITTED_ON: write(os.path.join(root, path), [])
        write(os.path.join(root, 'middleware/agreement/banner_state.py'), '')
        write(os.path.join(root, 'middleware/results/production-exam-7/excluded-hosts.json'), {'tidied.example': '~/somewhere'})
        self.assertIn('tidied.example', seen.excluded(root, os.path.join(root, 'middleware/results/production-exam-8'), home))

    def test_a_saved_homes_folder_that_is_not_there_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit): seen.main(['write', 'x', os.path.join(tempfile.mkdtemp(), 'o.json'), '--home', '/no/such/folder'])


class Check(unittest.TestCase):
    def run_check(self, urls):
        d = tempfile.mkdtemp(prefix='ae-check-')
        write(os.path.join(d, 'c.json'), {'candidates': [{'url': u} for u in urls]})
        write(os.path.join(d, 'e.json'), {'shop.seen.example': 'somewhere'})
        with contextlib.redirect_stdout(io.StringIO()) as out: status = seen.main(['check', os.path.join(d, 'c.json'), os.path.join(d, 'e.json')])
        return status, out.getvalue()

    def test_unseen_distinct_sites_pass(self):
        self.assertEqual(self.run_check(['https://one.example/', 'https://two.example/'])[0], 0)

    def test_another_host_of_an_excluded_site_fails(self):
        status, said = self.run_check(['https://www.seen.example/'])
        self.assertEqual(status, 1); self.assertIn('shop.seen.example', said)

    def test_a_candidate_with_no_host_to_read_fails(self):
        self.assertEqual(self.run_check(['seen.example/page'])[0], 1)

    def test_two_candidates_of_one_site_fail(self):
        status, said = self.run_check(['https://a.one.example/', 'https://b.one.example/'])
        self.assertEqual(status, 1); self.assertIn('2 candidates', said)


if __name__ == '__main__': unittest.main()
