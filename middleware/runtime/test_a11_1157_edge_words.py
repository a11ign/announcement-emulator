"""python3 -m unittest test_a11_1157_edge_words   (from middleware/runtime)

The one name Edge words otherwise than Chromium among those a browser gives its own controls: the mute button of a muted video. Two boxes said it of a page made for it (Edge 156).
The pages here are shaped as Chromium 159 and 160 gave that of 18518: the button is in the accessibility tree under the video, and the DOM snapshot does not hold it."""
import unittest

import axtree, node_facts, page_dom

STRINGS = ['#document', 'VIDEO', 'BUTTON', 'DIV', 'http://shop.example/']
DOCUMENT, HOLDER, BUTTON = 1, 2, 3


def button_name(name, holder='video', in_page=False):
    """The name of the only button of a page, which Chromium names `name` and which is under a `holder`: the browser's own, or the page's where `in_page`."""
    def role(chrome): return {'value': next(number for number, known in node_facts.ROLES.items() if known == chrome)}
    tag = 1 if holder in ('video', 'audio') else 3
    elements = {'backendNodeId': [DOCUMENT, HOLDER], 'parentIndex': [-1, 0], 'nodeName': [0, tag], 'nodeType': [9, 1], 'attributes': [[], []]}
    if in_page:
        for key, value in (('backendNodeId', BUTTON), ('parentIndex', 1), ('nodeName', 2), ('nodeType', 1), ('attributes', [])): elements[key].append(value)
    dom = page_dom.Dom({'strings': STRINGS, 'documents': [{'nodes': elements, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': 4}]})
    ax = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': {'value': 'Shop'}, 'childIds': ['2'], 'backendDOMNodeId': DOCUMENT},
          {'nodeId': '2', 'parentId': '1', 'chromeRole': role(holder), 'name': {'value': 'Tour'}, 'childIds': ['3'], 'backendDOMNodeId': HOLDER},
          {'nodeId': '3', 'parentId': '2', 'chromeRole': role('genericContainer'), 'childIds': ['4'], 'backendDOMNodeId': 8},
          {'nodeId': '4', 'parentId': '3', 'chromeRole': role('button'), 'name': {'value': name}, 'childIds': [], 'backendDOMNodeId': BUTTON}]
    nodes = axtree.Converter().convert({'ax': ax, '_dom': dom, 'page': {'url': 'http://shop.example/', 'title': 'Shop', 'readyState': 'complete'}, 'viewport': {}, 'frames': {}})['nodes']
    return next(node['name'] for node in nodes if node['role'] == 'button')


class TheMuteButton(unittest.TestCase):
    def test_that_of_a_video_is_worded_as_edge_does(self):
        self.assertEqual(button_name('unmute'), 'un-mute')

    def test_that_of_an_audio_is_worded_as_edge_does(self):
        self.assertEqual(button_name('unmute', holder='audio'), 'un-mute')

    def test_it_keeps_the_word_both_browsers_have(self):
        self.assertEqual(button_name('mute'), 'mute')

    def test_a_pages_own_button_keeps_its_name(self):
        self.assertEqual(button_name('unmute', in_page=True), 'unmute')

    def test_a_button_in_no_media_element_keeps_its_name(self):
        self.assertEqual(button_name('unmute', holder='group'), 'unmute')


if __name__ == '__main__': unittest.main()
