"""python3 -m unittest test_a11_1157_edge_words   (from middleware/runtime)

The one name Edge words otherwise than Chromium among those a browser gives its own controls: the mute button of a muted video. Two boxes said it of a page made for it (Edge 156)."""
import unittest

import axtree, node_facts, page_dom


def button_name(name, **attrs):
    """The name of the only button of a page, which Chromium names `name` and the page gives `attrs`."""
    strings = ['#document', 'INPUT', 'http://shop.example/', *(part for pair in attrs.items() for part in pair)]
    def role(chrome): return {'value': next(number for number, known in node_facts.ROLES.items() if known == chrome)}
    elements = {'backendNodeId': [1, 2], 'parentIndex': [-1, 0], 'nodeName': [0, 1], 'nodeType': [9, 1], 'attributes': [[], list(range(3, len(strings)))]}
    dom = page_dom.Dom({'strings': strings, 'documents': [{'nodes': elements, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': 2}]})
    ax = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': {'value': 'Shop'}, 'childIds': ['2'], 'backendDOMNodeId': 1},
          {'nodeId': '2', 'parentId': '1', 'chromeRole': role('button'), 'name': {'value': name}, 'childIds': [], 'backendDOMNodeId': 2}]
    nodes = axtree.Converter().convert({'ax': ax, '_dom': dom, 'page': {'url': 'http://shop.example/', 'title': 'Shop', 'readyState': 'complete'}, 'viewport': {}, 'frames': {}})['nodes']
    return nodes[1]['name']


class TheMuteButton(unittest.TestCase):
    def test_the_browsers_own_is_worded_as_edge_does(self):
        self.assertEqual(button_name('unmute', pseudo='-webkit-media-controls-mute-button'), 'un-mute')

    def test_it_keeps_the_word_both_browsers_have(self):
        self.assertEqual(button_name('mute', pseudo='-webkit-media-controls-mute-button'), 'mute')

    def test_a_pages_own_button_keeps_its_name(self):
        self.assertEqual(button_name('unmute', **{'aria-label': 'unmute'}), 'unmute')


if __name__ == '__main__': unittest.main()
