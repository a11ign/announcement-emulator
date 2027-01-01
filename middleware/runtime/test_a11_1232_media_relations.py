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


def source(kind, ids, **more):
    return {'type': kind, 'value': {'value': 'words'}, 'attributeValue': {'relatedNodes': [{'backendDOMNodeId': i} for i in ids]}, **more}


class WhichElementsWordsWereTakenFrom(unittest.TestCase):
    def test_a_source_another_took_the_place_of_is_passed_over(self):
        field = {'sources': [source('relatedElement', [1], superseded=True), source('relatedElement', [2])]}
        self.assertEqual(media_notice.related_elements(field), [2])

    def test_words_not_taken_by_a_relation_have_none(self):
        self.assertEqual(media_notice.related_elements({'sources': [source('attribute', [1]), source('relatedElement', [2])]}), [])

    def test_a_description_not_taken_from_describedby_is_left(self):
        nodes = [{'name': 'Go', 'description': 'See clip', 'descriptionFrom': 'ariaDescription'}, {'role': 'video', 'name': '', 'nameFrom': 'none'}, {'role': 'staticText', 'name': 'See', 'nameFrom': 'contents'},
                 {'role': 'staticText', 'name': 'clip', 'nameFrom': 'contents'}, {'role': 'genericContainer', 'name': '', 'nameFrom': 'none'}]
        ax_node = {'properties': [{'name': 'describedby', 'value': {'relatedNodes': [{'backendDOMNodeId': 9}]}}]}
        taken = lambda node: media_notice.renamed_by_relation(0, [node, *nodes[1:]], {4: [2, 1, 3]}, {1}, {9: 4}, ax_node)
        self.assertEqual(taken(nodes[0]), {})
        self.assertEqual(taken(dict(nodes[0], descriptionFrom='relatedElement')), {'description': f'See {NOTICE} clip'})


class APatchedTree(unittest.TestCase):
    def test_another_name_of_an_element_named_by_relation_is_not_patched_in(self):
        with gzip.open(FIXTURES / 'media-relations-160.json.gz', 'rt') as f: read = json.load(f)
        converter = axtree.Converter()
        converter.convert(read, retain=True)
        kept = converter.context
        ax = {n['nodeId']: n for n in read['ax']}
        label_named = next(n['ix'] for n in kept.nodes if n.get('htmlId') == 'by-label')
        ax_node = ax[kept.order[label_named][0]['nodeId']]
        ax_node['name']['value'] = 'Watch again'
        with self.assertRaises(axtree.Unpatchable): converter.patch(ax, {ax_node['nodeId']}, set(), kept.dom, read['page'], read['viewport'])


class TheBrowsersNameAtAFocus(unittest.TestCase):
    def test_the_name_160_gives_has_the_notice_put_in(self):
        self.assertEqual(on_focus(160, 'Notes follow'), f'Notes {NOTICE} follow')

    def test_so_has_it_for_an_element_the_tree_had_named_otherwise(self):
        snap = convert(160)
        section = dict(by_id(snap)['section'], name='Before the focus')
        event = {'axName': 'Notes follow', 'backendNodeId': section['backendId']}
        self.assertEqual(named_on_focus(snap, section, event), f'Notes {NOTICE} follow')

    def test_the_name_159_gives_is_taken_as_it_is(self):
        self.assertEqual(on_focus(159, f'Notes {NOTICE} follow'), f'Notes {NOTICE} follow')

    def test_a_name_the_elements_words_are_not_found_in_is_left(self):
        self.assertEqual(on_focus(160, 'Something else'), 'Something else')

    def test_an_authors_own_name_is_left_though_the_video_gives_nothing_to_it(self):
        snap, section = self.made(video_description=None)
        self.assertEqual(media_notice.in_browsers_name('Player', snap, section), 'Player')

    def test_a_name_with_words_the_tree_no_longer_has_is_left(self):
        snap, section = self.made(video_description=None, words='Notes')
        self.assertEqual(media_notice.in_browsers_name('Notes My clip', snap, section), 'Notes My clip')

    def test_a_titled_video_gives_its_title_and_takes_the_notice_in_its_place(self):
        snap, section = self.made(video_description='A talk', words='Notes')
        self.assertEqual(media_notice.in_browsers_name('Notes A talk', snap, section), f'Notes {NOTICE}')

    @staticmethod
    def made(video_description, words=None):
        """(a tree, its section): a section that holds `words` and a failed video, whose title describes it where it has one."""
        video = {'ix': 1, 'role': 'video', 'htmlTag': 'video', 'name': NOTICE, 'nameFrom': 'none'}
        if video_description: video.update(description=video_description, descriptionFrom='title')
        text = [{'ix': 2, 'role': 'staticText', 'name': words, 'nameFrom': 'contents'}] if words else []
        section = {'ix': 0, 'role': 'genericContainer', 'nameFrom': 'none', 'childrenIx': [n['ix'] for n in (*text, video)]}
        return {'nodes': [section, video, *text]}, section

    def test_the_name_of_an_element_that_holds_no_failed_video_is_left(self):
        snap = convert(160)
        plain = by_id(snap)['plain']
        self.assertEqual(media_notice.in_browsers_name('Only words', snap, plain), 'Only words')


if __name__ == '__main__': unittest.main()
