"""A11-630: frozen pages. A page is saved once (frozen_record.mjs, a Playwright HAR) and served byte for byte the same to the fleet's Edge and to Foresay's Chromium, so that a miss is a prediction difference (or the
page's own randomness, which the fleet's self-agreement on the frozen page measures) and not the live page having changed between the two readings. Figures made on these pages are DEVELOPMENT figures on SEEN pages.

    python3 frozen_pages.py dev       <dev-pages.json> <round dir> ... [--captured-only <round name>]   the development pages: the committed rounds' pages, in the order the rounds are given
    python3 frozen_pages.py build     <har> <snapshot dir> [--address <url>] [--clock <ISO>]   one HAR as a snapshot: the response bodies and index.json (METHOD URL -> status, content type, file), with the page's clock
    python3 frozen_pages.py build-all <har dir> <snapshots dir> [--clock <ISO>]     `build` for every page frozen_record.mjs recorded (<har dir>/census.json)
    python3 frozen_pages.py set-clock <snapshots dir> <ISO>                         the clock of every snapshot under the folder, bodies untouched (A11-754)
    python3 frozen_pages.py set-clock-from-records <snapshots dir> <serve.json> <records dir>  each snapshot's clock: the earliest capturedAt of the fleet's records of its page (A11-765)
    python3 frozen_pages.py set-timers <snapshots dir> frozen|live                  whether the pages' own timers of 1 s or more run, for every snapshot under the folder but those ONE_STATE_PAGES sets itself, bodies untouched (A11-764)
    python3 frozen_pages.py serve     <snapshots dir> --bind <address> (--base-port <port> | --recorded) --out <serve.json> [--rounds <rounds.txt>]     one server for each page, page i on base port + i (`--recorded`: on the port serve.json has for its address, A11-1238), until SIGINT or SIGTERM. Without `--rounds`, a base port that would give a recorded port (serve.json beside --out or beside the snapshots folder) to another page ends the run (A11-1241). With `--rounds`
                                                                        (the standing server, A11-1059) the homes that file names with `snapshots=` too, each at the ports its own serve.json records; a home that cannot be served is named and tried again
    python3 frozen_pages.py check     <live census> <snapshot census> <out.json>    the fidelity gate: same title, heading and link counts within 20% of the live load
    python3 frozen_pages.py pages     <dev-pages.json> <serve.json> <out.json> [--real <file>] [--check <check.json>] [--records <records dir>]     the frozen pages file, its host written as `capture-host`; with the records of a capture, each page's `viewport` (capture_viewport.py)
    python3 frozen_pages.py live-pages <frozen-pages.json> <out.json>               the same pages at their live addresses
    python3 frozen_pages.py collect   <fetched job dir> <records dir> [--served-log <served-log.jsonl>]     `fleet job fetch` output as the <slug>.f<k>.json files measure.py reads, with what served each capture
    python3 frozen_pages.py check-served <snapshots dir>                        builds every page's answers with this code, serving none: exit 1 where a repair no longer fits its snapshot (A11-941)
    python3 frozen_pages.py name-report <report.json> <host> <out.json>             `capture-host` for the host in a Foresay report
    python3 frozen_pages.py sides     <frozen-pages.json> <results dir> <frozen records dir> <score dir>          the two round folders to score: the frozen pages, and the same pages live with their committed records
    python3 frozen_pages.py figures   <frozen-pages.json> <score dir> <figures.json>   both sides' figures, read from the scored folders
    python3 frozen_pages.py refuse-address <results dir> <host>                     fails where a file of the results, or a record packed in one, holds the server's address

The snapshot holds third parties' pages: it is never committed (the repository is public, ADR 0047), and the server's real address is not written into anything that is."""
import argparse, base64, datetime, functools, hashlib, http.server, json, os, re, resource, signal, string, sys, tarfile, threading, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.append(os.path.join(HERE, '..', '..', 'q3'))      # q3 last: it has a measure.py of its own
import capture_fleet                    # noqa: E402
import capture_viewport                 # noqa: E402
import fleet_capture as fc             # noqa: E402
import measure                         # noqa: E402
import round2_records as records       # noqa: E402
import served_by                        # noqa: E402
import snapshot_homes                   # noqa: E402

PREFIX = '/__o/'                        # where another host's files are served from
READING = 'devtools-linux'
FIGURE_SIDES = ('live', 'frozen')
WITHIN = 0.2                            # the fidelity gate: how far a heading or link count may be from the live load's
MAX_REDIRECTS = 10
SHUTDOWN_POLL_SECONDS = 0.5       # the standing server has hundreds of servers, each woken at this interval while idle; they are shut down side by side, so a restart waits for one poll (A11-1059)
RETRY_SECONDS = 30                # how long the standing server leaves a home that did not start before it tries it again
# Ours, and the only policy the served page has: nothing outside the snapshot's own origin is fetched, so neither side reads the live web where the page builds an address the rewriting did not see.
CONTENT_SECURITY_POLICY = "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:"
# Video players whose media the snapshot never holds (A11-769): the player opens an error modal on a race with its own ad waterfall, and the modal can trap a Tab walk. The server answers these with an empty 204, so no pass has the player. Extend the list here.
VIDEO_PLAYERS = {
    # a request whose recorded host is one of these, or a subdomain of one, is blocked whatever its path
    'hosts': ('anyclip.com',),
}
# Consent-management platforms (A11-727): a banner is a race with its script, so the server answers these with an empty 204 and no pass shows one. Extend the list here, in this one place.
CONSENT_MANAGEMENT = {
    # a request whose recorded host is one of these, or a subdomain of one, is blocked whatever its path
    'hosts': (
        'cookielaw.org', 'onetrust.com', 'cookiepro.com', 'optanon.blob.core.windows.net', 'atl-onetrust-wrapper.atlassian.com',   # OneTrust
        'cookiebot.com', 'cookiebot.eu',                                                                                          # Cookiebot
        'trustarc.com', 'truste.com',                                                                                             # TrustArc
        'privacy-center.org', 'didomi.io',                                                                                        # Didomi
        'cmp.quantcast.com', 'quantcast.mgr.consensu.org', 'cmp.inmobi.com',                                                      # Quantcast Choice (InMobi Choice)
        'usercentrics.eu', 'usercentrics.com',                                                                                    # Usercentrics
        'osano.com',                                                                                                              # Osano
    ),
    # OneTrust served from the page's own origin: a path holding one of these is blocked on any host, case ignored
    'script_names': ('otSDKStub', 'otBannerSdk', 'OtAutoBlock', 'optanon'),
}
# The screenreader-worker's own runaway-interval rule (MAX_LIVE_INTERVALS_PER_CALLBACK in its src/page-memory-rule.ts, A11-700), which it applies in frozen-page mode alone. Restated, as a repository uses another only through its published package (ADR 0045).
MAX_INTERVALS_PER_CALLBACK = 8
# Pages whose recording does not replay as one page, by the snapshot's own address. Either two captures drew different content, and self-agreement read the difference as the screen reader's (A11-813), or the copy did what the page does not and the fleet
# lost every capture of it (A11-838). Extend the list here.
# Kept here, not in a snapshot's index.json, so that a page recorded again keeps it. What each key does:
#   unserved_scripts            .js files answered as never recorded, by a part of their path
#   timers                      the page's timers mode, whatever its index says (timers_script)
#   max_intervals_per_callback  how many live intervals one callback may have (intervals_script)
#   removed_inline_scripts      a text for each inline script the document is served without; exactly one script must hold it
#   script_edits                {a part of a .js file's path: ((a text it holds exactly once, what is served in its place), ...)}; exactly one recorded file must match, and a file has one entry
#   answers                     {request path: the id of the document's table whose rows answer it} (datatables_answer)
#   document_origin             the recorded origin whose document the page is, served first (with_document_origin)
#   mirrored_root_paths         True: a root path that would be a 404, asked for by a document under /__o/<host>/, is answered with that host's file (mirrored_path, A11-963). Switched on together with the page's new recording: it changes what is served.
ONE_STATE_PAGES = {
    # On a scroll this script replaces the products the server sent with its own tiles, so a capture reads one set or the other. Without it the page is the server's HTML.
    'https://www.homedepot.com/': {'unserved_scripts': ('HomepageMetadataContainer.',)},
    # carousels that turn by themselves: their timers are frozen, as `set-timers` does for a whole home
    'https://www.justice.gov/': {'timers': 'frozen'},
    'https://www.vitacost.com/': {'timers': 'frozen'},
    # The Osano banner's script held the form library back, so the copy never ran it. With Osano blocked (CONSENT_MANAGEMENT) it runs, and once the walk has typed in the sign-up field it asks before a reload (a `beforeunload`
    # dialog), which ends the capture. Without it the page runs what it ran before the block.
    'https://www.bobsredmill.com/': {'unserved_scripts': ('/js/formie.js',)},
    # A callback that is not ready arms another interval of itself on every tick, so the live intervals grow until the renderer passes the worker's memory limit.
    'https://www.businessinsider.com/': {'max_intervals_per_callback': MAX_INTERVALS_PER_CALLBACK},
    # Ad-Shield, in two parts that each open a `confirm`: a loader inside the document, and the script it stands beside, recorded from the first of the loader's hosts.
    'https://www.euronews.com/': {'removed_inline_scripts': ('Please allow ads on this site',), 'unserved_scripts': ('/gra7/Qgh79b/',)},
    # Focus on the search field asks for the table's rows again, a request the recording does not hold, and DataTables reports the 404 in an `alert`.
    'https://www.fda.gov/safety/recalls-market-withdrawals-safety-alerts': {'answers': {'/datatables/views/ajax': 'datatable'}},
    # The bundle sends the window to the live site when the host name is an IP address, which the server's is: it takes that host as it takes its own.
    # Once the walk has typed in the expression, the bundle asks before a reload ("unsaved changes", a `beforeunload` dialog), which ends the capture: it no longer asks.
    'https://regex101.com/': {'script_edits': {'/static/bundle.': (
        ('case"redirect":return void xe();', 'case"redirect":return;'),
        ('(e=>{n()&&e.preventDefault()},[n])', '(e=>{},[n])'),
    )}},
    # The "Subscribe Now" button opens the live subscription site on any key, so the Tab that should move past it sent the window away, and the rest of the walk read that site. Enter and Space still press it.
    'https://www.bostonglobe.com/': {'script_edits': {'/pf/dist/components/combinations/default.js': (
        ('onClick:i,onKeyDown:i,children:r', 'onClick:i,children:r'),
    )}},
    # An empty document that sends the window to the portal at once (a meta refresh), so the capture read another address. The page is the portal's, and only at that origin are its style sheet and scripts recorded.
    'https://hawaii.gov/': {'document_origin': 'https://portal.ehawaii.gov'},
    # The data.census.gov search frame never rendered: its script and style sheet are asked for by root paths. Once served, its router reads its own address under /__o/ as a page it does not have, so it is told that base (A11-963).
    'https://www.census.gov/': {'mirrored_root_paths': True, 'script_edits': {'/assets/index-f7c57a57.js': (
        ('il=aCe({history:Tye("/")', 'il=aCe({history:Tye("/__o/data.census.gov/")'),
    )}},
}
HTML_TYPES = ('text/html', 'application/xhtml+xml')
REWRITTEN_TYPES = HTML_TYPES + ('text/css', 'text/javascript', 'application/javascript', 'application/x-javascript', 'application/json')
EVERY_INTERFACE = ('', '0.0.0.0', '::', '*')
NOTE = 'Development pages, SEEN, saved once and served identically to the fleet and Foresay (A11-630). Never the production figure.'


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write_json(path, value):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1, ensure_ascii=False); f.write('\n')


# ---- the development pages

def captured(record_bytes): return record_bytes is not None and measure.fleet_channels(json.loads(record_bytes)) is not None


def dev_pages(round_dirs, captured_only=()):
    """{rule, sample}: each round's pages in the order the rounds are given, tagged with their round. Of a round named in `captured_only`, a page none of whose committed records holds a capture is left out. An
    address that two rounds hold is refused, as it would count twice."""
    sample, seen = [], {}
    for round_dir in round_dirs:
        name = os.path.basename(os.path.normpath(round_dir))
        found = records.records_in(round_dir) if name in captured_only else None
        for page in load(os.path.join(round_dir, records.PAGES))['sample']:
            if found is not None and not any(captured(found.get(n)) for n in records.names_of(page['url'])): continue
            if page['address'] in seen: raise ValueError(f"{page['address']} is in {seen[page['address']]} and in {name}")
            seen[page['address']] = name
            sample.append({**page, 'round': name})
    return {'rule': NOTE, 'sample': sample}


# ---- the snapshot: rewriting

def without_fragment(url): return urllib.parse.urldefrag(url)[0]


def origin_of(url):
    parts = urllib.parse.urlsplit(url)
    return f'{parts.scheme}://{parts.netloc}'


def path_of(url):
    parts = urllib.parse.urlsplit(url)
    return (parts.path or '/') + (f'?{parts.query}' if parts.query else '')


def reference_pattern(hosts):
    """`https://<host>`, `//<host>` and the same with JSON's escaped slashes, for the hosts given (a longer host first, so that a port or a subdomain is not cut off)."""
    alternatives = '|'.join(re.escape(h) for h in sorted(hosts, key=len, reverse=True))
    return re.compile(rf'(?:(?:https?|wss?):)?(?P<slashes>//|\\/\\/)(?P<host>{alternatives})(?::(?:443|80))?(?![A-Za-z0-9.-]|:\d)', re.I)


# What a reference is written after: a quote, `url(`, `=`, a srcset's comma, or a quote written as an entity. A `//host` after anything else is a comment or running text, and rewriting it would turn a
# script's comment into code.
BEFORE_A_REFERENCE = re.compile(r'(?:["\'`(=]|,\s*|&(?:quot|apos|#34|#39|#x22|#x27);)$')


def starts_a_value(match): return bool(BEFORE_A_REFERENCE.search(match.string[max(0, match.start() - 8):match.start()]))


def own_reference(match):
    """What the page's own origin becomes: nothing, so the path is served at the root; `/` where nothing follows to make a path of it."""
    text, start, end = match.string, match.start(), match.end()
    if match['slashes'] != '//': return '' if text.startswith('\\/', end) else match[0]      # in a script's pattern an empty `\/\/` would start a comment
    if text.startswith('//', end): return '/.'                                                # `//path` alone would name another host
    if text[start - 2:start] in ('="', "='") and text.startswith(text[start - 1], end): return '/'
    return '/' if text[end:end + 1] in ('?', '#') else ''


def rewrite_references(text, own_hosts, other_hosts):
    hosts = [*own_hosts, *other_hosts]
    if not hosts: return text
    own = {h.lower() for h in own_hosts}

    def replace(match):
        if not starts_a_value(match): return match[0]
        host = match['host'].lower()
        if host in own: return own_reference(match)
        prefix = PREFIX if match['slashes'] == '//' else PREFIX.replace('/', '\\/')
        return prefix + host

    return reference_pattern(hosts).sub(replace, text)


def shim(own_hosts, other_hosts):
    """The script put first in <head>: the same rewriting for `fetch` and XMLHttpRequest at run time, and a fixed seed for Math.random (rotating content). Date is set by clock_script, not here: a clock that stood still would stall a page that animates on it, so it starts at the snapshot's instant and ticks.
    An address the rewriting made root-relative or empty is one `new URL` refuses without a base, so the page's origin is its base."""
    hosts = json.dumps({'own': sorted(own_hosts), 'other': sorted(other_hosts)})
    return ('<script>(function(){var H=' + hosts + ';'
            'function fix(u){try{var p=new URL(u,location.href),h=p.host.toLowerCase();'
            'if(!/^https?:$/.test(p.protocol))return u;'
            'if(H.own.indexOf(h)>=0)return p.pathname+p.search+p.hash;'
            'if(h==="__o")return"/__o"+p.pathname+p.search+p.hash;'      # a script put a scheme before a rewritten address
            'if(H.other.indexOf(h)>=0)return "' + PREFIX + '"+h+p.pathname+p.search+p.hash;return u}catch(e){return u}}'
            'var U=window.URL;window.URL=class URL extends U{constructor(u,b){'
            'if(b===""||b===undefined&&(u===""||typeof u==="string"&&u.charAt(0)==="/"))b=location.origin+"/";'
            'if(b===undefined)super(u);else super(u,b)}};'
            'var s=630;Math.random=function(){s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};'
            'var f=window.fetch;if(f)window.fetch=function(i,o){'
            'if(typeof i==="string"||i instanceof URL)i=fix(String(i));'
            'else if(i&&i.url){var n=fix(i.url);if(n!==i.url)i=new Request(n,i)}return f.call(this,i,o)};'
            'var x=window.XMLHttpRequest&&XMLHttpRequest.prototype.open;if(x)XMLHttpRequest.prototype.open=function(){'
            'var a=Array.prototype.slice.call(arguments);a[1]=fix(String(a[1]));return x.apply(this,a)};'
            '})();</script>')


def cookie_clock():
    """The part of the clock script (A11-865) that moves the `expires` of a cookie the page writes from the page's clock to the browser's, which expires cookies by the real one: without it a cookie meant to last a day is
    already dead where the snapshot's clock is more than a day old, and a page that tests for cookies with it takes its no-cookies path. Both ends move by the same amount, so a date in the page's past (a deletion) stays past.
    `max-age` needs no change. The browser reads a cookie date as UTC whatever zone follows it, and takes no date without a month name and a time, so only such a value is moved."""
    return ('var C=typeof Document==="function"&&Object.getOwnPropertyDescriptor(Document.prototype,"cookie");'
            'var M="(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)";'
            'function moved(v){if(!new RegExp(M,"i").test(v)||!/\\d:\\d{1,2}:\\d/.test(v))return v;'
            'var u=v.replace(/(?:\\s*(?:GMT|UTC)(?:[+-]\\d{4})?|\\s+[+-]\\d{4})?\\s*(?:\\(.*\\))?\\s*$/i,"")'      # a sign with no space or GMT before it is a date's hyphen
            '.replace(new RegExp("("+M+"[a-z]*[- ])([56]\\\\d)(?=\\\\s|$)","i"),function(_,m,y){return m+"20"+y});'      # the browser reads a year 50 to 69 as 20xx, Date.parse as 19xx
            'var t=D.parse(u+" GMT")-O;'
            'return isNaN(t)?v:new D(t).toUTCString()}'
            'if(C)Object.defineProperty(Document.prototype,"cookie",{configurable:true,enumerable:C.enumerable,get:C.get,set:function(c){'
            'C.set.call(this,String(c).split(";").map(function(part,i){'      # the first part is the cookie's name and value, whatever its name
            'var a=i&&/^(\\s*expires\\s*=)(.*)$/i.exec(part);return a?a[1]+moved(a[2]):part}).join(";"))}});')


def clock_script(clock):
    """The script put ahead of the shim (A11-754): `Date` starts at `clock` when the page loads and then runs at real speed, so a page that works out what it shows from today's date shows the same on any day it is
    read, and one that animates on `Date` still moves. Only the present is moved: `new Date(x)`, Date.UTC and Date.parse are the browser's own, and so are performance.now and requestAnimationFrame. A cookie's `expires` is moved back to the browser's clock (cookie_clock)."""
    return ('<script>(function(){"use strict";var D=Date,O=D.parse(' + json.dumps(clock) + ')-D.now();'
            'function now(){return D.now()+O}'
            'function F(){if(!new.target)return new D(now()).toString();'
            'return Reflect.construct(D,arguments.length?arguments:[now()],new.target)}'
            'Object.setPrototypeOf(F,D);F.prototype=D.prototype;'
            'Object.defineProperty(D.prototype,"constructor",{value:F,writable:true,configurable:true});'
            'var own={length:7,name:"Date",now:now,UTC:D.UTC,parse:D.parse};'
            'Object.keys(own).forEach(function(k){Object.defineProperty(F,k,{value:own[k],writable:k!=="length"&&k!=="name",configurable:true})});'
            'globalThis.Date=F;' + cookie_clock() + '})();</script>')


TIMER_FREEZE_MS = 1000
TIMER_MODES = ('frozen', 'live')
LONGEST_TIMER_MS = 2 ** 31 - 1      # the longest delay a browser keeps: a stopped timer waits this long, doing nothing


def timers_script():
    """The script put after the clock (A11-764): a `setTimeout` or `setInterval` asked for with a delay of TIMER_FREEZE_MS or more is accepted and never runs, so a carousel never turns and content a page shows on a timer of a second or
    more never shows, the same on every side that reads the page and whatever its speed. The id is a real timer's (a no-op at the longest delay), so `clearTimeout` and `clearInterval` still work. A shorter delay, and none, run as before:
    focus handlers, debounces and `setTimeout(0)` keep working."""
    return ('<script>(function(){"use strict";var T=window.setTimeout,I=window.setInterval,N=function(){};'
            'function frozen(d){d=Number(d);return d>=' + str(TIMER_FREEZE_MS) + '&&d<=' + str(LONGEST_TIMER_MS) + '}'      # a longer delay wraps in a browser and fires at once: it is left alone
            'window.setTimeout=function(f,d){return frozen(d)?T.call(this,N,' + str(LONGEST_TIMER_MS) + '):T.apply(this,arguments)};'
            'window.setInterval=function(f,d){return frozen(d)?I.call(this,N,' + str(LONGEST_TIMER_MS) + '):I.apply(this,arguments)};'
            '})();</script>')


def intervals_script(limit):
    """The script put after the clock and the timers (A11-838): a callback has at most `limit` live intervals. A further `setInterval` of it is not scheduled, and returns an id no real timer has, which `clearInterval` accepts."""
    return ('<script>(function(){"use strict";var S=window.setInterval,live=new Map(),owner=new Map(),refused=0;'
            'window.setInterval=function(f){var n=live.get(f)||0;'
            'if(typeof f==="function"&&n>=' + str(limit) + ')return -(++refused);'      # a real id is positive
            'var id=S.apply(this,arguments);if(typeof f==="function"){live.set(f,n+1);owner.set(id,f)}return id};'
            'function release(id){id=Number(id);var f=owner.get(id);if(!f)return;owner.delete(id);var n=live.get(f)-1;if(n)live.set(f,n);else live.delete(f)}'
            '["clearInterval","clearTimeout"].forEach(function(k){var C=window[k];window[k]=function(id){release(id);return C.call(this,id)}});'      # either clears an interval: they share their ids
            '})();</script>')


def clock_instant(text):
    """`text` (ISO 8601, `Z` accepted, no zone meaning UTC) as UTC with milliseconds and a `Z`, the one form the script and the index hold. Raises ValueError naming `text` where it is not an instant."""
    try:
        moment = datetime.datetime.fromisoformat(text.strip().replace('Z', '+00:00').replace('z', '+00:00'))
    except (ValueError, AttributeError): raise ValueError(f'not an ISO 8601 instant: {text!r}') from None
    if moment.tzinfo is None: moment = moment.replace(tzinfo=datetime.timezone.utc)
    return moment.astimezone(datetime.timezone.utc).isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def insert_first_in_head(html, script):
    """`script` as the first child of <head>, or where a head would start. A fragment (no head, html or doctype) is left as it is."""
    for pattern in (r'<head(?=[\s/>])[^>]*>', r'<html(?=[\s/>])[^>]*>', r'<!doctype[^>]*>'):
        found = re.search(pattern, html, re.I)
        if found: return html[:found.end()] + script + html[found.end():]
    return html


def unchecked_html(html):
    """The HTML without what would refuse the rewritten files: a <meta> content security policy, and the integrity hashes of scripts and style sheets."""
    html = re.sub(r'<meta\b[^>]*http-equiv\s*=\s*["\']?content-security-policy[^>]*>', '', html, flags=re.I)
    return re.sub(r'<(?:script|link)\b[^>]*>', lambda tag: re.sub(r'\sintegrity\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)', '', tag[0], flags=re.I), html, flags=re.I)


def rewritten(text, mime, own_hosts, other_hosts):
    if mime in HTML_TYPES: return insert_first_in_head(rewrite_references(unchecked_html(text), own_hosts, other_hosts), shim(own_hosts, other_hosts))
    return rewrite_references(text, own_hosts, other_hosts)


def is_rewritten(mime): return mime in REWRITTEN_TYPES or mime.endswith('+json')


def mime_of(content_type): return content_type.split(';')[0].strip().lower()


# ---- the snapshot: from a HAR

def content_type_of(response):
    header = next((h['value'] for h in response.get('headers', []) if h['name'].lower() == 'content-type'), None)
    return header or response.get('content', {}).get('mimeType') or 'application/octet-stream'


def body_of(response):
    content = response.get('content', {})
    text = content.get('text')
    if text is None: return b''
    return base64.b64decode(text) if content.get('encoding') == 'base64' else text.encode('utf-8', 'surrogateescape')


def first_responses(entries):
    """{(method, url): entry} of the answered requests: where one was made twice, the first answer. A partial answer (206) is not a file."""
    found = {}
    for entry in entries:
        status = entry['response'].get('status', 0)
        if status >= 100 and status != 206: found.setdefault((entry['request']['method'], without_fragment(entry['request']['url'])), entry)
    return found


def final_entry(found, method, url):
    """(url, entry) a request ends at once its redirects are followed, or (url, None) where the recording does not hold the end of them."""
    for _ in range(MAX_REDIRECTS):
        entry = found.get((method, url))
        if entry is None or not 300 <= entry['response']['status'] < 400: return url, entry
        target = entry['response'].get('redirectURL') or next((h['value'] for h in entry['response'].get('headers', []) if h['name'].lower() == 'location'), '')
        if not target: return url, None
        url = without_fragment(urllib.parse.urljoin(url, target))
    return url, None


def page_of(har_path, entries, found):
    """(the address asked for, the address the page ended at): the first request of a HAR is the page's navigation."""
    if not entries: raise ValueError(f'{har_path}: no request was recorded')
    requested = without_fragment(entries[0]['request']['url'])
    final, document = final_entry(found, 'GET', requested)
    if document is None or mime_of(content_type_of(document['response'])) not in HTML_TYPES: raise ValueError(f'{har_path}: the page {requested} has no HTML answer')
    return requested, final


def served_as(response, own_hosts, other_hosts):
    """(content type, body) the snapshot holds for a recorded answer: a text's references rewritten to the snapshot's own origin."""
    content_type, body = content_type_of(response), body_of(response)
    mime = mime_of(content_type)
    if not is_rewritten(mime): return content_type, body
    text = rewritten(body.decode('utf-8', 'surrogateescape'), mime, own_hosts, other_hosts)
    return f'{mime}; charset=utf-8', text.encode('utf-8', 'surrogateescape')      # the recording holds text as UTF-8, whatever the page declared


def recorded_at(log):
    """When the HAR was recorded: the first page's `startedDateTime`, else the first request's, else None."""
    started = [*(p.get('startedDateTime') for p in log.get('pages') or []), *(e.get('startedDateTime') for e in log['entries'])]
    return next((s for s in started if s), None)


def build(har_path, out, address=None, clock=None):
    """One HAR as a snapshot directory: each response body under its hash, and index.json. Its `clock` is `clock`, else the time the HAR was recorded (none where it holds no time)."""
    log = load(har_path)['log']
    entries = log['entries']
    clock = clock or recorded_at(log)
    if clock: clock = clock_instant(clock)
    found = first_responses(entries)
    requested, final = page_of(har_path, entries, found)
    own = list(dict.fromkeys([origin_of(final), origin_of(requested)]))
    own_hosts = {urllib.parse.urlsplit(o).netloc.lower() for o in own}
    other_hosts = {urllib.parse.urlsplit(url).netloc.lower() for _, url in found if url.startswith(('http://', 'https://'))} - own_hosts
    os.makedirs(out, exist_ok=True)
    index = {}
    for method, url in found:
        _, entry = final_entry(found, method, url)
        if entry is None: continue
        content_type, body = served_as(entry['response'], own_hosts, other_hosts)
        name = hashlib.sha256(body).hexdigest()
        with open(os.path.join(out, name), 'wb') as f: f.write(body)
        index[f'{method} {url}'] = {'status': entry['response']['status'], 'contentType': content_type, 'file': name}
    write_json(os.path.join(out, 'index.json'), {'address': address or requested, 'path': path_of(final), 'origins': own, **({'clock': clock} if clock else {}), 'entries': index})
    return len(index)


def build_all(har_dir, out, clock=None):
    """A snapshot for each page frozen_record.mjs recorded, named as its HAR is. Returns [(address, why not)] of the pages that have none."""
    if clock: clock_instant(clock)      # refused before any page is built
    failed = []
    for page in load(os.path.join(har_dir, 'census.json'))['pages']:
        if page.get('error'): failed.append((page['address'], page['error'])); continue
        try: build(os.path.join(har_dir, page['har']), os.path.join(out, os.path.splitext(page['har'])[0]), page['address'], clock)
        except (ValueError, OSError) as e: failed.append((page['address'], str(e)))
    return failed


def check_timers_mode(mode):
    if mode not in TIMER_MODES: raise ValueError(f'timers are one of {" or ".join(TIMER_MODES)}, not {mode!r}')
    return mode


def set_timers(root, mode):
    """Whether the pages' timers of a second or more run, for every snapshot under `root` (`frozen` or `live`), no body file touched. Returns how many were set."""
    check_timers_mode(mode)
    directories = snapshot_dirs(root)
    for directory in directories:
        path = os.path.join(directory, 'index.json')
        write_json_atomically(path, {**load(path), 'timers': mode})
    return len(directories)


def write_json_atomically(path, value):
    """A server starting while this runs reads the old file or the new one, never half of one."""
    temporary = f'{path}.{os.getpid()}.tmp'
    write_json(temporary, value)
    os.replace(temporary, path)


def set_clock(root, instant):
    """The clock of every snapshot under `root`, no body file touched. Returns how many were set."""
    clock = clock_instant(instant)
    directories = snapshot_dirs(root)
    for directory in directories:
        path = os.path.join(directory, 'index.json')
        write_json_atomically(path, {**load(path), 'clock': clock})
    return len(directories)


def earliest_captured_at(records_dir, port):
    """The earliest `capturedAt` (as clock_instant gives it) among `capture-host-<port>-*.json` in `records_dir`, or None where there is no such record. A record whose `capturedAt` is not an instant raises ValueError naming its file."""
    found = []
    for name in sorted(os.listdir(records_dir)):
        if not re.fullmatch(rf'capture-host-{port}-.+\.json', name): continue
        try: found.append(clock_instant(load(os.path.join(records_dir, name))['capturedAt']))
        except (ValueError, KeyError, TypeError): raise ValueError(f'{name}: no capturedAt that is an ISO 8601 instant') from None
    return min(found, default=None)


def set_clock_from_records(root, serve_json, records_dir):
    """Each snapshot under `root` gets as its clock the earliest `capturedAt` of the records of its page (the page's port in `serve_json`), no body file and no other key touched. Nothing is written if any record is unreadable.
    Returns (how many were set, the addresses of the snapshots with no record, left as they were)."""
    ports = {page['address']: page['port'] for page in load(serve_json)['pages']}
    planned, unrecorded = [], []
    for directory in snapshot_dirs(root):
        path = os.path.join(directory, 'index.json'); index = load(path)
        clock = earliest_captured_at(records_dir, ports[index['address']]) if index['address'] in ports else None
        if clock: planned.append((path, index, clock))
        else: unrecorded.append(index['address'])
    for path, index, clock in planned: write_json_atomically(path, {**index, 'clock': clock})
    return len(planned), unrecorded


# ---- serving

def recorded_urls(index, raw_path):
    """The recorded addresses a request path can be: another host's under /__o/<host>, else the page's own origins."""
    if not raw_path.startswith(PREFIX): return [origin + raw_path for origin in index['origins']]
    host, rest = re.match(r'([^/?]*)(.*)', raw_path[len(PREFIX):], re.S).groups()
    rest = rest if rest.startswith('/') else '/' + rest
    return [f'{scheme}://{host}{rest}' for scheme in ('https', 'http')]


def host_is_under(host, listed):
    """Whether a host is one of the listed ones or a subdomain of one, case ignored."""
    host = (host or '').lower()
    return any(host == entry or host.endswith('.' + entry) for entry in listed)


def is_blocked_player(url):
    """Whether one recorded address belongs to a listed video player: its host is a listed one, or under it."""
    return host_is_under(urllib.parse.urlsplit(url).hostname, VIDEO_PLAYERS['hosts'])


def is_consent_script(url):
    """Whether one recorded address is a consent-management script: its host is a listed one (or under it), or its path holds a listed script name."""
    parts = urllib.parse.urlsplit(url)
    if host_is_under(parts.hostname, CONSENT_MANAGEMENT['hosts']): return True
    path = parts.path.lower()
    return any(name.lower() in path for name in CONSENT_MANAGEMENT['script_names'])


def is_unserved_script(address, url):
    """Whether one recorded address is a script its page is served without (ONE_STATE_PAGES): a .js file whose path holds a listed name. It answers as one never recorded."""
    path = urllib.parse.urlsplit(url).path
    return path.endswith('.js') and any(name in path for name in ONE_STATE_PAGES.get(address, {}).get('unserved_scripts', ()))


def timers_of(index):
    """The timers mode one snapshot is served with: its page's own in ONE_STATE_PAGES, else its index's, so `set-timers` does not reach a listed page."""
    return ONE_STATE_PAGES.get(index['address'], {}).get('timers') or index.get('timers')


def without_inline_script(html, marker):
    """The document without its one inline script that holds `marker`. Raises ValueError where none does, or more than one: the list no longer describes the page."""
    found = [script for script in re.finditer(r'<script\b(?P<attributes>[^>]*)>(?P<text>.*?)</script\b[^>]*>', html, re.I | re.S)
             if marker in script['text'] and not re.search(r'\ssrc\s*=', script['attributes'], re.I)]
    if len(found) != 1: raise ValueError(f'{len(found)} inline scripts hold {marker!r}, not 1')
    return html[:found[0].start()] + html[found[0].end():]


def datatables_answer(html, table_id):
    """The JSON a DataTables request is answered with: the rows the document's own table holds, each cell's inner HTML, out of the document's own `total_items`. It has no `draw`: DataTables takes such an answer whatever draw it
    asked for, and drops one with an old number, which leaves "Loading..." on the page."""
    table = re.search(rf'<table\b[^>]*\sid="{re.escape(table_id)}"[^>]*>.*?<tbody\b[^>]*>(?P<body>.*?)</tbody>', html, re.I | re.S)
    total = re.search(r'"total_items":(\d+)', html)
    rows = [cells_of(row) for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', table['body'], re.I | re.S)] if table else []
    if not rows or not total: raise ValueError(f'the document has no table {table_id!r} with rows and a total')
    return json.dumps({'recordsTotal': int(total[1]), 'recordsFiltered': int(total[1]), 'data': rows}, ensure_ascii=False).encode('utf-8', 'surrogateescape')


def edited_script(directory, index, path_part, edits):
    """(file, bytes) of the one recorded .js file whose path holds `path_part`, with the text of each edit replaced. Raises ValueError where the file or a text is not there exactly once."""
    paths = {key: urllib.parse.urlsplit(key.split(' ', 1)[1]).path for key in index['entries']}
    files = {index['entries'][key]['file'] for key, path in paths.items() if path.endswith('.js') and path_part in path}
    if len(files) != 1: raise ValueError(f'{len(files)} recorded scripts are at {path_part!r}, not 1')
    (name,) = files
    with open(os.path.join(directory, name), 'rb') as f: script = f.read()
    for text, replacement in edits:
        held = script.count(text.encode())
        if held != 1: raise ValueError(f'the script at {path_part!r} holds {text!r} {held} times, not once')
        script = script.replace(text.encode(), replacement.encode())
    return name, script


def document_of(directory, index):
    """(file, HTML) of the page's own document."""
    name = index['entries'][f'GET {index["origins"][0]}{index["path"]}']['file']
    with open(os.path.join(directory, name), 'rb') as f: return name, f.read().decode('utf-8', 'surrogateescape')


def cells_of(row): return [cell.strip() for cell in re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)]


def page_repairs(directory, index):
    """{bodies: {file: the bytes served in its place}, answers: {request path: JSON bytes}} of one snapshot, from its page's `script_edits`, `removed_inline_scripts` and `answers`. Raises ValueError naming the page where its snapshot does not hold what they name."""
    listed = ONE_STATE_PAGES.get(index['address'], {})
    markers, tables = listed.get('removed_inline_scripts', ()), listed.get('answers', {})
    bodies, answers = {}, {}
    try:
        for path_part, edits in listed.get('script_edits', {}).items():
            name, script = edited_script(directory, index, path_part, edits)
            if name in bodies: raise ValueError(f'two entries are of the script at {path_part!r}')      # each starts from the recorded file, so the second would undo the first
            bodies[name] = script
        if markers or tables:
            document, html = document_of(directory, index)
            answers = {path: datatables_answer(html, table_id) for path, table_id in tables.items()}
            for marker in markers: html = without_inline_script(html, marker)
            bodies[document] = html.encode('utf-8', 'surrogateescape')
    except ValueError as e: raise ValueError(f'{index["address"]}: {e}') from None
    return {'bodies': bodies, 'answers': answers}


def with_document_origin(index):
    """The index as it is served: a page listed with a `document_origin` has that origin first, so that its path answers that origin's document and root-relative requests find that origin's files. Raises ValueError naming the
    page where no HTML document with status 200 is recorded there."""
    origin = ONE_STATE_PAGES.get(index['address'], {}).get('document_origin')
    if not origin: return index
    address = f'{origin}{index["path"]}'
    document = index['entries'].get(f'GET {address}')
    if not document or document['status'] != 200 or mime_of(document['contentType']) not in HTML_TYPES: raise ValueError(f'{index["address"]}: no HTML document with status 200 is recorded at {address}')
    return {**index, 'origins': [origin, *(other for other in index['origins'] if other != origin)]}


# What a request is answered with: (status, content type, body). The body is bytes the server made or repaired, or a RecordedFile it sends as it is. A blocked request has no body at all.
BLOCKED = (204, None, None)


class RecordedFile(str):
    """The name of a snapshot file served unchanged: its sha256, so that it stands for its bytes without being read."""


def mirrored_path(index, path, referer):
    """`/__o/<host><path>` for a root `path` asked for by a document under /__o/<host>/ (`referer`), where the page is listed with `mirrored_root_paths`; else None. A frame saved from another host asks for its files so."""
    if not ONE_STATE_PAGES.get(index['address'], {}).get('mirrored_root_paths') or not path.startswith('/') or path.startswith(PREFIX): return None
    try: asked_by = urllib.parse.urlsplit(referer or '').path
    except ValueError: return None
    found = re.match(re.escape(PREFIX) + r'([^/]+)', asked_by)
    return PREFIX + found[1] + path if found else None


def answer_for(directory, index, repairs, add_scripts, method, path, referer=None):
    """What the server of one snapshot answers to `method path`, asked for by `referer`. `add_scripts(body)` is what puts the server's scripts into an HTML body (with_scripts, or a handler's own: results/dev-loop/a11-937/cut_pages.py)."""
    answer = own_answer(directory, index, repairs, add_scripts, method, path)
    mirrored = mirrored_path(index, path, referer) if answer[0] == 404 else None
    if not mirrored: return answer
    found = own_answer(directory, index, repairs, add_scripts, method, mirrored)
    return answer if found[0] == 404 else found


def own_answer(directory, index, repairs, add_scripts, method, path):
    """The answer to `method path` itself, whoever asks."""
    urls = recorded_urls(index, path)
    if any(is_consent_script(url) or is_blocked_player(url) for url in urls): return BLOCKED
    made = repairs['answers'].get(path.partition('?')[0]) if method == 'GET' else None
    if made is not None: return 200, 'application/json; charset=utf-8', made
    unserved = any(is_unserved_script(index['address'], url) for url in urls)
    entry = None if unserved else next((e for e in (index['entries'].get(f'{method} {url}') for url in urls) if e), None)
    if not entry: return 404, None, b''
    name = entry['file']
    body = repairs['bodies'][name] if name in repairs['bodies'] else RecordedFile(name)
    if mime_of(entry['contentType']) in HTML_TYPES: body = add_scripts(body_bytes(directory, body))
    return entry['status'], entry['contentType'], body


def body_bytes(directory, body):
    if not isinstance(body, RecordedFile): return body
    with open(os.path.join(directory, body), 'rb') as f: return f.read()


def with_scripts(index, body):
    """The page's HTML with the clock script, the timers script, then the intervals script first in its head: the clock where the snapshot's index holds one, the timers where `timers_of` says frozen, the intervals where the page is listed with a limit."""
    limit = ONE_STATE_PAGES.get(index['address'], {}).get('max_intervals_per_callback')
    scripts = (clock_script(index['clock']) if index.get('clock') else '') + (timers_script() if timers_of(index) == 'frozen' else '') + (intervals_script(limit) if limit else '')
    if not scripts: return body
    return insert_first_in_head(body.decode('utf-8', 'surrogateescape'), scripts).encode('utf-8', 'surrogateescape')


def request_path(index, url):
    """The path the browser asks the snapshot's server for a recorded address."""
    path = path_of(url)
    if origin_of(url) not in index['origins']: path = PREFIX + urllib.parse.urlsplit(url).netloc + path
    return urllib.parse.quote(path, safe=string.punctuation)


def recorded_requests(directory):
    """(method, path) of every request the snapshot recorded, and of every one its repairs answer. A page served as another origin's document is asked for that origin's files both root-relative and under /__o."""
    index = load(os.path.join(directory, 'index.json'))
    asked, readings = [key.split(' ', 1) for key in index['entries']], (index, with_document_origin(index))
    recorded = dict.fromkeys((method, request_path(reading, url)) for reading in readings for method, url in asked)      # each once, in order
    return [*recorded, *(('GET', path) for path in ONE_STATE_PAGES.get(index['address'], {}).get('answers', {}))]


def mirrored_requests(directory, index, repairs):
    """(method, root path, host) of every recorded file of a mirrored host whose root path is itself a 404: what only `mirrored_root_paths` can answer, whether or not this page is listed with it. No recorded request reaches these."""
    asked = (key.split(' ', 1) for key in index['entries'])
    mirrored = dict.fromkeys((method, urllib.parse.quote(path_of(url), safe=string.punctuation), urllib.parse.urlsplit(url).netloc) for method, url in asked if origin_of(url) not in index['origins'])
    return [(method, path, host) for method, path, host in mirrored if own_answer(directory, index, repairs, lambda body: body, method, path)[0] == 404]


def served_hash(directory, index, repairs):
    """What this code serves for one page, as one hash (served_by.py). A request the rule of `mirrored_root_paths` answers is named `<path> <host>`: a path holds no space."""
    def answer(method, asked):
        path, _, host = asked.partition(' ')
        return answer_for(directory, index, repairs, functools.partial(with_scripts, index), method, path, f'{PREFIX}{host}/' if host else None)

    mirrored = [(method, f'{path} {host}') for method, path, host in mirrored_requests(directory, index, repairs) if answer(method, f'{path} {host}')[0] != 404]      # none where the page is not listed
    return served_by.page_hash([*recorded_requests(directory), *mirrored], answer, CONTENT_SECURITY_POLICY)


def loaded_snapshot(directory):
    """(index, repairs) as the snapshot is served. Raises ValueError where the code's lists no longer fit it."""
    index = with_document_origin(load(os.path.join(directory, 'index.json')))
    return index, page_repairs(directory, index)


class SnapshotHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def __init__(self, *args, snapshot, index, repairs, **kwargs):
        self.snapshot, self.index, self.repairs = snapshot, index, repairs
        super().__init__(*args, **kwargs)

    def answer(self):
        length = int(self.headers.get('Content-Length') or 0)
        if length: self.rfile.read(length)
        method = 'GET' if self.command == 'HEAD' else self.command
        status, content_type, body = answer_for(self.snapshot, self.index, self.repairs, self.with_scripts, method, self.path, self.headers.get('Referer'))
        if body is None: return self.answer_empty()
        self.answer_with(status, content_type, body_bytes(self.snapshot, body))

    def with_scripts(self, body): return with_scripts(self.index, body)

    def answer_with(self, status, content_type, body):
        self.send_response(status)
        if content_type: self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', CONTENT_SECURITY_POLICY)
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(body)

    def answer_empty(self):
        """A 204 ends at its headers: no Content-Type, no Content-Length (RFC 9110 section 8.6)."""
        self.send_response(204)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Security-Policy', CONTENT_SECURITY_POLICY)
        self.end_headers()

    do_GET = do_HEAD = do_POST = do_OPTIONS = do_PUT = do_DELETE = do_PATCH = answer


class SnapshotServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128      # a browser opens many connections at once; the default of 5 drops some

    def handle_error(self, request, client_address):
        """A browser that hung up while its request was read or its reply written is no fault: nothing is logged."""
        if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError)): return
        super().handle_error(request, client_address)


def snapshot_dirs(root):
    return sorted(os.path.join(root, d) for d in os.listdir(root) if os.path.exists(os.path.join(root, d, 'index.json')))


def servers_for(root, bind, base_port):
    """[(server, {address, port, path, url})] for each snapshot under `root`, page i on base_port + i (0: an ephemeral port each)."""
    return servers_on(root, bind, [(directory, base_port + i if base_port else 0) for i, directory in enumerate(snapshot_dirs(root))])


def recorded_servers(home, root, bind):
    """(`servers_for`'s, the entries of `home`'s serve.json that no snapshot is served for) with each snapshot under `root` on the port its address has there (A11-1238): a home whose snapshots were partly removed keeps its ports,
    and a port whose page is gone stays unused. Raises ValueError where nothing is recorded, or a snapshot's address is not: it would have no port."""
    entries = snapshot_homes.serve_json(home).get('pages', [])
    if not entries: raise ValueError(f'no {home}/serve.json: the ports of its pages are not known')
    ports = {page['address']: page['port'] for page in entries}
    if len(ports) != len(entries): raise ValueError(f'{home}/serve.json records an address twice')
    planned = []
    for directory in snapshot_dirs(root):
        address = load(os.path.join(directory, 'index.json'))['address']
        if address not in ports: raise ValueError(f'{home}/serve.json records no port for the snapshot {os.path.basename(directory)}')
        planned.append((directory, ports[address]))
    servers = servers_on(root, bind, planned)
    served = {page['port'] for _, page in servers}
    return servers, [page for page in entries if page['port'] not in served]


def servers_on(root, bind, planned):
    """The servers of `planned`, [(snapshot folder under `root`, port)]."""
    if bind in EVERY_INTERFACE: raise ValueError(f'--bind {bind!r} is every interface: name the one address the fleet reaches')
    found = []
    try:
        for directory, port_asked in planned:
            index, repairs = loaded_snapshot(directory)
            handler = functools.partial(SnapshotHandler, snapshot=directory, index=index, repairs=repairs)
            server = SnapshotServer((bind, port_asked), handler)
            port = server.server_address[1]
            found.append((server, {'address': index['address'], 'port': port, 'path': index['path'], 'url': f'http://{bind}:{port}{index["path"]}'}))
    except BaseException:      # a home is served whole or not at all
        for server, _ in found: server.server_close()
        raise
    if not found: raise ValueError(f'no snapshot under {root}')
    return found


def recorded_pages(home):
    """[(port, address)] of the home's serve.json, in port order; [] where there is none."""
    return sorted((page['port'], page['address']) for page in snapshot_homes.serve_json(home).get('pages', []))


def serve_in_background(servers):
    for server in servers: threading.Thread(target=server.serve_forever, args=(SHUTDOWN_POLL_SECONDS,), daemon=True).start()


def recorded_base_port(home, root):
    """The first port of the home's recorded block. Raises ValueError where serve.json is missing, or where a server over `root` from that port would not give every address the port it records: no address may change."""
    recorded = recorded_pages(home)
    if not recorded: raise ValueError(f'no {home}/serve.json: the ports of its pages are not known')
    first = recorded[0][0]
    check_recorded(home, root, first, recorded)
    return first


def check_recorded(home, root, base_port, recorded):
    now = [(base_port + i, load(os.path.join(directory, 'index.json'))['address']) for i, directory in enumerate(snapshot_dirs(root))]
    if now != recorded: raise ValueError(f'{home}/serve.json records other pages or ports than its snapshots would be served on: it is left as it is')


def check_if_recorded(home, root, base_port):
    """Whether `home` records ports. Raises where it does and a server over `root` from `base_port` would not give them; with ephemeral ports (0) there is no address to keep."""
    recorded = recorded_pages(home)
    if recorded and base_port: check_recorded(home, root, base_port, recorded)
    return bool(recorded)


def refuse_to_renumber(home):
    """A11-1241: a server numbered by place must not put another page on a recorded port. The record is held beside `--out`, and beside the snapshots folder where that is another."""
    if not home.base_port: return
    folders = dict.fromkeys((home.folder, os.path.dirname(os.path.abspath(home.root))))
    try: recorded = [check_if_recorded(folder, home.root, home.base_port) for folder in folders]
    except ValueError as e:
        raise ValueError(f'{e}. `--recorded` keeps the ports of the serve.json beside `--out`; removing the serve.json named here numbers the home anew') from None
    if not any(recorded):
        print(f'no serve.json records these pages: they are numbered by place from port {home.base_port}. A copy of a home keeps its ports only with its serve.json and `--recorded`', file=sys.stderr, flush=True)


class Home:
    """One home of saved pages. `base_port` is None for a home rounds.txt names: its own serve.json says it."""
    def __init__(self, root, out, base_port=None, recorded=False):
        self.root, self.out, self.base_port, self.recorded = root, out, base_port, recorded
        self.unserved = []      # entries of serve.json with no snapshot: written back, so that no port is ever lost (A11-1238)
        self.folder = os.path.dirname(os.path.abspath(out))
        self.name = os.path.basename(self.folder)
        self.found, self.said = [], None

    def bound(self, bind):
        """The home's servers, bound and not yet serving. Raises where the home cannot be served whole."""
        if self.base_port is None: return servers_for(self.root, bind, recorded_base_port(self.folder, self.root))
        check_if_recorded(self.folder, self.root, self.base_port)      # the home on the command line: with nothing recorded yet there is no address to keep
        return servers_for(self.root, bind, self.base_port)

    def start(self, bind):
        """Whether the home is served. Why it is not is said once, until it changes."""
        try:
            if not os.path.isdir(self.root): raise ValueError(f'no folder {self.root}')
            with snapshot_homes.starting(self.folder, wait=False):
                self.found = self.bound(bind)
        except BlockingIOError: self.say_why_not('a reading is starting a server of it')
        except Exception as e: self.say_why_not(str(e) or type(e).__name__)      # whatever one home's files hold, it does not stop the others
        else:
            serve_in_background(server for server, _ in self.found)
            return True
        return False

    def say_why_not(self, why):
        if why != self.said: print(f'not serving {self.name}: {why}', file=sys.stderr, flush=True)
        self.said = why

    def published(self, bind, server_facts):
        """Whether the home, its pages served, could be hashed and written down. Where it could not, its ports are let go: nothing says what they would serve."""
        try: publish(self, bind, server_facts)
        except Exception as e:
            shut_down([server for server, _ in self.found])
            self.found = []
            self.say_why_not(str(e) or type(e).__name__)
            return False
        return True


def publish(home, bind, server_facts):
    """The home's serve.json and its line of the served log. Hashed once the pages are served: reading every page's snapshot takes seconds, which a restart must not add to the time no page answers."""
    pages = [{**page, 'served': served_hash(*(server.RequestHandlerClass.keywords[k] for k in ('snapshot', 'index', 'repairs')))} for server, page in home.found]
    write_json_atomically(home.out, {'bind': bind, 'server': server_facts, 'pages': sorted(pages + home.unserved, key=lambda page: page['port']) if home.unserved else pages})
    served_by.log_start(home.folder, server_facts, pages)


def shut_down(servers):
    """Side by side: each waits for its own poll."""
    stopping = [threading.Thread(target=server.shutdown) for server in servers]
    for thread in stopping: thread.start()
    for thread in stopping: thread.join()
    for server in servers: server.server_close()


def standing_homes(first, rounds_file):
    """`first` and the homes `rounds_file` names. A rounds file that cannot be read is named, and `first` is served."""
    try: folders = snapshot_homes.extra_homes(rounds_file, first.folder)
    except (OSError, ValueError) as e:
        print(f'no homes of {rounds_file}: {e}', file=sys.stderr, flush=True)
        folders = []
    return [first, *(Home(os.path.join(folder, 'snapshots'), os.path.join(folder, 'serve.json')) for folder in folders)]


def ready_line(homes):
    indexes = [server.RequestHandlerClass.keywords['index'] for home in homes for server, _ in home.found]
    with_a_clock, with_frozen_timers = sum(1 for index in indexes if index.get('clock')), sum(1 for index in indexes if timers_of(index) == 'frozen')
    return f'ready {len(indexes)} pages, {with_a_clock} with a clock, {with_frozen_timers} with frozen timers'


def serve_one_home(home, bind, server_facts_of):
    """One home, as a run serves it: whatever stops it ends the program."""
    if home.recorded: home.found, home.unserved = recorded_servers(home.folder, home.root, bind)
    else:
        refuse_to_renumber(home)
        home.found = servers_for(home.root, bind, home.base_port)
    serve_in_background(server for server, _ in home.found)
    publish(home, bind, server_facts_of())
    return [home], []


def serve_standing_homes(first, bind, rounds_file, server_facts_of):
    """(the homes served, those still to be tried) of `first` and the homes `rounds_file` names."""
    homes = standing_homes(first, rounds_file)
    started = [home for home in homes if home.start(bind)]
    served = []
    if started:
        server_facts = server_facts_of()
        served = [home for home in started if home.published(bind, server_facts)]
    if not served: sys.exit('no home of saved pages can be served')
    return served, [home for home in homes if home not in served]


OPEN_FILES = 65536


def allow_many_connections():
    """One process serves every page, and each connection and each file it reads counts against its limit of open files, of which a login starts with 1024. Past it a connection is dropped or a file cannot be read, and the
    page a browser shows lacks it: so the process asks for what the system allows it, OPEN_FILES at most (A11-228)."""
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    wanted = OPEN_FILES if hard == resource.RLIM_INFINITY else min(OPEN_FILES, hard)
    if soft != resource.RLIM_INFINITY and soft < wanted: resource.setrlimit(resource.RLIMIT_NOFILE, (wanted, hard))


def serve(root, bind, base_port, out, rounds_file=None, retry_seconds=RETRY_SECONDS, recorded=False):
    allow_many_connections()
    stop = threading.Event()
    for name in (signal.SIGINT, signal.SIGTERM): signal.signal(name, lambda *_: stop.set())

    @functools.cache      # asked once the first pages are served: it reads git, and each home says the same of this process
    def server_facts_of():
        if rounds_file is None: return served_by.server_facts()
        return {**served_by.server_facts(also=(rounds_file,)), 'standing': True}

    first = Home(root, out, base_port, recorded)
    served, pending = serve_one_home(first, bind, server_facts_of) if rounds_file is None else serve_standing_homes(first, bind, rounds_file, server_facts_of)
    print(ready_line(served), flush=True)
    while not stop.wait(retry_seconds if pending else None):
        for home in [home for home in pending if home.start(bind) and home.published(bind, server_facts_of())]:
            print(f'now serving {home.name}: {len(home.found)} pages', flush=True)
            pending.remove(home); served.append(home)
    shut_down([server for home in served for server, _ in home.found])
    for home in served: served_by.log_stop(home.folder, server_facts_of())


# ---- the fidelity gate and the pages file

def off_by_too_much(live, snapshot): return abs(snapshot - live) > WITHIN * live


def opened_dialogs(*censuses):
    """The types of the JavaScript dialogs (`alert`, `confirm`, `prompt`) any of the loads opened, each once, in the order met. A census from before A11-739 has none listed."""
    return list(dict.fromkeys(kind for census in censuses for kind in census.get('dialogs', [])))


def fidelity_problem(live, snapshot):
    """Why a snapshot is not a copy of the page as it was loaded live, or None."""
    if snapshot and snapshot.get('left'): return f'the snapshot navigated off its server, to {snapshot["left"][0]}'      # whatever else it holds: the live page matches itself
    for side, census in (('the live load', live), ('the snapshot load', snapshot)):
        if census is None or census.get('error'): return f'{side} failed: {(census or {}).get("error", "no reading")}'
    dialogs = opened_dialogs(live, snapshot)
    if dialogs: return f'opens a JavaScript dialog on load ({", ".join(dialogs)})'
    if live['title'].strip() != snapshot['title'].strip(): return f'the title is {snapshot["title"]!r}, live {live["title"]!r}'
    wrong = [f'{k} {snapshot[k]}, live {live[k]}' for k in ('headings', 'links') if off_by_too_much(live[k], snapshot[k])]
    return f'more than {WITHIN:.0%} from the live load: ' + '; '.join(wrong) if wrong else None


def check(live, snapshot):
    """{kept: [address], dropped: [{address, reason}]} over every page of the live census."""
    served = {p['address']: p for p in snapshot['pages']}
    kept, dropped = [], []
    for page in live['pages']:
        reason = fidelity_problem(page, served.get(page['address']))
        if reason: dropped.append({'address': page['address'], 'reason': reason})
        else: kept.append(page['address'])
    return {'kept': kept, 'dropped': dropped}


def frozen_pages(dev, served, kept=None):
    """(the pages file with `capture-host` for the server's address, the same with the real one). A page with no snapshot, or one the gate dropped, is in neither."""
    by_address = {p['address']: p for p in served['pages']}
    named, real = [], []
    for page in dev['sample']:
        found = by_address.get(page['address'])
        if not found or (kept is not None and page['address'] not in kept): continue
        for sample, host in ((named, fc.SERVER_NAME), (real, served['bind'])):
            url = f'http://{host}:{found["port"]}{found["path"]}'
            sample.append({**page, 'url': url, 'address': url, 'live': page['address']})
    return {'rule': NOTE, 'sample': named}, {'rule': NOTE, 'sample': real}


def live_pages(frozen):
    """The frozen pages file's pages at their live addresses: the other side of the same set."""
    return {'rule': NOTE, 'sample': [{**p, 'url': p['live'], 'address': p['live']} for p in frozen['sample']]}


# ---- the fleet's records and Foresay's report

def served_to(events, page, captured_at):
    """What served `page` (by its capture-host address) when it was captured, or None."""
    url = urllib.parse.urlsplit(page)
    if url.hostname != fc.SERVER_NAME or not captured_at: return None
    return served_by.served_at(events, url.port, url.path + (f'?{url.query}' if url.query else ''), captured_at)


def collect(job_dir, out, served_log=None):
    """The records of a fetched job under the names measure.py reads, and what `round2_records.py pack` needs to know of the job, with what served each capture where the server's log (`served_log`) says (A11-941): the records
    themselves stay as the box wrote them. Nothing is written where the boxes did not agree on every version."""
    manifest = load(os.path.join(job_dir, 'manifest.json'))
    agreement = manifest['agreement']
    if not agreement['consistent']:
        sys.exit(f'{manifest["job"]}: the boxes do not agree on every version, so no record is written:\n  ' + '\n  '.join(agreement['mismatches'] or ['(no mismatch was named)']))
    names, written, servers = {}, [], {}
    events = served_by.read_log(served_log) if served_log else []
    os.makedirs(out, exist_ok=True)
    for entry in (e for e in manifest['captures'] if e['status'] in ('done', 'failed')):
        page = fc.named(entry['page'], [entry['page']])
        name = capture_fleet.file_name(page, entry['pass'])
        record = json.loads(fc.named(json.dumps(fc.record_of(entry, job_dir)), manifest['pages']))
        fc.write_record(out, name, record)
        names.setdefault(page, {})[str(entry['pass'])] = name
        written.append((entry['box'], entry['pass'], page, record['status']))
        served = served_to(events, page, record.get('capturedAt'))
        if served: servers.setdefault(page, {})[str(entry['pass'])] = served
    fc.write_pending(out, manifest['job'], manifest['label'], names, submittedAt=manifest['submittedAt'], **({'servedBy': servers} if servers else {}))      # without it, the time of this collect is kept
    return written


def renamed(value, pattern):
    """`value` from a Playwright JSON report with the pattern's host named, the attachments' bodies too: they are base64, and hold the predictions."""
    if isinstance(value, str): return pattern.sub(fc.SERVER_NAME, value)
    if isinstance(value, list): return [renamed(v, pattern) for v in value]
    if not isinstance(value, dict): return value
    out = {k: renamed(v, pattern) for k, v in value.items()}
    if 'contentType' in value and isinstance(value.get('body'), str):
        body = base64.b64decode(value['body']).decode('utf-8', 'surrogateescape')
        out['body'] = base64.b64encode(renamed(body, pattern).encode('utf-8', 'surrogateescape')).decode('ascii')
    return out


def name_report(text, host): return json.dumps(renamed(json.loads(text), re.compile(rf'(?<![\d.]){re.escape(host)}(?!\.?\d)')), ensure_ascii=False)


# ---- what is committed

def holding(directory, host):
    """The files of `directory` that hold `host`, a packed record by its archive and name: a search of the files as they are on disk does not see inside one."""
    found, wanted = [], host.encode()
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        if os.path.isdir(path): found += [f'{name}/{held}' for held in holding(path, host)]
        elif name.endswith('.tar.gz'):
            with tarfile.open(path) as archive:
                found += [f'{name}: {entry.name}' for entry in archive.getmembers() if entry.isfile() and wanted in archive.extractfile(entry).read()]
        else:
            with open(path, 'rb') as f:
                if wanted in f.read(): found.append(name)
    return found


def refuse_address(directory, host):
    """The repository is public: the server's address is in no file of the results."""
    found = holding(directory, host)
    if found: sys.exit('these hold the server\'s address, commit none of them:\n  ' + '\n  '.join(found))


# ---- the two sides

def round_dirs(score_dir, side): return tuple(os.path.join(score_dir, side, name) for name in ('round', 'records'))


def make_sides(pages_file, results, frozen_records, score_dir):
    """`<score>/frozen/round` and `<score>/live/round`, each with its pages file and packed records, as round2_records.py reads a round. The live side is the same pages at their live addresses, with the records
    their rounds committed."""
    frozen = load(pages_file)
    frozen_round, _ = round_dirs(score_dir, 'frozen')
    write_json(os.path.join(frozen_round, records.PAGES), frozen)
    records.pack(frozen_records, frozen_round)
    records.unpack(frozen_round, round_dirs(score_dir, 'frozen')[1])      # measure.py reads each side's records from its own folder
    live_round, live_records = round_dirs(score_dir, 'live')
    write_json(os.path.join(live_round, records.PAGES), live_pages(frozen))
    for name in sorted({p['round'] for p in frozen['sample']}):
        round_dir = os.path.join(results, name)
        records.unpack(round_dir, live_records)
        for job in load(os.path.join(round_dir, records.JOBS))['jobs']:
            write_json(os.path.join(live_records, records.PENDING, job['job'] + '.json'), job)
    records.pack(live_records, live_round)


def share(agreed, units): return {'agreed': agreed, 'units': units, 'rate': round(100 * agreed / units, 1) if units else None}


def compared_pages(agreement): return {address for address, status in agreement['status'].items() if status['status'] == 'comparable'}


def units_of(agreement, addresses):
    rows = [r for r in agreement['rows'] if r['kind'] == 'fleet-vs-passive' and r['address'] in addresses]
    return share(sum(r['ok'] for r in rows), len(rows))


def side_figures(score_dir, side):
    """{build: the figure, the figure with `fleet-differs`, the fleet against itself and the classes} of one scored side."""
    round_dir, _ = round_dirs(score_dir, side)
    out = {}
    for bar in records.bars(round_dir):
        ceiling = load(os.path.join(round_dir, 'held-out', bar['build'], bar['reading'], 'rates.json'))['ceiling']
        with_them = bar['withFleetDiffers']
        out[bar['build']] = {'pages': bar['pages'], **share(bar['agreed'], bar['units']), 'withFleetDiffers': share(with_them['agreed'], with_them['units']),
                             'fleetSelf': share(ceiling['agreed'], ceiling['units']), 'classes': [{**c, 'share': share(c['count'], bar['units'])['rate']} for c in bar['classes']]}
    return out


def over_pages(found, live_of, frozen_addresses):
    """Both sides' figures over the same pages, given by their frozen addresses."""
    return {'pages': len(frozen_addresses), 'live': units_of(found['live'], {live_of[a] for a in frozen_addresses}), 'frozen': units_of(found['frozen'], frozen_addresses)}


def figures(pages_file, score_dir):
    """Both sides' figures for each build, and each side's over the pages compared on BOTH (a page one side could not compare would otherwise move one figure and not the other), also round by round: the live side is read
    against each round's own records, which are not the same age."""
    sample = load(pages_file)['sample']
    live_of = {p['address']: p['live'] for p in sample}
    round_of = {p['address']: p['round'] for p in sample}
    sides = {side: side_figures(score_dir, side) for side in FIGURE_SIDES}
    same = {}
    for build in sides['frozen']:
        found = {side: load(os.path.join(score_dir, side, 'work', 'held-out', build, READING, 'agreement.json')) for side in FIGURE_SIDES}
        live_pages = compared_pages(found['live'])
        both = {frozen for frozen in compared_pages(found['frozen']) if live_of[frozen] in live_pages}
        same[build] = {**over_pages(found, live_of, both), 'byRound': {name: over_pages(found, live_of, {a for a in both if round_of[a] == name}) for name in sorted(set(round_of.values()))}}
    return {'note': NOTE, 'sides': sides, 'samePages': same}


def table(found):
    """The figures as the write-up's table."""
    def cell(s): return f'{s["rate"]}% ({s["agreed"]} of {s["units"]})' if s['units'] else 'n/a'
    lines = ['| Chromium build | pages | pages compared | figure | with `fleet-differs` | the fleet agrees with itself |', '|---|---|---|---|---|---|']
    lines += [f'| {build} | {side} | {f["pages"]} | {cell(f)} | {cell(f["withFleetDiffers"])} | {cell(f["fleetSelf"])} |'
              for build in found['samePages'] for side in FIGURE_SIDES for f in [found['sides'][side][build]]]
    lines += ['', '| Chromium build | pages compared on both sides | live | frozen |', '|---|---|---|---|']
    lines += [f'| {build} | {s["pages"]} | {cell(s["live"])} | {cell(s["frozen"])} |' for build, s in found['samePages'].items()]
    lines += ['', '| Chromium build | round, pages compared on both sides | pages | live | frozen |', '|---|---|---|---|---|']
    lines += [f'| {build} | {name} | {r["pages"]} | {cell(r["live"])} | {cell(r["frozen"])} |' for build, s in found['samePages'].items() for name, r in s['byRound'].items()]
    return '\n'.join(lines)


# ---- the command line

def parser():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    def command(name, *positionals):
        p = sub.add_parser(name)
        for positional in positionals: p.add_argument(positional)
        return p
    d = command('dev', 'out'); d.add_argument('rounds', nargs='+'); d.add_argument('--captured-only', action='append', default=[])
    b = command('build', 'har', 'out'); b.add_argument('--address'); b.add_argument('--clock')
    command('build-all', 'hars', 'out').add_argument('--clock')
    command('set-clock', 'snapshots', 'instant')
    command('set-clock-from-records', 'snapshots', 'serve', 'records')
    command('set-timers', 'snapshots', 'mode')
    s = command('serve', 'snapshots'); s.add_argument('--bind', required=True); s.add_argument('--out', required=True)
    ports = s.add_mutually_exclusive_group(required=True); ports.add_argument('--base-port', type=int); ports.add_argument('--recorded', action='store_true', help="each snapshot on the port serve.json (--out) records of it")
    s.add_argument('--rounds'); s.add_argument('--retry-seconds', type=float, default=RETRY_SECONDS)
    command('check', 'live', 'snapshot', 'out')
    p = command('pages', 'dev', 'served', 'out'); p.add_argument('--real'); p.add_argument('--check'); p.add_argument('--records')
    command('live-pages', 'pages', 'out')
    command('collect', 'job', 'out').add_argument('--served-log')
    command('check-served', 'snapshots')
    command('name-report', 'report', 'host', 'out')
    command('sides', 'pages', 'results', 'records', 'score')
    command('figures', 'pages', 'score', 'out')
    command('refuse-address', 'results', 'host')
    return ap


def run_pages(a):
    kept = set(load(a.check)['kept']) if a.check else None
    named, real = frozen_pages(load(a.dev), load(a.served), kept)
    if a.records: named, real = (capture_viewport.with_viewports(pages, capture_viewport.records_in_dir(a.records)) for pages in (named, real))
    write_json(a.out, named)
    if a.real: write_json(a.real, real)
    print(f'{len(named["sample"])} frozen pages')


def main(argv):
    a = parser().parse_args(argv)
    if a.command == 'dev':
        dev = dev_pages(a.rounds, a.captured_only); write_json(a.out, dev)
        print(f'{len(dev["sample"])} development pages')
    elif a.command == 'build': print(f'{build(a.har, a.out, a.address, a.clock)} responses')
    elif a.command == 'set-clock':
        try: print(f'{set_clock(a.snapshots, a.instant)} snapshots set')
        except ValueError as e: sys.exit(str(e))
    elif a.command == 'set-clock-from-records':
        try: set_count, unrecorded = set_clock_from_records(a.snapshots, a.serve, a.records)
        except ValueError as e: sys.exit(str(e))
        for address in unrecorded: print(f'no record of {address}: its clock is left as it was')
        print(f'{set_count} snapshots set')
    elif a.command == 'set-timers':
        try: print(f'{set_timers(a.snapshots, a.mode)} snapshots set')
        except ValueError as e: sys.exit(str(e))
    elif a.command == 'build-all':
        for address, why in build_all(a.hars, a.out, a.clock): print(f'no snapshot of {address}: {why}')
        print(f'{len(snapshot_dirs(a.out))} snapshots')
    elif a.command == 'serve': serve(a.snapshots, a.bind, a.base_port, a.out, a.rounds, a.retry_seconds, a.recorded)
    elif a.command == 'check':
        result = check(load(a.live), load(a.snapshot)); write_json(a.out, result)
        for page in result['dropped']: print(f'dropped {page["address"]}: {page["reason"]}')
        print(f'{len(result["kept"])} pages kept, {len(result["dropped"])} dropped')
    elif a.command == 'pages': run_pages(a)
    elif a.command == 'live-pages': write_json(a.out, live_pages(load(a.pages)))
    elif a.command == 'collect':
        for row in collect(a.job, a.out, a.served_log): print(*row)
    elif a.command == 'check-served':
        hashes = [served_hash(directory, *loaded_snapshot(directory)) for directory in snapshot_dirs(a.snapshots)]
        print(f'{len(hashes)} pages can be served')
    elif a.command == 'name-report':
        with open(a.report, encoding='utf-8') as f: text = f.read()
        with open(a.out, 'w', encoding='utf-8') as f: f.write(name_report(text, a.host))
    elif a.command == 'sides': make_sides(a.pages, a.results, a.records, a.score)
    elif a.command == 'refuse-address': refuse_address(a.results, a.host)
    else:
        found = figures(a.pages, a.score); write_json(a.out, found); print(table(found))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
