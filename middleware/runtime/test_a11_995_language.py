"""A11-995: Foresay names a language where the boxes do. A document that says no language of its own has the browser's first one, as Chromium gives it (page_dom.py `Dom`), and the runtime walks the lists in the order the
fleet's worker does (q3/sweep.py `structure_sweep`), so that the list that NVDA names a change of language in is the same one."""
import json, shutil, subprocess, sys, unittest
from pathlib import Path

import axtree, page_raw, node_facts

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'q3'))
import sweep      # noqa: E402

FAR = float('inf')


def converted(html_lang=None, content_language=None, browser_language='en-US', frame_lang=False, part_lang='fr'):
    """The languages of a page's nodes by name, as the converter makes them: a paragraph and a French one, in the main document or, where `frame_lang` is not False, in a frame's (with that `lang` on its `<html>`)."""
    strings = []
    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)
    def role(name): return {'value': next(number for number, chrome in node_facts.ROLES.items() if chrome == name)}
    def document(first, lang):
        attributes = [[], [] if lang is None else [s('lang'), s(lang)], [], [s('lang'), s(part_lang)]]
        nodes = {'backendNodeId': [first, first + 1, first + 2, first + 3], 'parentIndex': [-1, 0, 1, 1], 'nodeName': [s('#document'), s('HTML'), s('P'), s('P')], 'nodeType': [9, 1, 1, 1], 'attributes': attributes}
        out = {'nodes': nodes, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': s('http://a11-995.test/')}
        if content_language: out['contentLanguage'] = s(content_language)
        return out
    def tree(first, prefix):
        def node(ix, name, role_name, parent, children):
            return dict({'nodeId': f'{prefix}{ix}', 'chromeRole': role(role_name), 'name': {'value': name}, 'childIds': [f'{prefix}{c}' for c in children], 'backendDOMNodeId': first + ix},
                        **({} if parent is None else {'parentId': f'{prefix}{parent}'}))
        return [node(0, 'Document', 'rootWebArea', None, [2, 3]), node(2, 'Plain', 'paragraph', 0, []), node(3, 'French', 'paragraph', 0, [])]
    documents = [document(1, html_lang)]
    ax, frames = tree(1, ''), {}
    if frame_lang is not False:
        documents.append(dict(document(11, frame_lang), frameId=s('F'))); frames = {'F': tree(11, '')}
        main = documents[0]['nodes']      # the <iframe> that holds the frame, the fifth node of the main document
        for key, value in (('backendNodeId', 5), ('parentIndex', 1), ('nodeName', s('IFRAME')), ('nodeType', 1), ('attributes', [])): main[key].append(value)
        main['contentDocumentIndex'] = {'index': [4], 'value': [1]}
        ax[0]['childIds'].append('4'); ax.append({'nodeId': '4', 'parentId': '0', 'chromeRole': role('iframe'), 'name': {'value': 'Held'}, 'childIds': [], 'backendDOMNodeId': 5})
    page = {'url': 'http://a11-995.test/', 'title': 'Page', 'readyState': 'complete', 'lang': html_lang or '', 'language': browser_language}
    nodes = axtree.Converter().convert({'ax': ax, 'dom': {'strings': strings, 'documents': documents}, 'page': page, 'viewport': {}, 'frames': frames})['nodes']
    return {(n['backendId'] > 10, n['name']): n['language'] for n in nodes if 'backendId' in n}


class TheLanguageOfADocument(unittest.TestCase):
    def test_a_document_with_no_language_has_the_browsers_and_a_part_keeps_its_own(self):
        said = converted()
        self.assertEqual((said[False, 'Document'], said[False, 'Plain'], said[False, 'French']), ('en-US', 'en-US', 'fr'))

    def test_the_browsers_first_language_is_the_one_it_has(self):
        self.assertEqual(converted(browser_language='de-DE')[False, 'Plain'], 'de-DE')

    def test_a_document_with_its_own_lang_is_as_it_was(self):
        said = converted(html_lang='cy')
        self.assertEqual((said[False, 'Document'], said[False, 'Plain'], said[False, 'French']), ('cy', 'cy', 'fr'))

    def test_a_document_with_a_content_language_has_that(self):
        said = converted(content_language='es')
        self.assertEqual((said[False, 'Document'], said[False, 'Plain']), ('es', 'es'))

    def test_a_part_with_an_empty_lang_is_in_the_documents_language(self):
        self.assertEqual(converted(part_lang='')[False, 'French'], 'en-US')

    def test_the_first_of_the_content_languages_is_the_documents(self):
        self.assertEqual(converted(content_language='es, cy')[False, 'Plain'], 'es')

    def test_a_frames_document_with_no_language_has_the_browsers_and_not_the_pages(self):
        said = converted(html_lang='cy', frame_lang=None)
        self.assertEqual((said[True, 'Document'], said[True, 'Plain'], said[False, 'Plain']), ('en-US', 'en-US', 'cy'))

    def test_a_frames_document_has_its_own_lang(self):
        said = converted(frame_lang='de')
        self.assertEqual((said[True, 'Document'], said[True, 'Plain']), ('de', 'de'))


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class ThePageIsAsked(unittest.TestCase):
    def test_for_the_browsers_first_language(self):
        page = f"""const document = {{ activeElement: null, title: '', readyState: 'complete', documentElement: {{ lang: '' }} }};
const location = {{ href: 'http://a11-995.test/' }}; Object.defineProperty(globalThis, 'navigator', {{ value: {{ languages: ['cy-GB', 'en'] }} }});
console.log({page_raw.PAGE_JS});"""
        out = subprocess.run(['node', '-e', page], capture_output=True, text=True, check=True, timeout=60)
        self.assertEqual(json.loads(out.stdout)['language'], 'cy-GB')


class Silent:
    """A walker on which every walk finds nothing."""
    log = ()      # a walk reads how long it is
    def perform(self, key): return ('no previous ' if key.startswith('shift+') else 'no next ') + 'item'


def walked(leaf_walks):
    return [mark['type'] for mark in sweep.structure_sweep(Silent(), FAR, leaf_walks=leaf_walks)[1]]


class TheOrderOfTheWalks(unittest.TestCase):
    def test_the_runtime_walks_in_the_workers_order(self):
        self.assertEqual(walked(True), ['heading', 'landmark', 'link', 'formField', 'list', 'frame', 'graphic'])

    def test_the_old_walks_keep_their_order(self):
        self.assertEqual(walked(False), ['heading', 'landmark', 'formField', 'graphic', 'link', 'list', 'frame'])


if __name__ == '__main__':
    unittest.main()
