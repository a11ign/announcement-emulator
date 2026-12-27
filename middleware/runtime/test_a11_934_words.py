"""A11-934: what the fleet's NVDA says and Foresay did not. A field whose placeholder is a space has an empty string in the fleet's record (18122), and a refused frame's document is titled by Edge with the host it
was refused from (18712).

Hand-made trees and a stand-in for NVDA's speech: neither NVDA nor a browser."""
import os, sys, types, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'emu'))
import axtree, page_dom, node_facts
from predictor import nvda
from predictor.predictor import Predictor

SPOKEN = ['edit  ', 'multi line  ', '  ', 'blank  ']      # as NVDA hands them over: the placeholder ' ' is processed away, its padding left (18122)


def predictor(said):
    """A `Predictor` whose NVDA says `said` for the move and for NVDA+Tab."""
    spy = types.SimpleNamespace(sequences=[])
    say = lambda *_: spy.sequences.append(list(said))
    it = Predictor.__new__(Predictor)
    it.driver = types.SimpleNamespace(SPY=spy, _flush=lambda: None, press=say)
    it.doc = types.SimpleNamespace(b=None); it.stats = {'speechMs': 0.0}; it.report_focus = True; it.records = []; it.emit_record = lambda record: None
    return it, say


def told(said, placeholder):
    it, say = predictor(said)
    with mock.patch.dict(sys.modules, shapes=types.SimpleNamespace(shape_of=lambda text: ())):      # q3/shapes.py reads NVDA's source, which this needs none of
        return it.speak('focus', 0, types.SimpleNamespace(uid=1, url='http://x/', remembered=None), None, say, report=True, placeholder=placeholder)


class APlaceholderOfWhiteSpace(unittest.TestCase):
    def test_its_empty_string_is_kept_as_the_fleet_records_it(self):
        self.assertEqual(told(SPOKEN, ' ')['text'], 'edit, multi line, , blank')

    def test_what_nvda_tab_says_keeps_it_too(self):
        self.assertEqual(told(SPOKEN, ' ')['repeatFocus'], 'edit, multi line, , blank')

    def test_a_blank_string_of_a_control_with_no_such_placeholder_is_dropped(self):
        for placeholder in (None, 'Name'): self.assertEqual(told(SPOKEN, placeholder)['text'], 'edit, multi line, blank')


class WhichControlsHandThePlaceholderOn(unittest.TestCase):
    def test_one_whose_placeholder_is_white_space(self):
        self.assertEqual(nvda.placeholder_to_keep({'placeholder': ' '}), {'placeholder': ' '})

    def test_no_other_one(self):
        for node in ({}, {'placeholder': ''}, {'placeholder': 'Name'}): self.assertEqual(nvda.placeholder_to_keep(node), {})


def document(src, url='chrome-error://chromewebdata/', title=''):
    """The tree of a page that holds one `iframe`, as `page_raw.fetch` answers it."""
    strings = []
    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)
    def value(x): return {'value': x}
    def role(name): return value(next(number for number, chrome in node_facts.ROLES.items() if chrome == name))
    elements = {'backendNodeId': [1, 2], 'parentIndex': [-1, 0], 'nodeName': [s('#document'), s('IFRAME')], 'nodeType': [9, 1], 'attributes': [[], [s('src'), s(src)]]}
    dom = {'strings': strings, 'documents': [{'nodes': elements, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': s('http://shop.example/page')}]}
    ax = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': value('Shop'), 'childIds': ['2'], 'backendDOMNodeId': 1},
          {'nodeId': '2', 'parentId': '1', 'chromeRole': role('iframe'), 'name': value(''), 'childIds': [], 'backendDOMNodeId': 2}]
    frame = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': value(title), 'childIds': [], 'backendDOMNodeId': 3, 'properties': [{'name': 'url', 'value': value(url)}]}]
    dom_of = page_dom.Dom(dom); dom_of.frame_of_owner[2] = 'F'
    return {'ax': ax, '_dom': dom_of, 'page': {'url': 'http://shop.example/page', 'title': 'Shop', 'readyState': 'complete'}, 'viewport': {}, 'frames': {'F': frame}}


def frame_name(**how):
    nodes = axtree.Converter().convert(document(**how))['nodes']
    return [n.get('name', '') for n in nodes if n['role'] == 'rootWebArea'][1]


class ARefusedFramesTitle(unittest.TestCase):
    def test_it_is_the_host_the_frame_was_refused_from(self):
        self.assertEqual(frame_name(src='https://play.video.example/embed?x=1'), 'play.video.example')

    def test_a_relative_address_has_the_pages_host(self):
        self.assertEqual(frame_name(src='/embed'), 'shop.example')

    def test_a_src_that_is_no_address_leaves_it_unnamed_and_the_page_converted(self):
        self.assertEqual(frame_name(src='http://[x'), '')

    def test_a_frame_that_was_not_refused_is_not_titled(self):
        self.assertEqual(frame_name(src='https://play.video.example/', url='https://play.video.example/'), '')


if __name__ == '__main__':
    unittest.main()
