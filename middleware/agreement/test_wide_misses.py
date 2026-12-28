"""The wide set's misses by rule, over all batches (A11-1052)."""
import contextlib, io, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wide_misses       # noqa: E402

BUILD = '160.0.8195.19'


def unit(port, fleet='A, link', ours='A, link', channel='stops', in_figure=True, verdict=None):
    return {'port': port, 'channel': channel, 'fleet_text_1': fleet, 'foresay_text': ours, 'same_control': True, 'fleet_says_off_screen': False, 'foresay_says_off_screen': False,
            'in_figure': in_figure, 'whose': None if fleet == ours else 'foresay', 'verdict': verdict or ('agree' if fleet == ours else 'miss'), 'build': BUILD}


def unavailable(port):
    """A miss on `field-unavailable`."""
    return unit(port, 'A, button, unavailable', 'A, button')


def clickable(port):
    return unit(port, 'A, clickable', 'A')


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(value if isinstance(value, str) else json.dumps(value))


def home(root, batch, pages, units):
    """A scored batch home. `pages` is {port: (category, builder)}."""
    folder = os.path.join(root, batch)
    live = {port: f'https://site-{port}.example/' for port in pages}
    write(os.path.join(folder, 'accepted.json'), {'sample': [{'url': f'http://capture-host:{port}/secret', 'live': live[port], 'category': category} for port, (category, _) in pages.items()]})
    write(os.path.join(folder, f'learn-{batch}.json'), {'sample': [{'url': live[port], 'category': category, 'builder': builder} for port, (category, builder) in pages.items()]})
    write(os.path.join(folder, 'units', 'units.jsonl'), ''.join(json.dumps(u) + '\n' for u in units))
    rows = [{'address': f"http://capture-host:{u['port']}/secret", 'channel': u['channel'], 'i': i, 'ok': u['verdict'] == 'agree', 'kind': 'fleet-vs-passive' if u['in_figure'] else u['verdict']} for i, u in enumerate(units)]
    write(os.path.join(folder, 'score', 'frozen', 'work', 'held-out', BUILD, 'devtools-linux', 'agreement.json'), {'rows': rows})
    return folder


class TwoBatches(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        # clickable: many units on one site. field-unavailable: one unit on each of five sites, over both batches.
        a = {port: ('government', 'Drupal') for port in (19201, 19202, 19203)}
        b = {port: ('commerce', 'Shopify') for port in (19401, 19402, 19403)}
        self.homes = {'a': home(self.root, 'a', a, [unavailable(19201), unavailable(19202), unavailable(19203), *[clickable(19201)] * 9, unit(19202), unit(19202, in_figure=False, verdict='fleet-differs')]),
                      'b': home(self.root, 'b', b, [unavailable(19401), unavailable(19402), unit(19403, 'x', 'y'), unit(19403)])}
        self.text, self.covered = wide_misses.report(self.homes)

    def lines(self, heading):
        return self.text.split(f'## {heading}')[1].split('\n## ')[0].strip().splitlines()

    def test_the_rules_are_in_the_order_of_their_sites_and_one_site_rules_are_last_and_marked(self):
        self.assertEqual(self.lines('Misses by rule')[2:], [
            '| field-unavailable | 5 | 5 | 3 | 33.3% |', '| clickable (one site) | 9 | 1 | 9 | 60.0% |', '| name (one site) | 1 | 1 | 1 | 6.7% |',
            '| no rule found | 0 | 0 | 0 | 0.0% |', '| all misses | 15 | 6 | 12 | 100.0% |'])
        self.assertEqual(self.lines('Whose the missed units are')[2:], ['| foresay | 15 |'])

    def test_a_unit_left_out_of_the_figure_is_counted_as_not_compared(self):
        self.assertEqual(self.lines('Not compared')[2:], ['| fleet-differs | 1 | 1 |', '| all not compared | 1 | 1 |'])

    def test_only_a_rule_on_five_sites_is_split_by_category_and_builder_beside_the_pages_of_each(self):
        self.assertEqual(self.lines('By category')[-4:], ['| category | pages | field-unavailable |', '| --- | --- | --- |', '| commerce | 3 | 2 |', '| government | 3 | 3 |'])
        self.assertEqual(self.lines('By page builder')[-2:], ['| Drupal | 3 | 3 |', '| Shopify | 3 | 2 |'])

    def test_the_figure_comes_with_its_coverage_over_both_batches(self):
        self.assertIn('2 of 17 units in the figure agreed (11.76%); 17 of 18 units are in the figure (94.44% coverage).', self.text)
        self.assertIn('6 pages scored, one a site; 6 of them hold a miss.', self.text)

    def test_a_batch_with_no_scored_reading_stops_the_count(self):
        os.remove(os.path.join(self.homes['b'], 'score', 'frozen', 'work', 'held-out', BUILD, 'devtools-linux', 'agreement.json'))
        with self.assertRaisesRegex(SystemExit, 'batch b holds no scored reading'):
            wide_misses.report(self.homes)

    def test_a_home_whose_files_disagree_stops_the_count_without_naming_the_page(self):
        learn = os.path.join(self.homes['a'], 'learn-a.json')
        units = os.path.join(self.homes['b'], 'units', 'units.jsonl')
        with open(units, 'a', encoding='utf-8') as f: f.write(json.dumps(unit(19999)) + '\n')
        with self.assertRaises(SystemExit) as stray: wide_misses.report(self.homes)
        write(learn, {'sample': []})
        with self.assertRaises(SystemExit) as unlisted: wide_misses.report(self.homes)
        self.assertIn('batch b has units of a page that is not among its pages read', str(stray.exception))
        self.assertIn('batch a has a page read that its learning list does not hold', str(unlisted.exception))
        for named in ('19999', '1920', 'example'): self.assertNotIn(named, str(stray.exception) + str(unlisted.exception))

    def test_nothing_printed_or_written_names_a_page(self):
        written = self.text + json.dumps(self.covered)
        for named in ('capture-host', 'example', 'secret', '1920', '1940'):
            self.assertNotIn(named, written)

    def test_the_command_writes_the_coverage_and_prints_the_tables(self):
        out, printed = os.path.join(self.root, 'coverage.json'), io.StringIO()
        with contextlib.redirect_stdout(printed): code = wide_misses.main([out, *(f'{name}={folder}' for name, folder in self.homes.items())])
        self.assertEqual((code, printed.getvalue()), (0, self.text))
        with open(out, encoding='utf-8') as f: self.assertEqual(json.load(f), self.covered)


if __name__ == '__main__': unittest.main()
