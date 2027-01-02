"""Foresay's words for a page's DevTools read, with no browser (A11-1298). Runs in the emulator's virtualenv with NVDA's source: `python said.py <runtime folder>`, the converted trees on standard input, and on
standard output one JSON list: for each page, the lists a sweep of the tree finds, the lines NVDA's browse mode reads down it, and what NVDA says when asked to repeat the focus on each Tab stop.

The Tab stops are the tree's focusable nodes in document order, which is the order of a page with no `tabindex`; each is fed to the predictor as a key and the focus it moved, and no key reaches a browser.
The browser's own Tab is what a fixed read cannot give, so a stop is `null` where the words need it: one the tree has off screen, which a real Tab scrolls to, and one that is neither a link nor a button, which in these
pages is a box that takes the focus only because it scrolls."""
import json, sys, time

sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
from predictor.predictor import Predictor

LISTS = ('links', 'formFields', 'graphics', 'headings', 'landmarks', 'lists', 'frames')


def lists_and_lines(tree, nvda):
    lists = sweeper.sweep_snapshot(tree, nvda)['lists']
    sweeper.start_from()
    doc = nvda.livepage.LivePage(session=sweeper.SweepSession(tree))
    doc.b._initialScrollObj = None
    walker = nvda.sweep.Walker(doc, nvda.driver)
    nvda.sweep.anchor_to_top(walker)
    first = walker.perform('control+home')      # the top's line with its containers already entered, as the box's reading has it; `read_through` goes on from there
    lines, _ = nvda.sweep.read_through(walker, deadline=time.time() + 60)
    return {**{name: lists[name] for name in LISTS}, 'lines': [first, *lines]}


def stops(tree):
    records = []
    predictor = Predictor(records.append, sweeps=False, report_focus=True)
    predictor.on_snapshot(tree)
    root, *rest = tree['nodes']
    for number, node in enumerate(node for node in rest if node['state'].get('focusable')):
        at = {'t': tree['t'] + 100 * (number + 1), 'page': tree['page'], 'url': root['url'], 'pageUrl': root['url']}
        predictor.on_page_event({**at, 'e': 'keydown', 'key': 'Tab', 'shift': False, 'at': {'editable': False}})
        predictor.on_page_event({**at, 'e': 'focusin', 'backendNodeId': node['backendId'], 'tag': node['htmlTag'], 'names': []})
    predictor.finish()
    by_uid = {node['uid']: node for node in rest}
    spoken = [record for record in records if record['kind'] == 'speech' and record['cause'] == 'focus']
    return [None if needs_a_browser(by_uid[record['node']['uid']]) else record.get('repeatFocus', record['text']) for record in spoken]


def needs_a_browser(node): return bool(node['state'].get('offscreen')) or node['role'] not in ('link', 'button')


nvda = predictor_nvda.boot_nvda()
trees = json.load(sys.stdin)
said = [lists_and_lines(tree, nvda) for tree in trees]
for tree, each in zip(trees, said): each['tab'] = stops(tree)
print(json.dumps(said))
