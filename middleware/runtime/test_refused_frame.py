"""python3 -m unittest test_refused_frame   (from middleware/runtime)

A refused frame holds Edge's own error page, whose footer Edge shows by the frame's size. The sizes and answers are those a box gave for pages made for it (Edge 156)."""
import unittest

import axtree, refused_frame
from test_a11_934_words import document

SAID = [(800, 810), (710, 810), (701, 810), (1440, 810), (1440, 700), (1440, 660), (1440, 651), (701, 651), (700, 651), (700, 699), (680, 660), (705, 655)]
NOT_SAID = [(200, 810), (700, 810), (700, 800), (700, 701), (700, 700), (690, 700), (699, 1000), (300, 1100), (660, 660), (640, 660), (1440, 650), (1440, 60), (701, 650), (700, 650), (817, 383)]


def page(size, **how):
    raw = document(src='https://play.video.example/embed', **how)
    raw['_dom'].by_backend[3] = {'tag': '#document', 'type': 9, 'bounds': None if size is None else [0, 0, *size]}
    return raw


def below_the_frame(raw, **how):
    nodes = axtree.Converter().convert(raw, **how)['nodes']
    at = next(i for i, n in enumerate(nodes) if n['role'] == 'iframe')
    return [(n['depth'] - nodes[at]['depth'], n['role'], n.get('name', '')) for n in nodes[at + 1:]]


DOCUMENT = (1, 'rootWebArea', 'play.video.example')
EMPTY_BLOCK = [DOCUMENT, (2, 'genericContainer', '')]
WORDS = [*EMPTY_BLOCK, (3, 'genericContainer', ''), (4, 'staticText', 'Microsoft Edge'), (5, 'inlineTextBox', 'Microsoft Edge')]


class TheSizes(unittest.TestCase):
    def test_a_frame_says_the_words_where_a_box_heard_them(self):
        for size in SAID: self.assertTrue(refused_frame.says_the_words(*size), size)
        for size in NOT_SAID: self.assertFalse(refused_frame.says_the_words(*size), size)


class TheTree(unittest.TestCase):
    def test_a_large_refused_frame_holds_the_words_and_a_small_one_an_empty_block(self):
        self.assertEqual(below_the_frame(page((1440, 810))), WORDS)
        self.assertEqual(below_the_frame(page((817, 383))), EMPTY_BLOCK)

    def test_its_blocks_are_blocks(self):
        nodes = axtree.Converter().convert(page((1440, 810)))['nodes']
        self.assertEqual([(n['htmlTag'], n['display']) for n in nodes if n['role'] == 'genericContainer'], [('div', 'block')] * 2)

    def test_a_frame_that_answered_is_left_alone(self):
        self.assertEqual(below_the_frame(page((1440, 810), url='https://play.video.example/embed', title='Film')), [(1, 'rootWebArea', 'Film')])

    def test_an_error_page_that_holds_something_is_left_alone(self):
        raw = page((1440, 810)); root = raw['frames']['F'][0]
        root['childIds'] = ['2']
        raw['frames']['F'].append({'nodeId': '2', 'parentId': '1', 'chromeRole': {'value': refused_frame.TEXT}, 'name': {'value': 'refused to connect'}, 'childIds': [], 'properties': []})
        self.assertEqual(below_the_frame(raw), [DOCUMENT, (2, 'staticText', 'refused to connect')])

    def test_what_is_out_of_the_tree_does_not_count_as_content(self):
        raw = page((1440, 810)); raw['frames']['F'][0]['childIds'] = ['2']
        raw['frames']['F'].append({'nodeId': '2', 'parentId': '1', 'ignored': True, 'childIds': []})
        self.assertEqual(below_the_frame(raw), WORDS)

    def test_a_frame_of_no_known_size_keeps_its_empty_document(self):
        self.assertEqual(below_the_frame(page(None)), [DOCUMENT])

    def test_the_browsers_answer_is_not_changed_and_the_nodes_stay_the_same_ones(self):
        raw = page((1440, 810)); converter = axtree.Converter()
        first, second = (converter.convert(raw)['nodes'] for _ in range(2))
        self.assertEqual(raw['frames']['F'][0]['childIds'], [])
        self.assertEqual([n['uid'] for n in first], [n['uid'] for n in second])
        self.assertEqual(len({n['uid'] for n in first}), len(first))


if __name__ == '__main__': unittest.main()
