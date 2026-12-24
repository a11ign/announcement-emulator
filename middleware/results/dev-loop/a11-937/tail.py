"""A11-937: the last children of <body> in each report, one line each, to set the box's page beside Foresay's. python3 -I tail.py <report.json> ..."""
import json, sys
from html.parser import HTMLParser

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}


class Children(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.children = [], []

    def handle_starttag(self, tag, attrs):
        if self.stack and self.stack[-1] == 'body':
            self.children.append([tag, dict(attrs), 0, 0])
        elif 'body' in self.stack and self.children:
            self.children[-1][2] += 1
        if tag not in VOID: self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            while self.stack.pop() != tag: pass

    def handle_data(self, data):
        if 'body' in self.stack and self.stack[-1] not in ('body', 'script', 'style', 'noscript') and self.children: self.children[-1][3] += len(data.strip())


for path in sys.argv[1:]:
    report = json.load(open(path))
    found = Children()
    found.feed(report['value']['html'])
    print('==', path.rsplit('/', 1)[-1], report['from'], len(found.children), 'children of body')
    for tag, attrs, inside, text in found.children:
        shown = {k: (v or '')[:90] for k, v in attrs.items() if k in ('id', 'class', 'style', 'src', 'name', 'title', 'aria-label', 'role', 'tabindex', 'onclick', 'aria-hidden', 'hidden')}
        print(f'  {tag} inside={inside} text={text} {shown}')
