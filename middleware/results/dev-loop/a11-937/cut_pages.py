"""A11-937: serves saved pages of a snapshot home, read only, as recorded or cut (a static copy, request groups refused, elements dropped), and can log the page as the browser has it. Third parties' content stays under $HOME_DIR (ADR 0047).

    python3 cut_pages.py <config.json> --bind <address>

"mark": ["<selector>"] puts "zzmark <n>" at the end of each, 6 s after the load. "poke": "<selector>" adds a paragraph there and takes it out again, twice. "label": true names every element that has no text "zz-<tag>-<n>", so that a capture's line says which one it read.
config.json: {"ports": {"19200": {"home": "frozen-pages", "snapshot": "page-020", "static": null | "<file>", "scroll_log": false, "report": true, "block": ["<part of a request path, answered 404>"], "drop": ["<css selector>"], "no_inline": false, "mutations": false, "label": false, "mark": [], "poke": null}}}
A static file is served as it is (no address shim, clock, timers or report), so a script added to one cannot reach another host.
It is read again for each request, so a cut is put on a port without a restart. Reports are written to $HOME_DIR/reports/<port>-<n>-<kind>.json."""
import functools, itertools, json, os, re, sys, threading, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'agreement'))
import frozen_pages as frozen

A11IGN = os.path.expanduser('~/.local/share/a11ign')
HOME_DIR = os.path.join(A11IGN, 'dev-loop-a11-937')
REPORT_PATH = '/__a11937/report'
REPORT_KINDS = ('settled', 't12', 't60', 't150', 'end', 'scroll', 'mutations', 'labels')      # what the page scripts below send
NUMBER = itertools.count(time.time_ns() // 1_000_000)      # a restarted server overwrites no report

INLINE_SCRIPT = re.compile(r'<script(?![^>]*\ssrc=)[^>]*>(.*?)</script\b[^>]*>', re.I | re.S)
SHIM_MARK = 'H.other'      # the address-rewriting script of the snapshot's build: the page cannot fetch without it
# Takes the listed elements out of a live page, so that its own scripts run and the reader never has them.
DROP_SCRIPT = r"""<script>(function(){var T=window.setInterval.bind(window),S=%SELECTORS%;
function go(){S.forEach(function(s){document.querySelectorAll(s).forEach(function(e){e.remove()})})}
addEventListener("DOMContentLoaded",go);addEventListener("load",go);T(go,500)})();</script>"""

# Every node put into or taken out of the document, and every shadow root opened on it, with where and when.
MUTATION_SCRIPT = r"""<script>(function(){var F=window.fetch.bind(window),I=window.setInterval.bind(window),log=[];
function name(n){if(n.nodeType===3)return "#text";if(!n.tagName)return n.nodeName;return n.tagName.toLowerCase()+(n.id?"#"+n.id:"")+(typeof n.className==="string"&&n.className?"."+n.className.trim().split(/\s+/)[0]:"")}
function add(what,n,p){if(log.length<4000)log.push({t:Math.round(performance.now()),what:what,node:name(n),parent:p?name(p):null,html:(n.outerHTML||n.textContent||"").slice(0,300)})}
new MutationObserver(function(ms){ms.forEach(function(m){m.addedNodes.forEach(function(n){if(n.nodeType===1)add("added",n,m.target)});m.removedNodes.forEach(function(n){if(n.nodeType===1)add("removed",n,m.target)})})}).observe(document,{childList:true,subtree:true});
var A=Element.prototype.attachShadow;Element.prototype.attachShadow=function(o){add("shadow-"+(o&&o.mode),this,this.parentNode);return A.apply(this,arguments)};
I(function(){if(log.length){F("%PATH%?kind=mutations",{method:"POST",body:JSON.stringify({now:performance.now(),entries:log})}).catch(function(){});log=[]}},900)})();</script>"""

# Names every element that has no text: NVDA reads that name where it would read "blank". Sends which element got which name.
LABEL_SCRIPT = r"""<script>(function(){var F=window.fetch.bind(window),I=window.setInterval.bind(window),n=0,SKIP=/^(HEAD|SCRIPT|STYLE|META|LINK|NOSCRIPT|TEMPLATE|TITLE|BASE|BR)$/;
function walk(root,made){root.querySelectorAll("*").forEach(function(e){if(e.shadowRoot)walk(e.shadowRoot,made);
if(SKIP.test(e.tagName)||e.textContent.trim()||e.hasAttribute("aria-label")||e.hasAttribute("aria-labelledby"))return;
var name="zz-"+e.tagName.toLowerCase()+"-"+(++n),p=e.parentNode;made.push({name:name,parent:p&&p.nodeName,html:e.outerHTML.slice(0,300)});e.setAttribute("aria-label",name)})}
I(function(){var made=[];if(document.body)walk(document,made);if(made.length)F("%PATH%?kind=labels",{method:"POST",body:JSON.stringify({entries:made})}).catch(function(){})},500)})();</script>"""

# Once the page has settled, a marker paragraph at the end of each listed element: a line read after it is not from a node the page has there.
MARK_SCRIPT = r"""<script>(function(){var T=window.setTimeout.bind(window),S=%SELECTORS%;
addEventListener("load",function(){T(function(){S.forEach(function(s,i){var at=document.querySelector(s);if(!at)return;var p=document.createElement("p");p.textContent="zzmark "+(i+1);at.appendChild(p)})},6000)})})();</script>"""

# Puts a paragraph at the end of an element and takes it out again, 35 s and 70 s after the load: the page's content ends as it was, and the reader is told that element changed.
POKE_SCRIPT = r"""<script>(function(){var T=window.setTimeout.bind(window),S=%SELECTOR%;
addEventListener("load",function(){[35000,70000].forEach(function(ms){T(function(){var at=document.querySelector(S);if(!at)return;var p=document.createElement("p");p.textContent="zzpoke";at.appendChild(p);T(function(){p.remove()},1500)},ms)})})})();</script>"""

# Runs before the clock and timers scripts, so it keeps the browser's own timers and fetch.
REPORT_SCRIPT = r"""<script>(function(){"use strict";
var T=window.setTimeout.bind(window),I=window.setInterval.bind(window),F=window.fetch.bind(window),SCROLL_LOG=%SCROLL_LOG%;
function send(kind,value){try{F("%PATH%?kind="+kind,{method:"POST",body:JSON.stringify(value)}).catch(function(){})}catch(e){}}
function roots(node,out){node.querySelectorAll("*").forEach(function(e){if(e.shadowRoot){out.push(e.shadowRoot);roots(e.shadowRoot,out)}});return out}
function rules(sheet){try{return Array.prototype.map.call(sheet.cssRules,function(r){return r.cssText}).join("\n")}catch(e){return ""}}
function page(){var found=roots(document,[]);var html=document.documentElement.getHTML?document.documentElement.getHTML({shadowRoots:found}):document.documentElement.innerHTML;
var sheets=[];document.querySelectorAll("style").forEach(function(s,i){if(!s.textContent.trim()&&s.sheet&&s.sheet.cssRules.length)sheets.push({index:i,css:rules(s.sheet)})});
return{html:html,htmlAttributes:Array.prototype.map.call(document.documentElement.attributes,function(a){return[a.name,a.value]}),sheets:sheets,
adopted:(document.adoptedStyleSheets||[]).map(rules),shadowRoots:found.length,width:innerWidth,height:innerHeight,scrollY:scrollY,documentHeight:document.documentElement.scrollHeight,
frames:Array.prototype.map.call(document.querySelectorAll("iframe,frame"),function(f){var r=f.getBoundingClientRect();return{src:f.getAttribute("src"),width:r.width,height:r.height,display:getComputedStyle(f).display}})}}
var atEnd=false;
T(function(){send("settled",page())},900);
var ticks=0;I(function(){ticks++;if(ticks===12||ticks===60||ticks===150)send("t"+ticks,page())},999);
addEventListener("scroll",function(){if(!atEnd&&scrollY>0&&scrollY+innerHeight>=document.documentElement.scrollHeight-4){atEnd=true;T(function(){send("end",page())},500)}},true);
if(SCROLL_LOG){var log=[],last="";
function look(why){var e=document.getElementById("totop"),s=e&&getComputedStyle(e);var v={y:Math.round(scrollY),display:s?s.display:null,opacity:s?s.opacity:null};var key=JSON.stringify(v);
if(key!==last){last=key;v.t=performance.now();v.why=why;log.push(v)}}
addEventListener("scroll",function(){look("scroll")},true);I(function(){look("tick")},100);
I(function(){if(log.length){send("scroll",{now:performance.now(),entries:log});log=[]}},500)}
})();</script>"""


def report_script(scroll_log): return REPORT_SCRIPT.replace('%SCROLL_LOG%', 'true' if scroll_log else 'false').replace('%PATH%', REPORT_PATH)


class Handler(frozen.SnapshotHandler):
    def __init__(self, *args, config, **kwargs):
        self.config = config
        super().__init__(*args, **kwargs)

    def entry(self): return frozen.load(self.config)['ports'][str(self.server.server_address[1])]

    def answer(self):
        path, _, query = self.path.partition('?')
        if path == REPORT_PATH: return self.keep_report(query.partition('=')[2])
        if any(part in path for part in self.entry().get('block', ())): return self.refuse()
        static = self.entry().get('static')
        if static and self.command in ('GET', 'HEAD') and self.path == self.index['path']:
            with open(os.path.join(HOME_DIR, 'static', static), 'rb') as f: body = f.read()
            return self.answer_with(200, 'text/html; charset=utf-8', body)
        return super().answer()

    def refuse(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))      # left unread, a body would be taken for the connection's next request
        return self.answer_with(404, None, b'')

    def keep_report(self, asked):
        kind = next((known for known in REPORT_KINDS if known == asked), None)      # the file's name takes the list's string, never the request's
        if kind is None: return self.refuse()
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        name = f'{self.server.server_address[1]}-{next(NUMBER)}-{kind}.json'
        with open(os.path.join(HOME_DIR, 'reports', name), 'w') as f: json.dump({'receivedAt': time.time(), 'from': self.client_address[0], 'value': json.loads(body)}, f)
        self.send_response(204)
        self.end_headers()

    def with_scripts(self, body):
        entry = self.entry()
        if entry.get('no_inline'):
            html = body.decode('utf-8', 'surrogateescape')
            body = INLINE_SCRIPT.sub(lambda tag: tag[0] if SHIM_MARK in tag[1] or 'application/' in tag[0].partition('>')[0] else '', html).encode('utf-8', 'surrogateescape')
        body = super().with_scripts(body)
        added = (report_script(entry.get('scroll_log')) if entry.get('report') else '') + (DROP_SCRIPT.replace('%SELECTORS%', json.dumps(entry['drop'])) if entry.get('drop') else '')
        if entry.get('mutations'): added += MUTATION_SCRIPT.replace('%PATH%', REPORT_PATH)
        if entry.get('label'): added += LABEL_SCRIPT.replace('%PATH%', REPORT_PATH)
        if entry.get('mark'): added += MARK_SCRIPT.replace('%SELECTORS%', json.dumps(entry['mark']))
        if entry.get('poke'): added += POKE_SCRIPT.replace('%SELECTOR%', json.dumps(entry['poke']))
        if not added: return body
        return frozen.insert_first_in_head(body.decode('utf-8', 'surrogateescape'), added).encode('utf-8', 'surrogateescape')

    do_GET = do_HEAD = do_POST = do_OPTIONS = do_PUT = do_DELETE = do_PATCH = answer

    def log_message(self, *args): pass


def server_for(config, bind, port, entry):
    directory = os.path.join(A11IGN, entry['home'], 'snapshots', entry['snapshot'])
    index = frozen.with_document_origin(frozen.load(os.path.join(directory, 'index.json')))
    handler = functools.partial(Handler, config=config, snapshot=directory, index=index, repairs=frozen.page_repairs(directory, index))
    return frozen.SnapshotServer((bind, port), handler)


def main(argv):
    config, bind = argv[0], argv[argv.index('--bind') + 1]
    if bind in frozen.EVERY_INTERFACE: raise ValueError('--bind names one address')
    for folder in ('reports', 'static'): os.makedirs(os.path.join(HOME_DIR, folder), exist_ok=True)
    for port, entry in frozen.load(config)['ports'].items():
        threading.Thread(target=server_for(config, bind, int(port), entry).serve_forever, daemon=True).start()
    print('ready', flush=True)
    threading.Event().wait()


if __name__ == '__main__': main(sys.argv[1:])
