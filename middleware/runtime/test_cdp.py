"""The part of cdp.py that routes answers: commands sent together are answered in the order they were sent, and what waits for a page that is closed is told so and does not wait for the timeout (A11-208:
a tree read of a page the test had just closed held the reading of every page after it for twenty seconds)."""
import json, shutil, subprocess, threading, time, unittest
from unittest import mock

import cdp
import predict


class FakeSocket:
    def __init__(self): self.sent = []
    def send(self, text): self.sent.append(json.loads(text))
    def close(self): pass


def reader():
    c = cdp.Cdp.__new__(cdp.Cdp)      # not connected: nothing is read from a browser
    c.ws = FakeSocket(); c.lock = threading.Lock(); c.next_id = 0; c.replies = {}; c.wanted = {}; c.wake = threading.Condition(); c.on_tree = lambda snap: None; c.readers = {}; c.hints = {}; c.loaded = set(); c.visited = {}; c.contexts = {}; c.reading = {}; c.serving = set(); c.tree_threads = {}; c.page_numbers = {}; c.seq = 0; c.on_read_failed = lambda body: None; c.verify = False; c.on_verify = lambda body: None; c.reads = {'full': 0, 'incremental': 0, 'verified': 0, 'differing': 0, 'failed': 0, 'inProcess': 0, 'fullMs': 0.0, 'incrementalMs': 0.0}; c.page_readers = None; c.ending = None; c.heard_load = {}; c.generation = 0; c.target_of = {}; c.outbox = []; c.out = threading.Lock()
    return c


class BrowserBuild(unittest.TestCase):
    def test_the_build_is_read_from_what_the_browser_calls_itself(self):
        self.assertEqual(cdp.browser_build('HeadlessChrome/156.0.8078.4'), '156.0.8078.4')
        self.assertEqual(cdp.browser_build('Chrome/153.0.8010.12'), '153.0.8010.12')
        self.assertEqual(cdp.browser_build('Edg/155.0.4283.1'), '155.0.4283.1')

    def test_a_browser_that_names_no_build_has_none(self):
        self.assertIsNone(cdp.browser_build(None))
        self.assertIsNone(cdp.browser_build('Chrome'))

    def test_the_build_is_told_to_whoever_wants_to_know_a_page_was_attached(self):
        c = reader(); c.browser = '156.0.8078.4'; told = []; c.on_attach = lambda target, browser: told.append((target, browser)); c.installed = set(); c.on_tree = lambda snap: None
        c._install('s', 't')
        self.assertEqual(told, [('t', '156.0.8078.4')])


# A document that holds one link, for the page script: `element(tag, attributes, children)`, then a `focusin` on the link, and a `load` at which the same link is the open dialog. What the script tells of each is printed.
A_PAGE = r"""
const xhtml = process.argv[3] === 'xhtml';      // an XHTML document gives tag names as they are written, an HTML one in capitals
const element = (tag, attributes, children = []) => ({
  nodeType: 1, tagName: xhtml ? tag : tag.toUpperCase(), localName: tag, childNodes: children, id: attributes.id || '', alt: attributes.alt || '', labels: null,
  get children() { return children.filter(c => c.nodeType === 1); }, checkVisibility: () => attributes['data-display'] !== 'none' && attributes['data-display'] !== 'contents',
  get textContent() { return children.map(c => c.nodeType === 3 ? c.data : c.textContent).join(''); },
  getAttribute: name => name in attributes ? attributes[name] : null, closest: () => null, getRootNode: () => globalThis.document,
  querySelector(wanted) { return children.find(c => c.nodeType === 1 && (c.localName === wanted || c.querySelector(wanted))) || null; },
});
const text = data => ({nodeType: 3, data});
const handlers = {};
// What CSS draws in an element is said by its attributes: `data-before`, `data-after`, `data-display`, `data-visibility`.
globalThis.getComputedStyle = (of, which) => of.getAttribute('data-style-fails') ? (() => { throw new Error('no style'); })() : ({display: of.getAttribute('data-display') || 'inline', visibility: of.getAttribute('data-visibility') || 'visible',
  content: which && of.getAttribute(which.replace('::', 'data-')) ? '"' + of.getAttribute(which.replace('::', 'data-')) + '"' : 'none',
  direction: of.getAttribute('data-direction') || 'ltr', writingMode: of.getAttribute('data-writing') || 'horizontal-tb'});
globalThis.window = globalThis;
globalThis.location = {href: 'http://example.test/'};
globalThis.addEventListener = (type, handler) => { (handlers[type] ||= []).push(handler); };
globalThis.MutationObserver = class { observe() {} takeRecords() { return []; } };
globalThis.document = {activeElement: null, querySelectorAll: () => [], getElementById: () => null};
const told = [];
globalThis.__ae = message => told.push(JSON.parse(message));
eval(process.argv[1]);
"""
FOCUS_A_LINK = A_PAGE + r"""
const link = element('a', {}, JSON.parse(process.argv[2]).map(function build(n) { return typeof n === 'string' ? text(n) : element(n[0], n[1], (n[2] || []).map(build)); }));
for (const handler of handlers.focusin) handler({isTrusted: true, target: link, composedPath: () => [link]});
document.querySelectorAll = selector => selector.startsWith('dialog') ? [link] : [];
for (const handler of handlers.load) handler();
console.log(JSON.stringify({focus: told.find(note => note.e === 'focusin'), dialog: told.find(note => note.e === 'observe').dialogs[0]}));
"""


# A shadow tree in a shadow tree, in a dialog. A listener outside a tree hears its host, and does not hear a move inside it.
FOCUS_IN_SHADOW_TREES = A_PAGE + r"""
const tree = host => { const listeners = []; return {nodeType: 11, host, listeners, getElementById: id => id === 'said' ? element('span', {}, [text('Named in its tree')]) : null, addEventListener: (type, handler) => { listeners.push(handler); }}; };
const within = (holder, tag, attributes) => ({...element(tag, attributes), getRootNode: () => holder});
const hear = (listeners, event) => { for (const handler of listeners) handler(event); };
const from = (...path) => ({isTrusted: true, composedPath: () => path});
const outerHost = element('my-page', {}); outerHost.closest = () => outerHost;      // the dialog is around it
const outer = tree(outerHost), innerHost = within(outer, 'my-buttons', {}), inner = tree(innerHost);
const first = within(inner, 'button', {id: 'first', 'aria-labelledby': 'said'}), second = within(inner, 'button', {id: 'second'}), third = within(outer, 'button', {id: 'third'});
const window_ = handlers.focusin;

const entering = from(first); hear(window_, entering); hear(outer.listeners, entering); hear(inner.listeners, entering);
hear(inner.listeners, from(second));
hear(outer.listeners, from(third));

const host = within(document, 'my-input', {id: 'host'}); host.shadowRoot = tree(host);
hear(window_, from(host)); hear(host.shadowRoot.listeners, from(within(host.shadowRoot, 'button', {id: 'own'})));

const redirected = from(first); hear(window_, redirected); hear(window_, from(within(document, 'a', {id: 'elsewhere'}))); hear(inner.listeners, redirected);

document.host = {getRootNode: () => document};      // what a form named `host` makes of it
hear(window_, from(within(document, 'a', {id: 'light'})));

document.activeElement = {tagName: 'MY-INPUT', shadowRoot: {activeElement: {tagName: 'INPUT', type: 'text'}}};
hear(handlers.keydown, {isTrusted: true, key: 'a'});
console.log(JSON.stringify({focus: told.filter(note => note.e === 'focusin').map(note => [note.id, note.names.includes('Named in its tree'), note.inDialog]), typed: told.find(note => note.e === 'keydown').at.tag}));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class AFocusInsideAShadowTree(unittest.TestCase):
    """A11-627: the element was told as the tree's host, a `section` to NVDA, and a move inside the tree was not told."""
    def test_each_move_tells_the_element_itself_once_and_a_key_says_where_it_was_typed(self):
        out = subprocess.run(['node', '-e', FOCUS_IN_SHADOW_TREES, cdp.LISTENER], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        told = json.loads(out.stdout)
        self.assertEqual(told['focus'], [['first', True, True], ['second', False, True], ['third', False, True], ['host', False, False], ['own', False, False],
                                         ['first', True, True], ['elsewhere', False, False], ['light', False, False]])
        self.assertEqual(told['typed'], 'INPUT')


def reports_of_a_link(children, document='html'):
    """What the page script tells of a link with these children, as the focus and as a dialog: a text is a string, an element is [tag, attributes, children]."""
    out = subprocess.run(['node', '-e', FOCUS_A_LINK, cdp.LISTENER, json.dumps(children), document], capture_output=True, text=True, timeout=60)
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return json.loads(out.stdout)


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class TheNamesOfAFocusedElement(unittest.TestCase):
    """What the page script gives the runtime to guess the focused node by, when the browser did not answer which node it is (A11-574)."""
    # a logo link as Wikipedia writes it: a hidden mark, then the wordmark and the line under it, each a picture, and only white space between them
    LOGO = ['\n  ', ['img', {'alt': '', 'aria-hidden': 'true'}], '\n  ', ['span', {}, ['\n    ', ['img', {'alt': 'Wikipedia'}], '\n    ', ['img', {'alt': 'The Free Encyclopedia'}], '\n  ']], '\n']

    def guessed(self, children, *tree_names):
        """The name of the node taken for a focused link with these children, among links with these names and no focus."""
        links = [{'ix': ix, 'uid': ix, 'role': 'link', 'htmlTag': 'a', 'name': name, 'state': {}} for ix, name in enumerate(tree_names)]
        return predict.match_focus({'nodes': links, 'focusIx': -1}, reports_of_a_link(children)['focus'])['name']

    def test_a_link_of_pictures_is_guessed_as_its_own_node_and_not_as_the_first_link_with_no_name(self):
        self.assertEqual(self.guessed(self.LOGO, '', 'Wikipedia The Free Encyclopedia'), 'Wikipedia The Free Encyclopedia')

    def test_the_pictures_of_an_xhtml_page_are_read_too(self):
        self.assertEqual(reports_of_a_link(self.LOGO, document='xhtml')['focus']['pictured'], 'Wikipedia The Free Encyclopedia')

    def test_a_picture_marked_aria_hidden_adds_nothing(self):
        self.assertEqual(reports_of_a_link([['img', {'alt': 'Decoration', 'aria-hidden': 'true'}]])['focus']['pictured'], '')

    def test_a_link_that_has_a_name_of_its_own_is_guessed_by_it_and_not_by_its_picture(self):
        self.assertEqual(self.guessed([['img', {'alt': 'Menu'}], 'Settings'], 'Menu Settings', 'Settings'), 'Settings')

    def test_the_pictures_are_not_among_the_names_so_a_dialog_is_reported_as_before(self):
        self.assertEqual(reports_of_a_link(self.LOGO)['dialog']['names'], [])


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class WhatCssDrawsInAFocusedElement(unittest.TestCase):
    """A11-627: the characters `::before` and `::after` draw, as the tree has them."""
    def drawn(self, *children): return reports_of_a_link(list(children))['focus']['drawn']

    def test_they_are_told_in_the_order_of_the_tree(self):
        self.assertEqual(self.drawn(['span', {'data-before': '\u2605', 'data-after': '\u2192'}, [['i', {'data-before': '\ufaf7'}]]]), '\u2605\ufaf7\u2192')

    def test_what_is_not_shown_or_is_hidden_from_a_reader_is_not_told(self):
        hidden = [{'data-display': 'none'}, {'data-visibility': 'hidden'}, {'aria-hidden': 'true'}]
        self.assertEqual(self.drawn(*(['i', dict(how, **{'data-before': '\ue001'})] for how in hidden)), '')

    def test_an_element_with_no_box_still_draws(self):
        self.assertEqual(self.drawn(['i', {'data-display': 'contents', 'data-before': '\ue001'}]), '\ue001')

    def test_an_element_that_cannot_be_looked_into_is_told_as_not_known_and_its_focus_is_still_told(self):
        """`None`, where an element that draws nothing is `''`."""
        self.assertIsNone(self.drawn(['i', {'data-style-fails': 'yes'}]))
        self.assertEqual(self.drawn(['i', {}]), '')

    def test_an_ordinary_letter_or_a_run_of_text_is_not_an_icon(self):
        self.assertEqual(self.drawn(['i', {'data-before': 'a', 'data-after': '\u2192 next'}]), '')


# A link whose box is `[left, top, width, height]` in the window, on a page scrolled to `scroll`, takes the focus. What the page script says of its reach is printed.
FOCUS_AT = A_PAGE + r"""
const {box: [left, top, width, height], scroll, root, body, moving, around, inShadow, shownAt} = JSON.parse(process.argv[2]);
const animating = properties => () => properties.map(transitionProperty => ({transitionProperty}));
[globalThis.scrollX, globalThis.scrollY] = scroll;
document.documentElement = element('html', root); document.body = element('body', body);
const link = element('a', {});
link.getBoundingClientRect = () => ({width, height, right: left + width, bottom: top + height});
link.getAnimations = animating(moving);
const holder = {getAnimations: animating(around), parentElement: null, getRootNode: () => document, closest: () => null};
if (inShadow) link.getRootNode = () => ({nodeType: 11, host: holder, addEventListener() {}}); else link.parentElement = holder;
for (const handler of handlers.focusin) handler({isTrusted: true, target: link, composedPath: () => [link]});
const atFocus = told.find(note => note.e === 'focusin').beyond;
if (shownAt !== null) link.getBoundingClientRect = () => ({width, height, right: shownAt + width, bottom: top + height});      // the page's own handler of the focus, which runs after the listener
console.log(JSON.stringify(shownAt === null ? atFocus : [atFocus, window.__aeBeyond(link)]));
"""


@unittest.skipUnless(shutil.which('node'), 'needs node to run the page script')
class WhereAFocusedElementIs(unittest.TestCase):
    """A11-627: whether the element is wholly above the page or left of it, where no scroll shows it."""
    def beyond(self, box, scroll=(0, 0), root={}, body={}, moving=(), around=(), in_shadow=False, shown_at=None):
        case = json.dumps({'box': box, 'scroll': scroll, 'root': root, 'body': body, 'moving': moving, 'around': around, 'inShadow': in_shadow, 'shownAt': shown_at})
        out = subprocess.run(['node', '-e', FOCUS_AT, cdp.LISTENER, case], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        return json.loads(out.stdout)

    def test_one_wholly_left_of_the_page_or_above_it_is_beyond_it(self):
        self.assertIs(self.beyond([-400, 200, 100, 20]), True)
        self.assertIs(self.beyond([20, -600, 100, 20]), True)

    def test_one_the_page_can_be_scrolled_to_is_within_reach(self):
        for box, scroll in (([20, 200, 100, 20], (0, 0)), ([-40, 200, 100, 20], (0, 0)), ([20, 3000, 100, 20], (0, 0)),      # on the page, partly on it, below the window
                            ([-400, 200, 100, 20], (500, 0)), ([20, -600, 100, 20], (0, 900))):      # before the window, which was scrolled past it
            self.assertIs(self.beyond(box, scroll=scroll), False, (box, scroll))

    def test_of_one_a_transition_is_moving_nothing_is_told_and_one_that_only_changes_its_looks_is_where_it_is(self):
        """A skip link that slides in, and a link that only nudges by some pixels as it takes the focus: the box does not say where either ends up."""
        away = [-9999, 4, 100, 20]
        for moving in (['left'], ['transform'], ['margin-left'], ['inset-inline-start']):
            self.assertIsNone(self.beyond(away, moving=moving), moving)
        self.assertIsNone(self.beyond(away, around=['translate']))      # a menu that slides in with what it holds
        self.assertIsNone(self.beyond(away, around=['translate'], in_shadow=True))      # the host of the shadow tree that holds it
        self.assertIs(self.beyond(away, moving=['color', 'background-color']), True)

    def test_left_of_a_page_that_reads_from_the_right_or_in_columns_is_not_told(self):
        for runs in ({'root': {'data-direction': 'rtl'}}, {'body': {'data-direction': 'rtl'}}, {'root': {'data-writing': 'vertical-rl'}}):
            self.assertIsNone(self.beyond([-400, 200, 100, 20], **runs), runs)
            self.assertIs(self.beyond([20, -600, 100, 20], **runs), True, runs)

    def test_asked_again_it_is_where_the_page_has_it_by_then(self):
        """A skip link that a script of the page's shows as it takes the focus."""
        self.assertEqual(self.beyond([-9999, 4, 100, 20], shown_at=4), [True, False])

    def test_of_one_with_no_box_nothing_is_told(self):
        self.assertIsNone(self.beyond([0, 0, 0, 0]))


class AskingAgainWhereAnElementIs(unittest.TestCase):
    """A11-627: the page script looks before the page's own handlers of the focus run, so an element it finds beyond the page is asked about once more, after them."""
    def told(self, again):
        """What is told of a `focusin` found beyond the page, where `again` answers the second look."""
        c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {'t': 'http://x/'}; told = []; c.on_event = told.append
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'executionContextId': 7, 'payload': json.dumps({'e': 'focusin', 'seq': 3, 'tag': 'a', 'beyond': True})}})
        def answer(method, reply):
            sent = next(m for m in c.ws.sent if m['method'] == method)
            c._handle({'id': sent['id'], **reply})
            return sent['params']
        answer('Runtime.evaluate', {'result': {'result': {'objectId': 'obj-1'}}})
        answer('DOM.describeNode', {'result': {'node': {'backendNodeId': 41}}})
        answer('Accessibility.getPartialAXTree', {'result': {'nodes': []}})
        self.assertEqual(told, [])      # the second look is waited for too
        asked = answer('Runtime.callFunctionOn', again)
        self.assertEqual((asked['objectId'], asked['returnByValue'], '__aeBeyond' in asked['functionDeclaration']), ('obj-1', True, True))
        self.assertEqual((len(told), told[0]['backendNodeId']), (1, 41))
        return told[0]['beyond']

    def test_the_later_answer_stands(self):
        for value in (True, False, None):
            self.assertIs(self.told({'result': {'result': {'value': value}}}), value)

    def test_where_it_cannot_be_asked_the_first_answer_stands(self):
        self.assertIs(self.told({'error': {'message': 'Cannot find context'}}), True)


class TheListener(unittest.TestCase):
    """The page always notes its changes: the tree comes through this port and from no other place, so there is no switch to turn the notes on (A11-229)."""
    def test_it_notes_a_change_and_has_no_switch_for_it(self):
        self.assertIn("const tick = why => { if (ticking)", cdp.LISTENER)
        for gone in ('__TICKS__', '__aeTicksOn', 'ticksOn'): self.assertNotIn(gone, cdp.LISTENER)
        self.assertFalse(hasattr(cdp, 'TICKS_ON'))

    def test_a_page_is_held_until_its_listener_is_in(self):
        """`waitForDebuggerOnStart`: a page that a quick test closes at once still has its first tree read. The browser is connected to by `_run`, which here is given a socket that goes away at once."""
        c = reader(); c.stopped = False; c.installed = set(); c.target_of = {}; c.url_of = {}; c.generation = 0; c.on_connect = lambda: None
        class Gone(FakeSocket):
            def recv(self): raise ConnectionError()
        def connect():
            c.stopped = True      # one connection, then the loop ends
            return Gone()
        c._connect = connect
        c._run()
        sent = [(m['method'], m['params']) for m in c.ws.sent]
        self.assertIn(('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True}), sent)

    def test_a_page_is_held_until_its_listener_is_in_and_the_browser_says_what_changed(self):
        c = reader(); c.installed = set(); c.on_tree = lambda snap: None; c.on_attach = lambda target, browser: None; c.browser = '156.0.8078.4'
        c._install('s', 't')
        sent = [(m['method'], m['params']) for m in c.ws.sent]
        self.assertIn(('Accessibility.enable', {}), sent)
        self.assertIn(('Page.addScriptToEvaluateOnNewDocument', {'source': cdp.LISTENER}), sent)
        self.assertIn(('Runtime.evaluate', {'expression': cdp.LISTENER}), sent)
        c._handle({'method': 'Accessibility.nodesUpdated', 'sessionId': 's', 'params': {'nodes': [{'nodeId': '5'}]}}); c._handle({'method': 'Accessibility.loadComplete', 'sessionId': 's', 'params': {}})
        self.assertEqual((c.hints, c.loaded, c.wanted), ({'s': [[{'nodeId': '5'}]]}, {'s'}, {'s': {'nodesUpdated', 'loadComplete'}}))


class KeepingTheReads(unittest.TestCase):
    """AE_RAW=<file>: what a tree read was given is kept, one line for each read, for the fixtures test_axtree.py converts (A11-229)."""
    def test_each_read_is_one_line_of_the_file(self):
        import os, tempfile
        raw = {'ax': [{'nodeId': '1'}], 'dom': {'strings': [], 'documents': []}}
        with tempfile.TemporaryDirectory() as dir:
            path = os.path.join(dir, 'raw.jsonl'); c = reader(); was = cdp.RAW_LOG
            try:
                cdp.RAW_LOG = path; c._keep(raw); c._keep({'ax': []})
                with open(path) as f: self.assertEqual([json.loads(line) for line in f], [raw, {'ax': []}])
            finally: cdp.RAW_LOG = was


class Routing(unittest.TestCase):
    def test_commands_sent_together_are_answered_in_the_order_they_were_sent_whatever_order_the_browser_answers_in(self):
        c = reader(); out = []
        thread = threading.Thread(target=lambda: out.extend(c.call_many([('A.one', {}), ('B.two', {'x': 1})], session='s')))
        thread.start()
        while len(c.ws.sent) < 2: pass
        first, second = c.ws.sent
        self.assertEqual((first['method'], second['method'], second['params'], first['sessionId']), ('A.one', 'B.two', {'x': 1}, 's'))
        c._handle({'id': second['id'], 'result': {'n': 2}}); c._handle({'id': first['id'], 'result': {'n': 1}})
        thread.join(2)
        self.assertEqual(out, [{'n': 1}, {'n': 2}])

    def test_what_waits_for_a_page_is_told_when_the_page_goes_and_does_not_wait_for_the_timeout(self):
        c = reader(); errors = []
        def ask():
            try: c.call_many([('Accessibility.getFullAXTree', {})], session='gone', timeout=30)
            except RuntimeError as e: errors.append(str(e))
        thread = threading.Thread(target=ask); thread.start()
        while not c.ws.sent: pass
        c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 'gone'}})
        thread.join(2)
        self.assertFalse(thread.is_alive()); self.assertEqual(errors, ['Accessibility.getFullAXTree: the page was closed'])

    def test_a_page_that_goes_takes_what_was_wanted_of_it_and_its_converter_with_it(self):
        c = reader(); c.target_of = {'gone': 't'}; c.wanted = {'gone': {'focusin'}, 'other': {'tick'}}; c.readers = {(0, 't'): object(), (0, 'u'): object()}
        c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 'gone'}})
        self.assertEqual(c.wanted, {'other': {'tick'}}); self.assertEqual(list(c.readers), [(0, 'u')])

    def test_a_note_from_the_page_asks_for_a_tree_and_is_not_an_event_for_the_predictor(self):
        c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {'t': 'http://x/'}; events = []; c.on_event = events.append
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'tick', 'why': 'mutation'})}})
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'tag': 'a'})}})
        self.assertEqual([e['e'] for e in events], ['focusin']); self.assertEqual(events[0]['pageUrl'], 'http://x/')
        self.assertEqual(c.wanted, {'s': {'mutation', 'focusin'}})


class Resolving(unittest.TestCase):
    """A11-234: a `focusin` is told on once the browser has said which DOM node the element is, and what role and name it computed; and told on as it was if the browser cannot say."""
    def setUp(self):
        self.c = reader(); self.c.on_tree = lambda snap: None; self.c.target_of = {'s': 't'}; self.c.url_of = {'t': 'http://x/'}; self.told = []; self.c.on_event = self.told.append
        self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'executionContextId': 7, 'payload': json.dumps({'e': 'focusin', 'seq': 3, 'tag': 'a', 'names': ['Read more']})}})

    def answer(self, method, result=None, error=None):
        sent = next(m for m in self.c.ws.sent if m['method'] == method)
        self.c._handle({'id': sent['id'], **({'error': {'message': error}} if error else {'result': result})})
        return sent

    def test_the_element_is_asked_for_in_the_frame_it_was_focused_in_and_nothing_is_told_before_it_is_answered(self):
        first = self.c.ws.sent[0]
        self.assertEqual((first['method'], first['sessionId'], first['params']['contextId']), ('Runtime.evaluate', 's', 7))
        self.assertIn('__aeFocused', first['params']['expression']); self.assertIn('get(3)', first['params']['expression'])
        self.assertEqual(self.told, []); self.assertEqual(self.c.wanted, {})      # the tree is read after the element is resolved, not ahead of it

    def test_the_dom_node_and_the_role_and_name_the_browser_computed_are_added_and_the_element_is_let_go(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        node = self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        ax = next(m for m in self.c.ws.sent if m['method'] == 'Accessibility.getPartialAXTree')
        self.assertEqual((node['params'], ax['params']), ({'objectId': 'obj-1'}, {'objectId': 'obj-1', 'fetchRelatives': False}))
        self.assertEqual(self.told, [])      # both answers are needed
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'Read more (link opens a new window)'}, 'chromeRole': {'value': 110}}]})
        self.assertEqual(len(self.told), 1)
        self.assertEqual({k: self.told[0][k] for k in ('backendNodeId', 'axName', 'axRole')}, {'backendNodeId': 41, 'axName': 'Read more (link opens a new window)', 'axRole': 'link'})
        self.assertIn('Runtime.releaseObject', [m['method'] for m in self.c.ws.sent])
        self.assertEqual(self.c.wanted, {'s': {'focusin'}})      # and now the tree is read

    def test_an_element_that_is_gone_is_told_on_as_the_page_sent_it(self):
        self.answer('Runtime.evaluate', {'result': {'type': 'undefined'}})
        self.assertEqual(len(self.told), 1); self.assertNotIn('backendNodeId', self.told[0]); self.assertEqual(self.told[0]['names'], ['Read more']); self.assertEqual(self.c.wanted, {'s': {'focusin'}})

    def test_a_page_that_is_closed_before_the_browser_answers_is_told_on_as_the_page_sent_it_once(self):
        self.c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 's'}})
        self.assertEqual(len(self.told), 1); self.assertNotIn('backendNodeId', self.told[0])

    def test_an_element_the_page_script_did_not_find_beyond_the_page_is_not_asked_where_it_is(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        self.assertNotIn('Runtime.callFunctionOn', [m['method'] for m in self.c.ws.sent])

    def test_an_element_the_browser_can_name_a_node_for_but_not_a_role_is_told_with_the_node(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'ignored': True}]})
        self.assertEqual({k: self.told[0].get(k) for k in ('backendNodeId', 'axName', 'axRole')}, {'backendNodeId': 41, 'axName': None, 'axRole': None})

    def test_an_element_the_browser_leaves_out_of_its_tree_is_told_with_the_browsers_reasons_in_its_order(self):
        for reasons, names in (([{'name': 'notRendered'}, {'name': 'uninteresting'}], ['notRendered', 'uninteresting']), (None, [])):
            ignored = {'backendDOMNodeId': 41, 'ignored': True, **({} if reasons is None else {'ignoredReasons': reasons})}
            said = cdp.Resolution.what_is({'node': {'backendNodeId': 41}}, {'nodes': [ignored]})
            self.assertEqual(said, {'backendNodeId': 41, 'axIgnored': names})

    def test_a_node_the_browser_shows_is_read_though_an_ignored_one_of_the_element_comes_before_it(self):
        nodes = [{'backendDOMNodeId': 41, 'ignored': True}, {'backendDOMNodeId': 41, 'name': {'value': 'Save'}, 'role': {'value': 'button'}}]
        said = cdp.Resolution.what_is({'node': {'backendNodeId': 41}}, {'nodes': nodes})
        self.assertEqual((said['axName'], 'axIgnored' in said), ('Save', False))

    def test_a_description_is_told_with_what_it_is_from(self):
        nodes = [{'backendDOMNodeId': 41, 'name': {'value': 'Help'}, 'role': {'value': 'button'}, 'description': {'value': 'What the class is'}}]
        for attributes, source in (([ 'aria-describedby', 'tip-3'], 'relatedElement'), (['title', 'What the class is'], 'title'), (None, 'ariaDescription')):
            said = cdp.Resolution.what_is({'node': {'backendNodeId': 41, **({} if attributes is None else {'attributes': attributes})}}, {'nodes': nodes})
            self.assertEqual((said['axDescription'], said['axDescriptionFrom']), ('What the class is', source))

    def test_an_element_the_browser_answers_nothing_of_is_told_with_its_node_alone(self):
        self.assertEqual(cdp.Resolution.what_is({'node': {'backendNodeId': 41}}, {'nodes': []}), {'backendNodeId': 41})

    def test_an_event_from_an_older_listener_with_no_number_is_told_at_once(self):
        c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {}; told = []; c.on_event = told.append
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'tag': 'a'})}})
        self.assertEqual(len(told), 1); self.assertEqual(c.ws.sent, [])


    def binding(self, payload, context=7):
        self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'executionContextId': context, 'payload': json.dumps(payload)}})

    def test_an_event_after_a_focus_that_waits_for_the_browser_is_told_after_it_and_not_before(self):
        """A key typed after a focus move is heard after the move: events are handed on in the order the page made them."""
        self.binding({'e': 'keydown', 'key': 'a'})
        self.assertEqual(self.told, [])
        self.answer('Runtime.evaluate', {'result': {'type': 'undefined'}})      # the focus is told on, and the key with it
        self.assertEqual([e['e'] for e in self.told], ['focusin', 'keydown'])

    def test_a_browser_that_does_not_answer_leaves_the_event_as_it_was_after_a_while_and_the_events_behind_it_are_not_held_for_ever(self):
        import time
        cdp.Resolution.WAIT = 0.05
        try:
            self.setUp(); self.binding({'e': 'keydown', 'key': 'a'})
            for _ in range(100):
                if len(self.told) == 2: break
                time.sleep(0.02)
        finally: cdp.Resolution.WAIT = 1.5
        self.assertEqual([e['e'] for e in self.told], ['focusin', 'keydown']); self.assertNotIn('backendNodeId', self.told[0])
        self.assertEqual(self.c.wanted, {'s': {'focusin', 'keydown'}})

    def test_a_number_that_is_not_one_is_not_asked_about_and_does_not_end_the_reader(self):
        for seq in ('x', None, [1], True):
            c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {}; told = []; c.on_event = told.append
            c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'seq': seq, 'tag': 'a'})}})
            self.assertEqual(len(told), 1, seq); self.assertEqual(c.ws.sent, [], seq)

    def test_a_frame_that_is_not_named_is_asked_in_the_default_context_and_the_page_is_not_left_holding_the_element(self):
        c = reader(); c.on_tree = lambda snap: None; c.target_of = {'s': 't'}; c.url_of = {}; c.on_event = lambda e: None
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'seq': 5, 'tag': 'a'})}})
        self.assertNotIn('contextId', c.ws.sent[0]['params'])
        for m in list(c.ws.sent): c._handle({'id': m['id'], 'result': {'result': {'objectId': 'o'}}})
        c._handle({'id': c.ws.sent[1]['id'], 'result': {'node': {'backendNodeId': 4}}}); c._handle({'id': c.ws.sent[2]['id'], 'result': {'nodes': []}})
        self.assertTrue(any(m['method'] == 'Runtime.evaluate' and 'delete(5)' in m['params']['expression'] for m in c.ws.sent))


def asked_nothing_of(c):
    """The questions a read begins with (incremental.py: the page's probe, its state, its viewport and its frames) answered as a page without a probe answers them; the tree itself is the test's `axtree.fetch`."""
    state = {'url': 'http://x/', 'title': 't', 'readyState': 'complete', 'lang': 'en', 'caret': None}
    def call_many(commands, session=None, timeout=20):
        answers = {'Page.getLayoutMetrics': {}, 'Page.getFrameTree': {'frameTree': {'frame': {'id': 'main'}}}}
        return [({'result': {}} if '__aeProbe' in params['expression'] else {'result': {'value': json.dumps(state)}}) if method == 'Runtime.evaluate' else answers[method] for method, params in commands]
    c.call_many = call_many


class WhatTheBrowserSays(unittest.TestCase):
    """The browser tells when a node it was asked about has changed and when a document has loaded (the Accessibility domain, enabled for each page): both make the page's tree be read again, and the reader is told."""
    def test_the_accessibility_domain_is_enabled_for_a_page_that_is_attached(self):
        c = reader(); c.installed = set(); c.on_tree = lambda snap: None; c.on_attach = lambda target, browser: None; c.browser = '156.0.8078.4'
        c._install('s', 't')
        self.assertIn(('Accessibility.enable', 's'), [(m['method'], m.get('sessionId')) for m in c.ws.sent])

    def test_a_node_the_browser_says_changed_is_kept_for_the_reader_and_the_page_is_read_again(self):
        c = reader(); c.on_tree = lambda snap: None
        c._handle({'method': 'Accessibility.nodesUpdated', 'sessionId': 's', 'params': {'nodes': [{'nodeId': '5'}]}})
        self.assertEqual(c.hints, {'s': [[{'nodeId': '5'}]]}); self.assertEqual(c.wanted, {'s': {'nodesUpdated'}})

    def test_a_document_the_browser_says_has_loaded_makes_the_next_read_a_full_one(self):
        c = reader(); c.on_tree = lambda snap: None
        c._handle({'method': 'Accessibility.loadComplete', 'sessionId': 's', 'params': {'root': {'nodeId': '1'}}})
        self.assertEqual(c.loaded, {'s'}); self.assertEqual(c.wanted, {'s': {'loadComplete'}})

    def test_the_reader_is_told_what_the_browser_said_once(self):
        import incremental
        told = []
        class Reader:
            cost = {'how': 'incremental', 'totalMs': 1.0}; mismatches = []
            def __init__(self, **kw): pass
            def updated(self, nodes): told.append(('updated', nodes))
            def loaded(self): told.append(('loaded',))
            def visited(self, backends): told.append(('visited', set(backends)))
            def read(self, call_many, contexts=None): return {'nodes': [{}]}
        real = incremental.Reader; incremental.Reader = Reader
        try:
            c = reader(); c.target_of = {'s': 't'}; c.hints = {'s': [[{'nodeId': '5'}]]}; c.loaded = {'s'}; c.visited = {'s': {7, 8}}
            c._read('s', 't', 0); c._read('s', 't', 0)
        finally: incremental.Reader = real
        self.assertEqual(told, [('updated', [{'nodeId': '5'}]), ('visited', {7, 8}), ('loaded',), ('visited', set())])

    def test_a_tree_that_differs_from_one_read_from_scratch_is_reported_and_counted(self):
        import incremental
        said = []
        class Reader:
            cost = {'how': 'incremental', 'totalMs': 1.0, 'verified': 'differs'}; mismatches = [[3, 'link', [['name', 'a', 'b']]]]; ax_found = [['7', {'ignored': [False, True]}]]
            def __init__(self, **kw): pass
            def updated(self, nodes): pass
            def loaded(self): pass
            def visited(self, backends): pass
            def read(self, call_many, contexts=None): return {'nodes': [{}, {}]}
        real = incremental.Reader; incremental.Reader = Reader
        try:
            c = reader(); c.target_of = {'s': 't'}; c.on_verify = said.append
            c._read('s', 't', 0)
        finally: incremental.Reader = real
        self.assertEqual(said, [{'ok': False, 'page': 't', 'diff': [[3, 'link', [['name', 'a', 'b']]]], 'ax': [['7', {'ignored': [False, True]}]], 'nodes': 2}])
        self.assertEqual((c.reads['differing'], c.reads['incremental']), (1, 1))

    def test_the_listener_answers_the_probe_incremental_py_asks_and_takes_a_commit(self):
        for part in ('window.__aeProbe = (baseline, before)', 'window.__aeCommit', 'MutationObserver', 'getBoundingClientRect', 'selectedOptions'): self.assertIn(part, cdp.LISTENER)


class WaitingForTheFirstTreeOfAPage(unittest.TestCase):
    """The predictor goes on after the tree of a page that has just come has been read, but not for longer than `limit`: a page closed before its first read has no prediction."""
    def test_it_returns_at_once_when_no_page_is_being_read_for_the_first_time(self):
        c = reader(); c.reading = {}
        started = time.time(); c.wait_for_first_reads(); self.assertLess(time.time() - started, 0.1)
        class Reader: urgent_since = None
        c.reading = {'s': Reader()}
        started = time.time(); c.wait_for_first_reads(); self.assertLess(time.time() - started, 0.1)

    def test_it_waits_for_the_read_to_end(self):
        c = reader()
        class Reader: urgent_since = time.time()
        held = Reader(); c.reading = {'s': held}
        threading.Timer(0.3, lambda: setattr(held, 'urgent_since', None)).start()
        started = time.time(); c.wait_for_first_reads(); self.assertGreaterEqual(time.time() - started, 0.25); self.assertLess(time.time() - started, 2)

    def test_it_does_not_wait_longer_than_the_limit_from_when_the_read_began(self):
        c = reader()
        class Reader: urgent_since = time.time() - 5.9
        c.reading = {'s': Reader()}
        started = time.time(); c.wait_for_first_reads(limit=6.0); self.assertLess(time.time() - started, 0.5)

    def test_a_read_that_has_run_longer_than_the_limit_does_not_end_the_wait_for_one_that_has_just_begun(self):
        """A11-598: pages are read side by side, so the first read of a very large page can still be running when the next page's begins."""
        c = reader()
        class Reader:
            def __init__(self, since): self.urgent_since = since
        large, small = Reader(time.time() - 7), Reader(time.time()); c.reading = {'large': large, 'small': small}
        threading.Timer(0.3, lambda: setattr(small, 'urgent_since', None)).start()
        started = time.time(); c.wait_for_first_reads(limit=6.0); self.assertGreaterEqual(time.time() - started, 0.25); self.assertLess(time.time() - started, 2)

    def test_a_page_is_registered_while_it_is_read_and_not_after(self):
        import incremental
        seen = []
        class Reader:
            cost = {'how': 'full', 'totalMs': 1.0}; mismatches = []; checking = False; urgent_since = 1.0
            def __init__(self, **kw): pass
            def updated(self, nodes): pass
            def loaded(self): pass
            def visited(self, backends): pass
            def read(self, call_many, contexts=None): seen.append(dict(c.reading)); return {'nodes': [{}]}
        real = incremental.Reader; incremental.Reader = Reader
        try:
            c = reader(); c.target_of = {'s': 't'}; c._read('s', 't', 0)
        finally: incremental.Reader = real
        self.assertEqual(list(seen[0]), ['s']); self.assertEqual(c.reading, {})


class TheScriptContextOfEachFrame(unittest.TestCase):
    """The probe of incremental.py is asked in the context a frame's script runs in: the browser says which that is when it makes one, and when it takes one away."""
    def created(self, c, frame, ident, default=True, session='s'):
        c._handle({'method': 'Runtime.executionContextCreated', 'sessionId': session, 'params': {'context': {'id': ident, 'origin': 'http://x', 'auxData': {'frameId': frame, 'isDefault': default}}}})

    def test_the_default_context_of_a_frame_is_the_one_kept_and_not_an_isolated_world(self):
        c = reader(); self.created(c, 'f1', 5); self.created(c, 'f1', 6, default=False); self.created(c, 'f2', 7)
        self.assertEqual(c.contexts, {'s': {'f1': 5, 'f2': 7}})

    def test_a_context_that_is_made_again_for_a_frame_that_navigated_replaces_the_old(self):
        c = reader(); self.created(c, 'f1', 5); self.created(c, 'f1', 9)
        self.assertEqual(c.contexts, {'s': {'f1': 9}})

    def test_a_context_the_browser_destroys_is_forgotten(self):
        c = reader(); self.created(c, 'f1', 5); self.created(c, 'f2', 7)
        c._handle({'method': 'Runtime.executionContextDestroyed', 'sessionId': 's', 'params': {'executionContextId': 5}})
        self.assertEqual(c.contexts, {'s': {'f2': 7}})

    def test_all_the_contexts_of_a_page_go_when_the_browser_clears_them(self):
        c = reader(); self.created(c, 'f1', 5); self.created(c, 'g1', 8, session='t')
        c._handle({'method': 'Runtime.executionContextsCleared', 'sessionId': 's', 'params': {}})
        self.assertEqual(c.contexts, {'t': {'g1': 8}})

    def test_a_read_is_given_a_copy_of_the_contexts_the_reader_of_the_socket_changes(self):
        import incremental
        seen = []
        class Reader:
            cost = {'how': 'full', 'totalMs': 1.0}; mismatches = []; checking = False
            def __init__(self, **kw): pass
            def updated(self, nodes): pass
            def loaded(self): pass
            def visited(self, backends): pass
            def read(self, call_many, contexts=None): seen.append(contexts('f1')); return {'nodes': [{}]}
        real = incremental.Reader; incremental.Reader = Reader
        try:
            c = reader(); c.target_of = {'s': 't'}; self.created(c, 'f1', 5)
            c._read('s', 't', 0)
        finally: incremental.Reader = real
        self.assertEqual(seen, [5])


class WhereTheFocusHasBeen(unittest.TestCase):
    """The browser's tree keeps what the focus did to the nodes it passed (a skip link's wrapper is left out once the link has had the focus), and the layout does not: every element a `focusin` named is read again (incremental.py)."""
    def test_the_node_the_browser_names_for_a_focus_is_kept_for_the_reader(self):
        c = reader(); c.on_tree = lambda snap: None; c.url_of = {}; c.on_event = lambda e: None; c.target_of = {'s': 't'}
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'seq': 1, 'tag': 'a'})}})
        for m in list(c.ws.sent): c._handle({'id': m['id'], 'result': {'result': {'objectId': 'o'}}})
        c._handle({'id': c.ws.sent[1]['id'], 'result': {'node': {'backendNodeId': 42}}}); c._handle({'id': c.ws.sent[2]['id'], 'result': {'nodes': []}})
        self.assertEqual(c.visited, {'s': {42}})

    def test_a_focus_the_browser_could_not_name_is_not_kept(self):
        c = reader(); c.on_tree = lambda snap: None; c.url_of = {}; c.on_event = lambda e: None; c.target_of = {'s': 't'}
        c._handle({'method': 'Runtime.bindingCalled', 'sessionId': 's', 'params': {'name': '__ae', 'payload': json.dumps({'e': 'focusin', 'seq': 1, 'tag': 'a'})}})
        c._handle({'id': c.ws.sent[0]['id'], 'result': {'result': {}}})      # the element is gone
        self.assertEqual(c.visited, {})


class WhatTheBrowserStillHasToGive(unittest.TestCase):
    """A11-591: a drain waits while there is something left to give, and takes what is left when it will wait no longer."""
    def setUp(self):
        self.c = reader(); self.c.target_of = {'s': 't'}; self.c.url_of = {'t': 'http://x/'}; self.told = []; self.c.on_event = self.told.append

    def binding(self, payload, session='s'):
        self.c._handle({'method': 'Runtime.bindingCalled', 'sessionId': session, 'params': {'name': '__ae', 'payload': json.dumps(payload)}})

    def test_it_is_busy_while_a_focus_waits_for_the_browser_and_not_after_it_is_told_and_its_tree_read(self):
        self.assertFalse(self.c.busy())
        self.binding({'e': 'focusin', 'seq': 1, 'tag': 'a'})
        self.assertEqual((self.c.wanted, self.c.busy()), ({}, True))      # nothing is wanted yet: the event itself is what is waited for
        self.c._handle({'id': self.c.ws.sent[0]['id'], 'result': {'result': {}}})      # the element is gone: told as it was
        self.c.wanted.clear()
        self.assertFalse(self.c.busy())

    def test_it_is_busy_while_a_tree_is_wanted(self):
        self.c.wanted = {'s': {'tick'}}
        self.assertTrue(self.c.busy())

    def test_it_is_busy_until_the_tree_being_read_has_been_handed_on(self):
        c = self.c; c.stopped = False; c.wanted = {'s': {'tick'}}; busy = []
        c._read = lambda session, target, generation, cost: (busy.append(c.busy()), {'nodes': [{}, {}]})[1]
        def on_tree(snap): busy.append(c.busy()); c.stopped = True
        c.on_tree = on_tree
        reader_of_trees = threading.Thread(target=c._trees, daemon=True); reader_of_trees.start(); reader_of_trees.join(2); c.stopped = True      # a thread, so that a tree never handed on fails the test and does not hang it
        for of_page in list(c.tree_threads.values()): of_page.join(2)
        self.assertEqual((busy, c.busy()), ([True, True], False))

    def test_what_is_not_delivered_is_taken_from_it(self):
        self.binding({'e': 'focusin', 'seq': 1, 'tag': 'a'}); self.binding({'e': 'keydown', 'key': 'a'})
        self.assertEqual([e['e'] for e in self.c.undelivered()], ['focusin', 'keydown'])
        self.assertEqual((self.c.outbox, self.told), ([], []))
        self.c._handle({'id': self.c.ws.sent[0]['id'], 'result': {'result': {}}})      # the browser answers after all: the event is not told a second time
        self.assertEqual(self.told, [])

    def test_an_event_carries_the_number_the_trees_of_its_page_carry(self):
        c = self.c; c.target_of = {'s': 't', 'z': 'u'}; trees = []; c.on_tree = trees.append
        c._read = lambda session, target, generation, cost: {'nodes': [{}, {}]}
        self.binding({'e': 'keydown', 'key': 'a'}, session='z'); self.binding({'e': 'keydown', 'key': 'b'})
        c._serve('s', {'keydown'}); c._serve('z', {'keydown'})
        self.assertEqual([e['page'] for e in self.told], [0, 1])
        self.assertEqual([snap['page'] for snap in trees], [1, 0])

    def test_a_read_that_raises_is_counted_and_told(self):
        c = self.c; said = []; c.on_read_failed = said.append
        for error in (RuntimeError('the page was closed'), KeyError('x')):
            def read(*a, raised=error): raise raised
            c._read = read
            self.assertEqual(c._serve('s', {'tick'}), 0)
        self.assertEqual(c.reads['failed'], 2)
        self.assertEqual([(b['page'], b['url'], b['error']) for b in said], [(0, 'http://x/', 'RuntimeError: the page was closed'), (0, 'http://x/', "KeyError: 'x'")])

    def test_an_answer_that_finds_the_browser_gone_tells_the_event_and_raises_nothing(self):
        self.binding({'e': 'focusin', 'seq': 1, 'tag': 'a'})
        resolution = cdp.Resolution(self.c, 's', {'e': 'focusin', 'seq': 1}, self.c.outbox[0])
        def gone(text): raise OSError('closed')
        self.c.ws.send = gone
        resolution.on_answer('node', {}); resolution.on_answer('ax', {})
        self.assertEqual(len(self.told), 1)

    def test_what_waits_for_a_browser_that_has_gone_is_told_at_once_though_no_other_comes(self):
        c = self.c; c.stopped = False; c.installed = set(); c.on_connect = lambda: None
        answers = []; connections = []
        class Gone(FakeSocket):
            def recv(self):
                c._post('Accessibility.getFullAXTree', {}, 's', answers.append)      # asked while the browser was there
                raise ConnectionError()
        def connect():
            connections.append(1)
            if len(connections) > 1: return None      # the run is over: no browser comes back
            return Gone()
        c._connect = connect
        c._run()
        self.assertEqual([a['error']['message'] for a in answers], ['the browser went away'])


class ReadingPagesSideBySide(unittest.TestCase):
    """A11-598: one thread read every page's tree, so that a page whose read took seconds held back the first read of the pages after it, and a short test ended before there was a tree of its page."""
    def setUp(self):
        c = self.c = reader(); c.stopped = False; c.target_of = {'a': 'A', 'b': 'B', 'c': 'C'}; c.url_of = {}
        self.trees = []; self.log = []; self.held = {}; self.takes = {}; c.on_tree = self.trees.append; c._read = self.read
        self.dispatcher = threading.Thread(target=c._trees, daemon=True)

    def tearDown(self):
        self.c.stopped = True
        for event in self.held.values(): event.set()
        self.dispatcher.join(2)
        for of_page in list(self.c.tree_threads.values()): of_page.join(2)

    def read(self, session, *_):
        self.log.append(('start', session))
        if session in self.held: self.held[session].wait(10)
        time.sleep(self.takes.get(session, 0))
        self.log.append(('end', session))
        return {'nodes': [{}, {}], 'of': session}

    def hold(self, *sessions):
        for session in sessions: self.held[session] = threading.Event()

    def want(self, *sessions, why='tick'):
        if not self.dispatcher.is_alive(): self.dispatcher.start()
        for session in sessions: self.c._want(session, why)

    def until(self, condition, limit=2.0):
        deadline = time.time() + limit
        while not condition() and time.time() < deadline: time.sleep(0.005)
        return condition()

    def read_of(self): return [tree['of'] for tree in self.trees]

    def test_a_page_is_read_while_another_page_s_read_is_still_running(self):
        self.hold('a'); self.want('a'); self.assertTrue(self.until(lambda: ('start', 'a') in self.log))
        self.want('b')
        self.assertTrue(self.until(lambda: self.read_of() == ['b'], limit=1), self.log)
        self.assertNotIn(('end', 'a'), self.log)

    def test_the_reads_of_one_page_stay_in_order(self):
        self.hold('a'); self.want('a'); self.assertTrue(self.until(lambda: self.log == [('start', 'a')]))
        self.want('a', why='focusin'); self.want('a', why='mutation'); time.sleep(0.2)
        self.assertEqual(self.log, [('start', 'a')])      # not a second read of it at the same time
        self.held['a'].set()
        self.assertTrue(self.until(lambda: len(self.trees) == 2))
        self.assertEqual(self.log, [('start', 'a'), ('end', 'a'), ('start', 'a'), ('end', 'a')])
        self.assertEqual(self.trees[1]['why'], ['focusin', 'mutation'])

    def test_trees_read_at_once_are_handed_on_in_the_order_of_their_numbers(self):
        """`Ordered` (main.py) takes the first number it is given for the first there is: a lower one handed on after it is dropped, and with it a page's only tree."""
        together = threading.Barrier(3, timeout=2)
        self.c._read = lambda session, *_: (together.wait(), {'nodes': [{}, {}], 'of': session})[1]
        first = threading.Event()
        def on_tree(snap):
            if not first.is_set(): first.set(); time.sleep(0.2)      # the first is slow to be taken: the others are numbered meanwhile
            self.trees.append(snap)
        self.c.on_tree = on_tree
        self.want('a', 'b', 'c')
        self.assertTrue(self.until(lambda: len(self.trees) == 3))
        self.assertEqual([tree['seq'] for tree in self.trees], [1, 2, 3])
        self.assertEqual(sorted(self.read_of()), ['a', 'b', 'c'])

    def test_busy_holds_while_any_page_is_being_read(self):
        self.hold('a', 'b'); self.want('a', 'b'); self.assertTrue(self.until(lambda: len(self.log) == 2))
        self.assertTrue(self.c.busy())
        self.held['a'].set(); self.assertTrue(self.until(lambda: self.read_of() == ['a'] and self.c.serving == {'b'}))
        self.assertTrue(self.c.busy())
        self.held['b'].set(); self.assertTrue(self.until(lambda: not self.c.busy()))
        self.assertEqual(sorted(self.read_of()), ['a', 'b'])

    def test_the_rest_after_a_slow_read_is_that_page_s_alone(self):
        self.takes['a'] = 0.4; self.want('a'); self.assertTrue(self.until(lambda: self.read_of() == ['a']))
        self.assertFalse(self.until(lambda: self.c.busy(), limit=0.05))      # resting is not reading
        self.want('b', 'a')
        self.assertTrue(self.until(lambda: 'b' in self.read_of(), limit=0.2), self.log)
        self.assertEqual(self.read_of(), ['a', 'b'])      # `a` rests first
        self.assertTrue(self.until(lambda: self.read_of() == ['a', 'b', 'a']))

    def test_a_page_with_nothing_wanted_has_no_reader_and_gets_one_when_it_changes_again(self):
        self.want('a'); self.assertTrue(self.until(lambda: self.read_of() == ['a'] and not self.c.tree_threads))
        self.want('a'); self.assertTrue(self.until(lambda: self.read_of() == ['a', 'a']))

    def test_a_reader_that_fails_leaves_its_page_to_be_read_again(self):
        def on_tree(snap):
            self.c.on_tree = self.trees.append
            raise KeyError('not handed on')
        self.c.on_tree = on_tree
        with mock.patch.object(threading, 'excepthook', lambda args: None):
            self.want('a'); self.assertTrue(self.until(lambda: not self.c.tree_threads and self.log))
        self.assertFalse(self.c.busy())
        self.want('a'); self.assertTrue(self.until(lambda: self.read_of() == ['a']))


class Converting(unittest.TestCase):
    def test_a_page_that_went_while_it_was_read_leaves_no_converter_behind(self):
        import axtree
        c = reader(); c.target_of = {'s': 't'}; asked_nothing_of(c)
        raw = {'ax': [{'nodeId': '1', 'chromeRole': {'value': 5}, 'childIds': []}], 'dom': {'documents': [], 'strings': []}, 'viewport': {}, 'page': {'url': 'http://x/', 'title': 't', 'readyState': 'complete', 'lang': 'en', 'caret': None}, 'frames': {}}
        real = axtree.fetch
        axtree.fetch = lambda call: (c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 's'}}), raw)[1]
        try: c._read('s', 't', 0)
        finally: axtree.fetch = real
        self.assertEqual(c.readers, {})

    def test_a_page_closed_while_it_is_read_is_converted_by_the_converter_it_had_so_that_its_nodes_keep_their_numbers(self):
        """The converter is forgotten when the page goes (`Target.detachedFromTarget`); a read in flight that took a new one would number the document's nodes again, and the predictor would speak the page's load again."""
        import axtree
        made = []
        class Counting(axtree.Converter):
            def __init__(self): super().__init__(); made.append(self)
        c = reader(); c.target_of = {'s': 't'}; asked_nothing_of(c)
        real_fetch, real_converter = axtree.fetch, axtree.Converter
        raw = {'ax': [{'nodeId': '1', 'chromeRole': {'value': 5}, 'childIds': []}], 'dom': {'documents': [], 'strings': []}, 'viewport': {}, 'page': {'url': 'http://x/', 'title': 't', 'readyState': 'complete', 'lang': 'en', 'caret': None}, 'frames': {}}
        reads = []
        def fetch(call):
            reads.append(1)
            if len(reads) == 2: c._handle({'method': 'Target.detachedFromTarget', 'params': {'sessionId': 's'}})      # the page goes while its second tree is being read
            return raw
        axtree.fetch, axtree.Converter = fetch, Counting
        try:
            first = c._read('s', 't', 0); second = c._read('s', 't', 0)
        finally: axtree.fetch, axtree.Converter = real_fetch, real_converter
        self.assertEqual(len(made), 1)
        self.assertEqual(first['nodes'][0]['uid'], second['nodes'][0]['uid'])


if __name__ == '__main__': unittest.main()
