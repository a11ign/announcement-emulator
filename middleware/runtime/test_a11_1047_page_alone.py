"""A11-1047: a page replayed from its own rows says what it says in the whole recording, so a comparison replays the pages asked for and no other.

The first class needs nothing but Python. The last makes a recording of two small pages, the first of which leaves what it can behind it (a language, a list level, a table cell, keys pressed), and replays it
whole and page by page through NVDA's source, where it is installed: it fails when a page's answer depends on the page before it."""
import json, os, pathlib, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import page_rows, replay
from test_a11_1024_page_speech_state import SCRIPT as TREES
from test_replay import DOWNLOADS, HAVE, PYTHON


def row(kind, **body_and_fields):
    return json.dumps({'k': kind, **body_and_fields}, separators=(',', ':')).encode()


META, READY, DRAINED = row('meta', v=2), row('ready', arrived=1, body={'t': 1}), row('drained', id=1, clock=[9])
TICK = row('tick', arrived=2)
def attached(n): return row('attached', arrived=1, body={'target': str(n)})
def snap(page, port, seq=1): return row('snap', arrived=1, body={'kind': 'snap', 'seq': seq, 't': 1, 'page': page, 'url': f'http://h:{port}/a'})
def closed(page): return row('page', arrived=1, body={'e': 'closed', 't': 1, 'page': page})


def cuts(*rows): return list(page_rows.cuts([META, *rows]))


class Cutting(unittest.TestCase):
    def test_each_page_has_its_attach_and_its_rows_up_to_the_next_pages_first_with_a_drain(self):
        first = [attached(0), snap(0, 18001), TICK, closed(0), attached(1), snap(0, 18001), TICK]      # what a page sends once the next has attached is still its own
        second = [snap(1, 18002, seq=2), closed(1)]
        one, two = cuts(READY, *first, *second, DRAINED)
        self.assertEqual((one.pages, one.ports, one.lines), ((0,), (18001,), [META, READY, *first, page_rows.DRAIN]))
        self.assertEqual((two.pages, two.ports, two.lines), ((1,), (18002,), [META, READY, attached(1), *second, DRAINED]))      # the last keeps the run's own drain

    def test_pages_open_at_once_are_one_cut(self):
        rows = [snap(0, 18001), snap(1, 18002), closed(0), snap(2, 18003), closed(1), closed(2), snap(3, 18004), closed(3)]
        self.assertEqual([(cut.pages, cut.ports) for cut in cuts(*rows)], [((0, 1, 2), (18001, 18002, 18003)), ((3,), (18004,))])

    def test_a_late_row_of_a_closed_page_opens_no_page(self):
        rows = [snap(0, 18001), closed(0), snap(1, 18002), snap(0, 18001), closed(1)]
        self.assertEqual([cut.pages for cut in cuts(*rows)], [(0,), (1,)])

    def test_a_browser_reached_again_numbers_its_pages_anew_and_each_cut_has_its_own_ready(self):
        again = row('ready', arrived=3, body={'t': 3})
        one, two, three = cuts(READY, snap(0, 18001), closed(0), again, snap(0, 18002), closed(0), snap(1, 18003), closed(1))
        self.assertEqual([cut.ports for cut in (one, two, three)], [(18001,), (18002,), (18003,)])
        self.assertEqual([cut.lines[1] for cut in (one, two, three)], [READY, again, again])
        self.assertNotIn(again, one.lines)      # its page was closed: the restart had nothing to tell of it

    def test_a_page_still_open_when_the_browser_is_reached_again_keeps_the_row_that_ends_it(self):
        again = row('ready', arrived=3, body={'t': 3})
        one, _ = cuts(READY, snap(0, 18001), again, snap(0, 18002), closed(0))
        self.assertEqual(one.lines[-2:], [again, page_rows.DRAIN])

    def test_a_recording_that_ends_early_has_no_cut_of_a_page_that_was_open(self):
        self.assertEqual([cut.pages for cut in cuts(snap(0, 18001), closed(0), snap(1, 18002))], [(0,)])

    def test_a_recording_without_the_runtimes_inputs_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'meta'): list(page_rows.cuts([snap(0, 18001)]))


# Two pages, each read, then focused on and typed on. The first leaves behind it what NVDA remembers: German, a list level and a table cell.
PAGES = TREES + r"""
def cells(title, lang, **kw):
    cell = node('cell', node('staticText', name=title + ' cell'), name=title + ' cell', **{'table-id': 1, 'table-rownumber': 2, 'table-columnnumber': 2, 'state': {'focusable': True}})
    item = node('listItem', node('staticText', name='item'), name='item', hierarchicalLevel=2, posInSet=1, setSize=2, state={'focusable': True})
    return tree(title, lang, words(('Guten Tag', 'de-DE') if lang == 'de-DE' else ('Hello there', 'en-US')), node('table', node('row', cell)), node('list', item, state={'focusable': True}), **kw)

def recording(path, *pages):
    rows, t, seq = [{'k': 'meta', 'v': 2, 'sweeps': True}, {'k': 'ready', 'arrived': 1, 'body': {'t': 1000}}], 1000, 0
    def add(kind, **fields): rows.append({'k': kind, 'arrived': t / 1000, **fields, 'clock': [t / 1000] * 4, 'predict': [t / 1000] * 4})
    for n, (title, lang) in enumerate(pages):
        def read(why, **kw):
            add('snap', body=dict(cells(title, lang, **kw), kind='snap', seq=seq, page=n, t=t, why=[why]))
        add('attached', body={'target': str(n), 'browser': 'b'})
        seq += 1; t += 100; read('installed')
        for name in (title + ' cell', 'item'):
            t += 1000
            focused = cells(title, lang, focus=name); node_ = focused['nodes'][focused['focusIx']]
            add('page', body={'e': 'keydown', 't': t, 'url': focused['url'], 'key': 'Tab', 'page': n})
            add('page', body={'e': 'focusin', 't': t + 1, 'url': focused['url'], 'backendNodeId': node_['backendId'], 'tag': 'a', 'page': n})
            seq += 1; t += 100; read('focusin', focus=name)
        t += 1000; add('page', body={'e': 'closed', 't': t, 'page': n})
        for _ in range(3): t += 1000; add('tick')
    add('drained', id=1)
    with open(path, 'w') as f: f.write(''.join(json.dumps(row, separators=(',', ':')) + '\n' for row in rows))

recording(sys.argv[1], ('Erste', 'de-DE'), ('Second', 'en-US'))
"""


def of_page(records, n):
    return [{k: v for k, v in record.items() if k not in ('ms', 'speechMs', 'sweepMs')} for record in records if record.get('page') == n]


def python(*args):
    """A process of the emulator's Python, as `replay.py` is run: each replay in one of its own, so that nothing but the recording's rows can pass from a page to the next."""
    done = subprocess.run([PYTHON, '-I', *args], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1'})
    if done.returncode: raise AssertionError(done.stderr)
    return done.stdout


@unittest.skipUnless(HAVE, f"needs the emulator's virtualenv and NVDA's source ({DOWNLOADS})")
class Alone(unittest.TestCase):
    def test_each_page_alone_says_what_it_says_in_the_whole_recording(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'recording.jsonl')
            python('-c', 'import sys; sys.path.insert(0, ".")\n' + PAGES, path)
            def records(*args): return json.loads(python(str(HERE / 'replay.py'), path, *args).strip().splitlines()[-1])['records']
            whole = records()
            for n in (0, 1):
                with self.subTest(page=n):
                    expected = of_page(whole, n)
                    self.assertTrue({'speech', 'sweep'} <= {record['kind'] for record in expected}, expected)      # there is something to differ
                    self.assertEqual(of_page(records('--page', str(n)), n), expected)


if __name__ == '__main__': unittest.main()
