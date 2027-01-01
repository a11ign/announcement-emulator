"""A11-1232: a name or description taken by a relation from what holds a failed video has Chromium 159's `Unable to play media.` in it, and so has the name the browser is asked for at a focus (media_notice.py).

`fixtures/a11-1232/media-relations-{159,160}.json.gz` are one DevTools read each of sample-suite/pages/a11-1232/media-relations.html (read.py there). The words expected are 159's own."""
import gzip, json, pathlib, unittest

import axtree, media_notice
from predictor.names import named_on_focus

FIXTURES = pathlib.Path(__file__).resolve().parent / 'fixtures' / 'a11-1232'
NOTICE = 'Unable to play media.'


def convert(build):
    with gzip.open(FIXTURES / f'media-relations-{build}.json.gz', 'rt') as f: return axtree.Converter().convert(json.load(f))


def by_id(snap): return {n['htmlId']: n for n in snap['nodes'] if n.get('htmlId')}


def words(snap, key): return {ident: node.get(key) for ident, node in by_id(snap).items() if node.get(key)}


def on_focus(build, browsers_name):
    """The name of the focused section, where the browser answered `browsers_name`."""
    snap = convert(build)
    section = by_id(snap)['section']
    return named_on_focus(snap, section, {'axName': browsers_name, 'backendNodeId': section['backendId']})


class ByRelation(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.old, cls.new = convert(159), convert(160)

    def test_names_taken_from_a_label_and_from_labelledby(self):
        names = words(self.new, 'name')
        expected = {'by-label': f'Watch {NOTICE} first', 'wrapped': f'Around {NOTICE}', 'by-labelledby': f'Play {NOTICE} now', 'by-two': f'Chapter one {NOTICE} extras', 'by-the-video': NOTICE,
                    'untouched': 'Only words', 'playable': 'Sound Playable on'}
        self.assertEqual({ident: names.get(ident) for ident in expected}, expected)

    def test_a_description_taken_from_describedby(self):
        self.assertEqual(words(self.new, 'description')['by-describedby'], f'See {NOTICE} clip')

    def test_every_name_and_description_is_the_one_159_gives(self):
        for key in ('name', 'description'):
            with self.subTest(key=key): self.assertEqual(words(self.new, key), words(self.old, key))


class TheBrowsersNameAtAFocus(unittest.TestCase):
    def test_the_name_160_gives_has_the_notice_put_in(self):
        self.assertEqual(on_focus(160, 'Notes follow'), f'Notes {NOTICE} follow')

    def test_the_name_159_gives_is_taken_as_it_is(self):
        self.assertEqual(on_focus(159, f'Notes {NOTICE} follow'), f'Notes {NOTICE} follow')

    def test_a_name_the_elements_words_are_not_found_in_is_left(self):
        self.assertEqual(on_focus(160, 'Something else'), 'Something else')

    def test_the_name_of_an_element_that_holds_no_failed_video_is_left(self):
        snap = convert(160)
        plain = by_id(snap)['plain']
        self.assertEqual(media_notice.in_browsers_name('Only words', snap, plain), 'Only words')


if __name__ == '__main__': unittest.main()
