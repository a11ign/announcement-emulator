"""A11-1155: walk_times.py over a made recording and made reports: each part of a walk is put where it belongs, and two readings' lists are told apart."""
import base64, contextlib, gzip, io, json, pathlib, sys, tempfile, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import walk_times


def page(arrived, e, **body): return {'k': 'page', 'arrived': arrived, 'body': {'e': e, 'page': 0, 'id': 'call', **body}}
def swept(arrived): return {'k': 'swept', 'arrived': arrived, 'taken': 1}
def snap(start, ms, why, taken): return {'k': 'snap', 'arrived': start + ms / 1000, 'clock': [taken], 'body': {'t': round(start * 1000), 'ms': ms, 'page': 0, 'why': [why], 'url': 'http://host:18100/'}}


# a call at 10, a moved scroll that meets a read under way, then one that moved nothing, then a moved one whose tree never comes
ROWS = [page(10, 'asked-lists'), swept(12), snap(12.5, 2000, 'mutation', 14.5), page(13, 'asked-scrolled', moved=True, still=False), snap(15, 1000, 'asked-scrolled', 16.5),
        swept(18), page(18.25, 'asked-scrolled', moved=False), swept(19), page(20, 'asked-scrolled', moved=True)]


class TheTimes(unittest.TestCase):
    def test_the_read_a_scroll_asked_for_is_not_one_under_way_though_its_time_is_rounded_down(self):
        rows = [snap(9, 100, 'mutation', 9.1), page(10, 'asked-lists'), swept(11), page(12.0004, 'asked-scrolled', moved=True), snap(12.0, 1000, 'asked-scrolled', 13)]
        self.assertEqual(walk_times.walk_times(rows)[18100]['met'], 0)

    def test_each_part_of_a_walk_is_counted_where_it_belongs(self):
        found = walk_times.walk_times(ROWS)[18100]
        self.assertEqual({key: found[key] for key, _ in walk_times.PARTS},
                         {'span': 10, 'firstQuestion': 2, 'movedScroll': 2, 'readWait': 2, 'read': 1, 'takenUp': 0.5, 'sweeperAfterTree': 1.5, 'stillScroll': 0.25, 'sweeperAfterStill': 0.75})
        self.assertEqual({key: found[key] for key, _ in walk_times.COUNTS}, {'scrolls': 3, 'moved': 2, 'met': 1, 'unanswered': 1, 'neverStill': 1, 'reads': 2})

    def test_a_tree_that_came_after_the_next_question_is_not_the_answer_to_the_scroll_before_it(self):
        rows = [page(10, 'asked-lists'), swept(11), page(12, 'asked-scrolled', moved=True), swept(13), page(14, 'asked-scrolled', moved=True), snap(15, 1000, 'asked-scrolled', 16)]
        found = walk_times.walk_times([snap(9, 100, 'mutation', 9.1), *rows])[18100]
        self.assertEqual((found['unanswered'], found['read']), (1, 1))

    def test_the_scrolls_of_one_list_are_each_timed_from_the_one_before_and_read_for_once(self):
        rows = [page(10, 'asked-lists'), swept(11), page(12, 'asked-scrolled', moved=True, more=True), page(13, 'asked-scrolled', moved=True, more=True),
                page(14, 'asked-scrolled', moved=True), snap(14, 1000, 'asked-scrolled', 15)]
        found = walk_times.walk_times(rows)[18100]
        self.assertEqual((found['stillScroll'], found['sweeperAfterStill'], found['movedScroll'], found['moved'], found['scrolls']), (2, 0, 1, 1, 3))

    def test_the_recordings_of_a_pass_are_read_by_build_and_the_ticks_passed_over(self):
        with tempfile.TemporaryDirectory() as folder:
            batch = pathlib.Path(folder, '160.0.1', 'batches', 'pages-000'); batch.mkdir(parents=True)
            with gzip.open(batch / 'recording-1.jsonl.gz', 'wt') as f:
                f.write('{"k":"tick" not read at all\n' + ''.join(json.dumps(row, separators=(',', ':')) + '\n' for row in ROWS))
            found = walk_times.times([folder])
            self.assertEqual(list(found), [('160.0.1', 18100)])
            self.assertIn('| span (call to last scroll) | 10 |', walk_times.times_lines(found))
            self.assertEqual(walk_times.times([folder], ports={1}), {})


def reading(folder, name, lists):
    """A pass folder with one build's report of one page whose `asked` sweep lists `lists`."""
    sweeps = [{'trigger': 'load', 'lists': {}}] + ([{'trigger': 'asked', 'lists': lists}] if lists is not None else [])
    body = base64.b64encode(json.dumps({'sweeps': sweeps}).encode()).decode()
    attachment = {'name': walk_times.PREDICTION, 'contentType': 'application/json', 'body': body}
    spec = {'title': walk_times.replay.WALK + 'http://host:18100/', 'tests': [{'results': [{'attachments': [attachment]}]}]}
    path = pathlib.Path(folder, name, '160.0.1'); path.mkdir(parents=True)
    (path / 'report.json').write_text(json.dumps({'suites': [{'specs': [spec]}]}))
    return str(pathlib.Path(folder, name))


class TheLists(unittest.TestCase):
    def compared(self, a, b):
        with tempfile.TemporaryDirectory() as folder:
            out = io.StringIO()
            with contextlib.redirect_stdout(out): status = walk_times.main(['lists', reading(folder, 'a', a), reading(folder, 'b', b)])
            return status, out.getvalue()

    def test_the_same_units_in_the_same_order_are_the_same(self):
        status, said = self.compared({'links': ['one', 'two']}, {'links': ['one', 'two']})
        self.assertEqual((status, said), (0, '160.0.1 18100: same, 2 units in 1 lists\n'))

    def test_a_difference_is_told_by_place_and_never_by_the_text(self):
        status, said = self.compared({'links': ['secret', 'two']}, {'links': ['secret', 'other']})
        self.assertEqual((status, said), (1, '160.0.1 18100: links 2 and 2 units, first differ at 1\n'))

    def test_two_readings_of_no_page_are_not_called_the_same(self):
        self.assertEqual(walk_times.compare({}, {}), (['no page was read on either side'], False))

    def test_a_page_with_no_asked_sweep_on_one_side_is_a_difference(self):
        self.assertEqual(self.compared({'links': []}, None), (1, '160.0.1 18100: no `asked` lists on b\n'))


if __name__ == '__main__': unittest.main()
