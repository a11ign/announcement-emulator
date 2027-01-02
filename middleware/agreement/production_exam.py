"""A11-641: the production exam's own rules (results/production-exam/rule.md; `EXAM` in the environment names another exam's results folder, A11-642's is `production-exam-2`, A11-739's `production-exam-4`). Selection, gate and measure are the committed tools'; this holds what the exam adds to them.

    python3 production_exam.py candidates <candidates.json> <box 1's answers> <box 2's answers> <out dir>     the two-box and login-address drops: <out dir>/{candidates-resolved,resolved,dropped}.json
    python3 production_exam.py logins     <held-out selection> <chrome> <out.json>                           the selected pages that show a password field (run from middleware/)
    python3 production_exam.py take       <selection> <gate check.json> <logins.json> <frozen-pages-real.json> <dropped.json> <out held-out-pages.json>     the first 30 that pass; the frozen pages are the file `logins` was run on, not yet cut to the exam
    python3 production_exam.py sizing     [<meminfo>]                                                        "<MemoryHigh bytes> <workers>" for a reading that starts now
    python3 production_exam.py share      <pages.json> <SHARDS asked, or ''>                                 "<pages> <copies>": the copies of a reading of a few pages, 0 for an exam (A11-1177)
    python3 production_exam.py batches    <pages.json> <out dir>                                             batch-<i>.json of 25 pages each; prints how many
    python3 production_exam.py differing  <records dir> <pages.json> <out pages.json>                        the pages whose two captures show the same address and title; prints the others
    python3 production_exam.py sides      <frozen pages.json> <fleet records dir> <score dir> <sides>        the frozen round round2_records.py reads, and those of `live` and `macos` that <sides> names
    python3 production_exam.py alone      <round dir> <reading>                                             takes every other reading out of a scored round (a macOS one is scored beside Linux's)
    python3 production_exam.py keep       <score dir> <out dir>                                             what is committed of the scored sides, and the per-page table
    python3 production_exam.py pack       <records dir> <exam results dir> <exam home>                       step 1's records, packed in the home: three files of them to the results folder, and no archive (`pack -h`, A11-1237)
    python3 production_exam.py leave-out  <results dir>                                                      moves what may not be committed into left-out/ beside it, and names each (A11-1144)
    python3 production_exam.py exam-pages <frozen.json>    <records dir> <out dir>                          the exam's pages: the lost pages out, a reserve in each one's place (A11-798)
    python3 production_exam.py unquoted   <file.json> <server's address> <out.json>                          a file as it is committed: no page title, no quoted reason, no server address (A11-1031)
    python3 production_exam.py verdict    <score dir>                                                        the first line of the write-up, and each class over 2% attributed
    python3 production_exam.py refuse-scored <score dir> <side> <build>                                      exits 1 where the score was made from a reading of that side and build (A11-926)
    python3 production_exam.py refuse-other-pages <host pages> <frozen-pages.json> <serve.json>              exits 1 where the two files do not list the same addresses (A11-1145)
    python3 production_exam.py cut-to-exam <frozen-pages.json> <exam home>                                   cuts the home's frozen-pages-real.json to the exam's pages; the first cut keeps it as frozen-pages-real-all.json, and a later list that did not come from that one as -all-2.json

A box's answers are `[{url, final, status, msg}]`, one for each candidate, `final` null where the box got no answer."""
import argparse, collections, json, os, re, shlex, shutil, subprocess, sys, tempfile, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture_fleet       # noqa: E402
import frozen_pages       # noqa: E402
import load_state       # noqa: E402
import measure       # noqa: E402
import reading_turn       # noqa: E402
import round2_records as records       # noqa: E402
import select_round_pages       # noqa: E402
import summarize_readings       # noqa: E402

LOGIN_PATH = re.compile(r'/(log-?in|sign-?in|signin|auth|account)(/|$|\?)', re.I)
ROUND_NAME = os.environ.get('EXAM') or 'production-exam'
# the pages an exam takes and the fewest it freezes with (A11-665: 24 pages, and 22 leaves room for the few a consent banner takes out after the capture); the first two exams took 30 and froze with 26; the fifth (A11-798) freezes 48, the 40 of the exam and 8 reserves, and at the least 44 (40 and 4 reserves); the sixth (A11-824) and the seventh (A11-908) freeze 56, with 16 reserves; the eighth (A11-1031) freezes 60, the 44 of the exam and 16 reserves; the wide set (A11-1052) takes 500, and fewer than 450 is short
MOST, FEWEST_FROZEN = {'production-exam-3': (24, 22), 'production-exam-5': (48, 44), 'production-exam-6': (56, 44), 'production-exam-7': (56, 44), 'production-exam-8': (60, 48), 'wide-set-1': (500, 450)}.get(ROUND_NAME, (30, 26))      # the fourth exam (A11-739) takes the default 30 and freezes with 26, so that 20 or more survive what drops pages after the capture
# the exams whose pages are taken one category after another in turn (A11-739: A11-665's category after category left out every app-like page); the earlier exams' selections stay as they were
INTERLEAVED = ('production-exam-4', 'production-exam-5', 'production-exam-6', 'production-exam-7', 'production-exam-8', 'wide-set-1')
# the window the login check looks at a page in: the window Foresay reads it in (the first two exams were read at 1008x729; A11-665's is the fleet's 1920x1009)
WINDOW = {'production-exam-3': (1920, 1009), 'production-exam-4': (1920, 1009), 'production-exam-5': (1920, 1009), 'production-exam-6': (1920, 1009), 'production-exam-7': (1920, 1009), 'production-exam-8': (1920, 1009), 'wide-set-1': (1920, 1009)}.get(ROUND_NAME, (1008, 729))
GIB = 1024 ** 3
KEPT_FREE, BYTES_A_WORKER, MOST_WORKERS = 8 * GIB, 4 * GIB, 8
BATCH = 25
LINUX, MACOS = 'devtools-linux', 'devtools-macos'
FLEET_STATE, FORESAY = 'fleet page state', "Foresay's"
FIGURES_NOTE = 'A production exam\'s pages, not seen before it, saved once and served identically to the fleet and Foresay, beside the same pages live.'

# What a browser shows of a password field: the inline script, so that it loads the Playwright of the directory it runs in, as frozen_record.mjs does.
PASSWORD_FIELDS = r'''
const { chromium } = require("@playwright/test");
const fs = require("node:fs"), os = require("node:os");
const [chrome, answers, ...urls] = process.argv.slice(1);
(async () => {
  const browser = await chromium.launch({ executablePath: chrome });
  const found = answers && fs.existsSync(answers) ? JSON.parse(fs.readFileSync(answers, "utf8")) : {};
  const todo = urls.filter((url) => typeof found[url] !== "boolean");      // null is a page not loaded, which a stopped run leaves behind: load it again
  const readAll = async (asked) => {
    let next = 0;
    const worker = async () => {
      for (let i = next++; i < asked.length; i = next++) {
        const context = await browser.newContext({ viewport: { width: __WIDTH__, height: __HEIGHT__ } });
        try {
          const page = await context.newPage();
          await page.goto(asked[i], { waitUntil: "load", timeout: 45000 });
          await page.waitForTimeout(3000);
          found[asked[i]] = (await page.locator("input[type=password]:visible").count()) > 0;
        } catch (error) {
          found[asked[i]] = null;
        } finally {
          await context.close();
        }
        if (answers) {
          fs.writeFileSync(`${answers}.partial`, JSON.stringify(found));
          fs.renameSync(`${answers}.partial`, answers);
        }
      }
    };
    // it mostly waits for its page: 8 at once where memory allows, as page_answers.mjs gives the other checks
    await Promise.all(Array.from({ length: Math.max(1, Math.min(8, Math.floor(os.freemem() / (1.5 * 1024 ** 3)))) }, worker));
  };
  await readAll(todo);
  await readAll(todo.filter((url) => found[url] === null));      // a page that did not load is loaded once more (A11-1237)
  await browser.close();
  process.stdout.write(JSON.stringify(Object.fromEntries(urls.map((url) => [url, found[url]]))));
})();
'''


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def write_json(path, value):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f, indent=1, ensure_ascii=False); f.write('\n')


# ---- what is committed quotes nothing a page said (A11-1031)

# the exams whose committed files hold no page title, no quoted speech and no server address (ADR 0047); the earlier exams' committed theirs
UNQUOTED = ('production-exam-8', 'wide-set-1', 'production-exam-9')
# a reason that quotes a page, as it starts -> what is committed of it
QUOTING = (('differ between boxes: ', 'differ between boxes: the address or the title'),
           ('the frozen gate: the title is ', 'the frozen gate: the title is not the live one'),
           ('the frozen gate: opened a dialog: ', 'the frozen gate: opened a dialog'),
           ('a bot check: the title is ', 'a bot check: its title'))


def unquoted(value, server):
    """`value` with no `title`, no reason that quotes a page, and `capture-host` where the server's address was."""
    if isinstance(value, dict): return {k: unquoted(v, server) for k, v in value.items() if k != 'title'}
    if isinstance(value, list): return [unquoted(v, server) for v in value]
    if not isinstance(value, str): return value
    said = next((kept for start, kept in QUOTING if value.startswith(start)), value)
    return said.replace(server, frozen_pages.fc.SERVER_NAME)


def committed(value):
    """`value` as this exam commits it: unquoted for the exams of `UNQUOTED`."""
    return unquoted(value, frozen_pages.fc.SERVER_NAME) if ROUND_NAME in UNQUOTED else value


# ---- the candidates

def login_path(address):
    parts = urllib.parse.urlsplit(address)
    return bool(LOGIN_PATH.search(parts.path + ('?' if parts.query else '')))


def differ_between_boxes(first, second):
    """Why the two boxes' answers drop a candidate, or None."""
    if not first or not second: return 'not resolved from two boxes'
    if first != second: return f'differs between boxes: {first} and {second}'
    if login_path(first): return f'needs a login: {first}'
    return None


def two_boxes(candidates, first, second):
    """(the candidates kept, {address nominated: final address}, the dropped), from {address: final address or None} of each box."""
    kept, resolved, dropped = [], {}, []
    for c in candidates:
        url = c['url']
        why = differ_between_boxes(first.get(url), second.get(url))
        if why: dropped.append({'url': url, 'category': c['category'], 'why': why}); continue
        kept.append(c); resolved[url] = first[url]
    return kept, resolved, dropped


def answers(path): return {a['url']: a.get('final') for a in load(path)}


def password_fields(addresses, chrome, answers=''):
    done = subprocess.run(['node', '-e', PASSWORD_FIELDS.replace('__WIDTH__', str(WINDOW[0])).replace('__HEIGHT__', str(WINDOW[1])), '--', chrome, answers, *addresses], capture_output=True, text=True, timeout=900)
    if done.returncode: raise RuntimeError(done.stderr.strip()[-600:])
    return json.loads(done.stdout)


# ---- the first 30 that pass

# the gate has no password test, so a page the check could not load would be taken without ever being checked for one (A11-1237)
NOT_CHECKED = 'not checked for a password field: the page did not load'


def refused_for(page, gate_reasons, logins):
    """Why a selected page is not one of the exam's, or None. The gate's own reason comes before `NOT_CHECKED`."""
    if logins.get(page['address']): return 'needs a login: a visible password field'
    gate_reason = gate_reasons.get(page['address'])
    if gate_reason: return gate_reason
    return NOT_CHECKED if logins.get(page['address']) is None else None


def by_live_address(logins, frozen):
    """`logins` keyed by each page's live address, as the selection has it: `logins` is run on the frozen pages, so it writes the copies' served ones (A11-1168). A key that is not one of them stays as it is."""
    live = {page['address']: page['live'] for page in frozen['sample']}
    return {live.get(address, address): found for address, found in logins.items()}


def in_turn(pages):
    """`pages` one category after another in turn (the order of `select_round_pages.CATEGORIES`), each category in its own order; a category that runs out is skipped in the later turns."""
    by_category = {}
    for page in pages: by_category.setdefault(page['category'], []).append(page)
    order = [c for c in select_round_pages.CATEGORIES if c in by_category] + [c for c in by_category if c not in select_round_pages.CATEGORIES]
    turns = []
    while any(by_category.values()): turns += [by_category[c].pop(0) for c in order if by_category[c]]
    return turns


def take_first_passing(selection, gate, logins, most=MOST, interleave=ROUND_NAME in INTERLEAVED):
    """The selection with `sample` cut to the first `most` pages that pass the gate and the login check, in its order or (`interleave`) category by category in turn; every other one is added to `rejected` with why."""
    reasons = {d['address']: f"the frozen gate: {d['reason']}" for d in gate['dropped']}
    reasons.update({p['address']: 'the frozen gate did not read it' for p in selection['sample'] if p['address'] not in gate['kept'] and p['address'] not in reasons})
    unasked = sum(p['address'] not in reasons and p['address'] not in logins for p in selection['sample'])
    if unasked: raise ValueError(f'{unasked} pages the gate kept have no answer from the password check: the logins are keyed by served addresses, or were joined by a frozen pages file already cut to the exam')
    why_not = {page['address']: refused_for(page, reasons, logins) for page in selection['sample']}
    passing = [page for page in selection['sample'] if not why_not[page['address']]]
    sample = [{**page, 'round': ROUND_NAME} for page in (in_turn(passing) if interleave else passing)[:most]]
    taken = {page['address'] for page in sample}
    rejected = [{'url': page['candidate'], 'category': page['category'], 'why': why_not[page['address']] or f'passed, after the first {most}'}
                for page in selection['sample'] if page['address'] not in taken]
    return {**selection, 'sample': sample, 'rejected': rejected + selection['rejected']}


# ---- a reading's size

def mem_available(meminfo):
    found = re.search(r'^MemAvailable:\s+(\d+) kB', meminfo, re.M)
    if not found: raise ValueError('no MemAvailable line')
    return int(found[1]) * 1024


def sizing(available):
    """(MemoryHigh in bytes, workers) for a reading that starts with `available` bytes free."""
    high = available - KEPT_FREE
    if high <= 0: raise ValueError(f'{available / GIB:.1f} GiB available: less than the {KEPT_FREE // GIB} GiB the host keeps')
    return high, max(1, min(MOST_WORKERS, high // BYTES_A_WORKER))


def batches_of(sample, size=BATCH): return [sample[i:i + size] for i in range(0, len(sample), size)]


def write_batches(pages, out):
    found = batches_of(pages['sample'])
    for i, sample in enumerate(found): write_json(os.path.join(out, f'batch-{i}.json'), {**pages, 'sample': sample})
    return len(found)


# ---- the two captures of a page

NOT_THE_PAGE = 'not the page requested'


def mismatched(record): return NOT_THE_PAGE in json.dumps(record.get('capture') or {}) and record.get('status') != 200


def shown(record):
    """(the address, the page's title) a capture's browser showed, or None for one that failed."""
    if measure.fleet_channels(record) is None: return None
    capture = record['capture']
    return capture.get('url'), measure.page_title((measure.last_mark(capture, 'documentReady') or {}).get('title'))


# Edge's error pages (A11-642): the document at an address of the browser's own, the walk's own tab named for a network error, or the error page's heading. A link or a paragraph saying so is a page's.
ERROR_ADDRESSES = ('chrome-error://', 'edge://')
# the browser's own tab is `<title> - <what>`, and Edge may write ` - Memory usage - <n> MB` after it; a page's own tab has no `<title> - ` before it
ERROR_TAB = re.compile(r' - (?:Network error|This page isn[\u2019\']t working)(?: - Memory usage - [^,]+)?, tab, (?:focused, )?selected')
ERROR_HEADING = re.compile(r'(?:^|, )This page isn[\u2019\']t working, (?:.*, )?heading\b')


def on_error_page(record):
    """Whether a capture's walk was on a browser error page in place of the page asked for."""
    capture = record.get('capture') or {}
    addresses = [capture.get('url'), *(e.get('walkedUrl') for e in capture.get('diagnostics', []))]
    if any((a or '').startswith(ERROR_ADDRESSES) for a in addresses): return True
    if any(ERROR_TAB.search(said) for said in (capture.get('interaction') or {}).get('focusOrder') or []): return True
    return any(ERROR_HEADING.search(said) for said in (capture.get('structure') or {}).get('headings') or [])


def out_for(found):
    """Why a page's two records put it out of the exam, or None. Another failed capture is the measure's to report."""
    if any(mismatched(r) for r in found): return 'a capture failed for a URL mismatch: not retried'
    if any(on_error_page(r) for r in found): return 'browser error page'
    seen = [s for s in map(shown, found) if s]
    if len(seen) == capture_fleet.PASSES and seen[0] != seen[1]: return f'differ between boxes: {seen[0]} and {seen[1]}'
    return None


def differing(records_dir, addresses):
    """{address: why} of the pages that leave the exam after the capture."""
    found = {}
    for address in addresses:
        paths = [os.path.join(records_dir, name) for name in records.names_of(address)]
        why = out_for([load(path) for path in paths if os.path.exists(path)])
        if why: found[address] = why
    return found


# ---- the pages of the exam out of those captured, with reserves (A11-798)

# the eighth exam (A11-1031) takes 44, so that 40 are still in the figure when a page leaves it after the reading; the ninth (A11-1293) takes 50 sealed pages and has no reserve
EXAM_PAGES, RESERVE, EXAM_ROLE = {'production-exam-8': 44, 'production-exam-9': 50}.get(ROUND_NAME, 40), 'reserve', 'exam'
NOT_CAPTURED = 'a capture of it failed twice or is missing'
LOAD_DID_NOT_END = 'a capture of it was read before its load ended'


def unusable(records_dir, address):
    """Why a page has no usable pair of records, or None: each of its passes must have a record that read."""
    for name in records.names_of(address):
        path = os.path.join(records_dir, name)
        if not os.path.exists(path) or measure.fleet_channels(load(path)) is None: return NOT_CAPTURED
    return None


def unloaded(records_dir, address):
    """Why a page's load leaves it out, or None: the measure sets aside a page of which either capture did not end its load (A11-967). A record that does not say is not one of them."""
    paths = [os.path.join(records_dir, name) for name in records.names_of(address)]
    if any(load_state.load_state(load(path)) == load_state.DID_NOT_END for path in paths if os.path.exists(path)): return LOAD_DID_NOT_END
    return None


def lost_pages(records_dir, addresses):
    """{address: why} of the pages that cannot be in the exam: the rules of `differing`, then a missing or failed pass, then a load that did not end (the second capture of such a page is already made when this runs)."""
    out = differing(records_dir, addresses)
    for address in addresses:
        if address not in out and (why := unusable(records_dir, address) or unloaded(records_dir, address)): out[address] = why
    return out


def choose_exam(selection, lost, size=EXAM_PAGES):
    """(the exam's pages, the substitutions) from the frozen pages, each marked `exam` or `reserve`, in listed order. A page that is lost gives its place to the next reserve that is not lost, in order; a lost reserve is passed over; with no reserve left the exam goes on with fewer pages."""
    sample = selection['sample']
    exam = [p for p in sample if p.get('role') == EXAM_ROLE]
    reserves = [p for p in sample if p.get('role') == RESERVE]
    if len(exam) != size: raise ValueError(f'{len(exam)} pages are marked {EXAM_ROLE}, not {size}')
    chosen, swaps = [], []
    skipped = [{'out': p['address'], 'role': RESERVE, 'why': lost[p['address']], 'in': None} for p in reserves if p['address'] in lost]
    unused = [p for p in reserves if p['address'] not in lost]
    for page in exam:
        if page['address'] not in lost: chosen.append(page); continue
        swap = {'out': page['address'], 'role': EXAM_ROLE, 'why': lost[page['address']], 'in': None}
        if unused:
            came = unused.pop(0); chosen.append(came); swap['in'] = came['address']
        swaps.append(swap)
    return chosen, swaps + skipped


def exam_pages_command(a):
    selection = load(a.frozen)
    lost = lost_pages(a.records, [p['address'] for p in selection['sample']])
    chosen, swaps = choose_exam(selection, lost)
    final = {**selection, 'sample': [{k: v for k, v in p.items() if k != 'role'} for p in chosen]}
    for name, value in (('held-out-pages.json', final), ('frozen-pages.json', final), ('substitutions.json', swaps)):
        write_json(os.path.join(a.out, name), committed(value))
    print(f"{len(chosen)} pages in the exam, {len(swaps)} out or passed over: " + '; '.join(f"{s['out']} ({s['why']}) -> {s['in']}" for s in swaps))
    return 0 if chosen else 1


# ---- the sides: the same fleet records of the copies, for the pages at their copy's address and at their live one

def record_names(address, live): return zip(records.names_of(address), records.names_of(live))


def move_records(sample, source, out):
    """The records of the copies under the names and the origin of the live pages: the fleet read the same bytes, and the live readings are compared with them."""
    os.makedirs(out, exist_ok=True)
    for page in sample:
        copy, live = frozen_pages.origin_of(page['address']), frozen_pages.origin_of(page['live'])
        for old, new in record_names(page['address'], page['live']):
            path = os.path.join(source, old)
            if not os.path.exists(path): continue
            with open(path, encoding='utf-8') as f: text = f.read()
            with open(os.path.join(out, new), 'w', encoding='utf-8') as f: f.write(text.replace(copy, live))


def move_jobs(sample, source, out):
    """Each job's note of what it wrote, under the live names."""
    live = {p['address']: p['live'] for p in sample}
    folder = os.path.join(source, records.PENDING)
    for name in sorted(os.listdir(folder)):
        if not name.startswith('fj-') or name.endswith('.manifest.json'): continue
        job = load(os.path.join(folder, name))
        names = {live[a]: {k: capture_fleet.file_name(live[a], int(k)) for k in passes} for a, passes in job['names'].items() if a in live}
        write_json(os.path.join(out, records.PENDING, name), {**job, 'names': names})


def make_round(score, side, pages, source):
    round_dir, unpacked = frozen_pages.round_dirs(score, side)
    write_json(os.path.join(round_dir, records.PAGES), pages)
    records.pack(source, round_dir, host_only=True)      # a score's rounds stay on the host: `leave-out` judges what goes on from there
    records.unpack(round_dir, unpacked)


def make_sides(pages_file, fleet_records, score, sides):
    """The frozen round always (`keep` and `verdict` read it), and each other side named in `sides`."""
    frozen = load(pages_file)
    make_round(score, 'frozen', frozen, fleet_records)
    others = [side for side in ('live', 'macos') if side in sides.split()]
    if not others: return
    moved = os.path.join(score, 'moved-records')
    move_records(frozen['sample'], fleet_records, moved)
    move_jobs(frozen['sample'], fleet_records, moved)
    for side in others: make_round(score, side, frozen_pages.live_pages(frozen), moved)


# ---- what is committed

# side -> (the reading, where its figures are kept under the results folder)
KEPT_SIDES = {'frozen': (LINUX, 'held-out'), 'live': (LINUX, os.path.join('live', 'held-out')), 'macos': (MACOS, 'held-out')}
FIGURE_FILES = ('agreement.txt', 'misses.json', 'rates.json')


def page_rows(agreement):
    """{address: (units compared, agreed)} of the units of the figure."""
    found = {}
    for row in agreement['rows']:
        if row['kind'] != 'fleet-vs-passive': continue
        units, agreed = found.get(row['address'], (0, 0))
        found[row['address']] = (units + 1, agreed + bool(row['ok']))
    return found


def fleet_differs_by_page(agreement):
    """{address: [the channels holding a unit the fleet's two captures disagree on]}."""
    found = {}
    for row in agreement['rows']:
        if row['kind'] == 'fleet-differs': found.setdefault(row['address'], set()).add(row['channel'])
    return {page: sorted(channels) for page, channels in found.items()}


def cell(units_agreed):
    if not units_agreed: return 'not compared'
    units, agreed = units_agreed
    return f'{100 * agreed / units:.1f}% ({agreed} of {units})'


def page_table(score, sample, builds):
    """One row for each page: its figure on each side and build. The sides are keyed by the copy's address on the frozen side and the live one on the other two."""
    columns, found = [], []
    for side, (reading, _) in KEPT_SIDES.items():
        for build in builds:
            path = os.path.join(score, side, 'work', 'held-out', build, reading, 'agreement.json')
            if not os.path.exists(path): continue
            columns.append(f'{side} {build.split(".")[0]}')
            found.append(('address' if side == 'frozen' else 'live', page_rows(load(path))))
    lines = ['| page | ' + ' | '.join(columns) + ' |', '|---' * (len(columns) + 1) + '|']
    lines += [f"| {p['live']} | " + ' | '.join(cell(rows.get(p[key])) for key, rows in found) + ' |' for p in sample]
    return '\n'.join(lines) + '\n'


def keep_side(score, side, out):
    """One scored side's figures, misses and rates, and the pages the fleet was unsteady on."""
    reading, where = KEPT_SIDES[side]
    round_dir, _ = frozen_pages.round_dirs(score, side)
    differs = {}
    for build in sorted(os.listdir(os.path.join(round_dir, 'held-out'))):
        source, target = os.path.join(round_dir, 'held-out', build, reading), os.path.join(out, where, build, reading)
        os.makedirs(target, exist_ok=True)
        for name in FIGURE_FILES:
            if os.path.exists(os.path.join(source, name)): shutil.copy(os.path.join(source, name), target)
        differs.update(fleet_differs_by_page(load(os.path.join(score, side, 'work', 'held-out', build, reading, 'agreement.json'))))
    write_json(os.path.join(round_dir, 'fleet-differs.json'), differs)


def note_the_exam(figures):
    """`frozen_pages.py figures` calls its pages the development ones, and these are not."""
    if os.path.exists(figures): write_json(figures, {**load(figures), 'note': FIGURES_NOTE})


def keep(score, out):
    note_the_exam(os.path.join(out, 'figures.json'))
    sides = [side for side in KEPT_SIDES if os.path.isdir(os.path.join(score, side, 'round', 'held-out'))]
    for side in sides: keep_side(score, side, out)
    frozen_round, _ = frozen_pages.round_dirs(score, 'frozen')
    for name in (records.ARCHIVE, records.MANIFEST, records.JOBS): shutil.copy(os.path.join(frozen_round, name), out)
    for name in ('bars.txt', 'causes.txt'):
        with open(os.path.join(out, name), 'w', encoding='utf-8') as f:
            f.write('Foresay read each side once: a "second run" or "spread" below compares the second fleet capture only.\n')
            for side in sides:
                with open(os.path.join(score, side, 'round', name), encoding='utf-8') as part: f.write(f'\n===== {side} pages\n{part.read()}')
    write_json(os.path.join(out, 'passive-runs.json'), {side: load(os.path.join(score, side, 'round', records.RUNS)) for side in sides})
    sample = load(os.path.join(frozen_round, records.PAGES))['sample']
    builds = sorted(os.listdir(os.path.join(frozen_round, 'held-out')), reverse=True)
    with open(os.path.join(out, 'pages.md'), 'w', encoding='utf-8') as f: f.write(page_table(score, sample, builds))


# ---- step 1's records stay in the exam's home (A11-1237)

CHECKOUT = os.path.dirname(os.path.dirname(HERE))
# `tidy_exams.py` keeps `records*` of a home, and removes `pack/`
EXAM_ARCHIVE = 'records-archive'
FLEET_READINGS = 'fleet-readings.json'
# what of step 1's records is committed; the archive is not
LEAVING = (records.MANIFEST, records.JOBS, FLEET_READINGS)


def in_checkout(path): return os.path.commonpath([os.path.realpath(path), os.path.realpath(CHECKOUT)]) == os.path.realpath(CHECKOUT)


def write_fleet_readings(archive_dir):
    """The `fleet-readings.json` of the packed records, beside their archive."""
    with tempfile.TemporaryDirectory() as unpacked:
        records.unpack(archive_dir, unpacked)
        write_json(os.path.join(archive_dir, FLEET_READINGS), summarize_readings.fleet(unpacked))


def pack_command(a):
    """Packs the records of the pages of <results>/held-out-pages.json into <home>/records-archive, which stays on this host, and writes fleet-records.sha256, fleet-job.json and fleet-readings.json to <results>. The archive must be
    the one fleet-records.sha256 names, and `score` writes that file from the pages it is given: run this on the exam's final pages, and again if held-out-pages.json changes before the score."""
    if in_checkout(a.home): raise SystemExit(f'production_exam.py: {a.home} is in the checkout: the archive stays out of the repository. Nothing was written.')
    archive_dir = os.path.join(a.home, EXAM_ARCHIVE)
    os.makedirs(archive_dir, exist_ok=True)
    shutil.copyfile(os.path.join(a.results, records.PAGES), os.path.join(archive_dir, records.PAGES))
    print(records.pack(a.records, archive_dir, host_only=True))
    write_fleet_readings(archive_dir)
    refused = [f'{name}: {line}' for name in LEAVING for line in records.held_back(os.path.join(archive_dir, name))]
    if refused:
        print(f'production_exam.py: nothing was copied to {a.results}:\n  ' + '\n  '.join(refused), file=sys.stderr)
        return 1
    for name in LEAVING: copy_whole(os.path.join(archive_dir, name), os.path.join(a.results, name))
    return 0


# ---- what leaves the host

def left_out_of(results): return os.path.join(os.path.dirname(os.path.abspath(results)), 'left-out')


def leave_out(results):
    """Moves every file under `results` that may not be committed into `left-out` beside it: {its name under `results`: why, one line each}."""
    aside = left_out_of(results)
    found = {}
    for folder, _, files in os.walk(results):
        for file in files:
            path = os.path.join(folder, file)
            why = records.held_back(path)
            if not why: continue
            name = os.path.relpath(path, results)
            os.makedirs(os.path.dirname(os.path.join(aside, name)), exist_ok=True)
            os.replace(path, os.path.join(aside, name))
            found[name] = why
    return found


def leave_out_command(a):
    for name, why in sorted(leave_out(a.results).items()):
        print(name)
        kept = os.path.join(left_out_of(a.results), name)
        for line in why: print(f'production_exam.py: left out of the results: {name}: {line}. The whole file is at {kept} until the next score', file=sys.stderr)


# ---- the verdict

def met(bar): return bar['figureMet'] and bar['pagesMet'] and bar['classMet']


def verdict(linux, macos):
    """The write-up's first line, from `round2_records.bars` of the Linux frozen readings (both builds) and of the macOS live ones."""
    if len(linux) < 2: return f'FAIL: {len(linux)} of the 2 Linux frozen readings were made'
    short = [b for b in linux if not b['pagesMet']]
    if short: return 'FAIL: fewer than 20 pages compared (' + ', '.join(f"{b['build']}: {b['pages']}" for b in short) + ')'
    if not all(met(b) for b in linux): return 'FAIL'
    if len(macos) < 2 or not all(met(b) for b in macos): return 'PASS on Linux (frozen); macOS (live) not met'
    return 'PASS'


def attribution(pages, unsteady):
    """Whose a class over 2% is: `pages` is {page: the class's units on it}, none for a class the frozen side does not have, `unsteady` the pages where the fleet's two captures disagree or are in another page state."""
    total = sum(pages.values())
    if not total: return FLEET_STATE      # the frozen side has none of it: there on a live side alone
    return FLEET_STATE if 2 * sum(n for page, n in pages.items() if page in unsteady) > total else FORESAY


def unsteady_pages(round_dir, build, reading, group):
    """The pages of a reading where the fleet's two captures disagree on a unit of the class's channel, or that are in another page state."""
    channel = group.rsplit(', ', 1)[-1]
    status = load(os.path.join(round_dir, 'held-out', build, reading, 'misses.json'))['status']
    differs = os.path.join(round_dir, 'fleet-differs.json')
    by_page = load(differs) if os.path.exists(differs) else {}
    return {page for page, s in status.items() if s['status'] != 'comparable'} | {page for page, channels in by_page.items() if channel in channels}


def alone(round_dir, reading):
    """Takes every other reading out of a scored round: a macOS round is scored beside the live Linux reading, which compare_builds.py needs and which is no figure of macOS's."""
    held = os.path.join(round_dir, 'held-out')
    for build in os.listdir(held):
        for other in os.listdir(os.path.join(held, build)):
            if other != reading and os.path.isdir(os.path.join(held, build, other)): shutil.rmtree(os.path.join(held, build, other))


def side_bars(score, side):
    """{(build, reading): bar} of one scored side, none where it was not scored."""
    round_dir, _ = frozen_pages.round_dirs(score, side)
    if not os.path.isdir(os.path.join(round_dir, 'held-out')): return {}
    reading = KEPT_SIDES[side][0]
    return {(b['build'], b['reading']): b for b in records.bars(round_dir) if b['reading'] == reading}


def groups_missed(round_dir, build, reading):
    """The classes a reading has any unit in, over the bar or not."""
    return {f"{m['cause']}, {m['channel']}" for m in load(os.path.join(round_dir, 'held-out', build, reading, 'misses.json'))['misses']}


def classes_over(score, side, found):
    """A line for each class over 2% of a reading's units, with whose it is. A class of another side that the frozen side of the same build has no unit of is the fleet's (rule.md)."""
    round_dir, _ = frozen_pages.round_dirs(score, side)
    frozen_round, _ = frozen_pages.round_dirs(score, 'frozen')
    lines = []
    for (build, reading), bar in found.items():
        for over in bar['over']:
            unsteady = unsteady_pages(round_dir, build, reading, over['group'])
            on_frozen = side == 'frozen' or over['group'] in groups_missed(frozen_round, build, KEPT_SIDES['frozen'][0])
            lines.append(f"{build} {side}: `{over['group']}` {over['count']} of {bar['units']} units = {records.share(over['count'], bar['units'])}: {attribution(over['pages'] if on_frozen else {}, unsteady)}"
                         f" ({sum(n for p, n in over['pages'].items() if p in unsteady)} of them on pages the fleet was unsteady on)")
    return lines


def verdict_text(score):
    frozen, macos = side_bars(score, 'frozen'), side_bars(score, 'macos')
    return '\n'.join([verdict(list(frozen.values()), list(macos.values())), *classes_over(score, 'frozen', frozen), *classes_over(score, 'macos', macos)])


# ---- a scored reading is not read over (A11-926)

def scored_run(score, side, build):
    """The run of `build` that the score of a side was made from, or None: a side folder with no list of runs was never scored."""
    round_dir, _ = frozen_pages.round_dirs(score, side)
    try: runs = load(os.path.join(round_dir, records.RUNS))
    except FileNotFoundError: return None
    return next((run for run in runs.values() if run['chromium'] == build), None)


def refuse_scored_command(a):
    run = scored_run(a.score, a.side, a.build)
    if not run: return 0
    home, name = os.path.split(a.score)
    readings = os.path.join(home, name.replace('score', 'readings', 1))
    print(f"production_exam.py: {a.side} {a.build} is already scored in {a.score}, from the reading of {run['startedAt']} to {run['finishedAt']}. Nothing was read or removed: read into a FROZEN_HOME of its own, "
          f'or first move {a.score} and {readings} aside together, as score-<why> and readings-<why>.', file=sys.stderr)
    return 1


# ---- a frozen reading reads the exam's pages and no others (A11-1145)

HOST_PAGES, ALL_HOST_PAGES, SERVED = 'frozen-pages-real.json', 'frozen-pages-real-all.json', 'serve.json'
SHOWN = 5


def as_committed(address, server):
    """`address` with `capture-host` where its host is the server's, as the committed pages have it."""
    parts = urllib.parse.urlsplit(address)
    if parts.hostname != server: return address
    port = '' if parts.port is None else f':{parts.port}'
    return parts._replace(netloc=frozen_pages.fc.SERVER_NAME + port).geturl()


def served_at(serve_json):
    try: return load(serve_json)['bind']
    except FileNotFoundError: raise SystemExit(f"production_exam.py: no {serve_json}: it says the server's address, which the host's pages have. Nothing was read or removed.")


def addresses_of(pages, server): return collections.Counter(as_committed(page['address'], server) for page in pages['sample'])


def ports_of(addresses):
    ports = [str(urllib.parse.urlsplit(address).port) for address in sorted(addresses.elements())]
    return ', '.join(ports[:SHOWN]) + (', ...' if len(ports) > SHOWN else '')


def refuse_other_pages_command(a):
    try: exam_pages = load(a.frozen)
    except FileNotFoundError: raise SystemExit(f'production_exam.py: no {a.frozen}: `production_exam.py exam-pages` writes it. Nothing was read or removed.')
    server = served_at(a.serve)
    host, exam = addresses_of(load(a.host), server), addresses_of(exam_pages, server)
    if host == exam: return 0
    extra, missing = host - exam, exam - host
    cut = shlex.join(['python3', os.path.abspath(__file__), 'cut-to-exam', os.path.abspath(a.frozen), os.path.dirname(os.path.abspath(a.host))])
    said = [f'production_exam.py: {a.host} does not list the pages of {a.frozen}: {host.total()} pages against {exam.total()}. Nothing was read or removed.']
    said += [f'{found.total()} only {where}, at port {ports_of(found)}' for where, found in (('on the host', extra), ('in the exam', missing)) if found]
    said.append(f"To cut the host's file to the exam's pages:\n    {cut}")
    print('\n'.join(said), file=sys.stderr)
    return 1


def replace_json(path, value):
    """Written whole or not at all."""
    write_json(f'{path}.new', value)
    os.replace(f'{path}.new', path)


def copy_whole(path, copy):
    """`copy` is `path` byte for byte, or is not there."""
    shutil.copyfile(path, f'{copy}.new')
    os.replace(f'{copy}.new', copy)


def came_from(pages, path):
    """Whether every entry of `pages` is one of the list at `path`, so that nothing is lost when `pages` is written over."""
    if not os.path.exists(path): return False
    listed = load(path)['sample']
    return all(page in listed for page in pages['sample'])


def next_free(first):
    """`first`, else the first of `<name>-2.json`, `<name>-3.json`, ... that is not there."""
    stem, end = os.path.splitext(first)
    path, number = first, 1
    while os.path.exists(path):
        number += 1
        path = f'{stem}-{number}{end}'
    return path


def cut_to_exam_command(a):
    path, first_list = os.path.join(a.home, HOST_PAGES), os.path.join(a.home, ALL_HOST_PAGES)
    server = served_at(os.path.join(a.home, SERVED))
    exam, host = load(a.frozen), load(path)
    if addresses_of(host, server) == addresses_of(exam, server):
        print(f"{path} lists the exam's pages already")
        return 0
    listed = collections.defaultdict(list)
    for page in host['sample']: listed[as_committed(page['address'], server)].append(page)
    missing = addresses_of(exam, server) - addresses_of(host, server)
    if missing:
        way_back = f' {first_list} is the list from before the first cut: copy it over {path} and cut again.' if came_from(host, first_list) else ''
        print(f'production_exam.py: {path} does not list {missing.total()} of the exam\'s pages, at port {ports_of(missing)}. Nothing was written.{way_back}', file=sys.stderr)
        return 1
    if not came_from(host, first_list): copy_whole(path, next_free(first_list))      # a list `gate` wrote since the first cut is kept too
    chosen = [listed[as_committed(page['address'], server)].pop(0) for page in exam['sample']]
    replace_json(path, {**host, 'sample': chosen})
    print(f"{path}: {len(chosen)} of {len(host['sample'])} pages kept")
    return 0


# ---- the commands

def candidates_command(a):
    listed = load(a.candidates)['candidates']
    kept, resolved, dropped = two_boxes(listed, answers(a.first), answers(a.second))
    write_json(os.path.join(a.out, 'candidates-resolved.json'), {'candidates': kept})
    write_json(os.path.join(a.out, 'resolved.json'), resolved)
    write_json(os.path.join(a.out, 'dropped.json'), dropped)
    print(f'{len(kept)} of {len(listed)} candidates answer the same on both boxes')


def logins_command(a):
    addresses = [p['address'] for p in load(a.selection)['sample']]
    answers = f'{a.out}.answers'
    if os.path.exists(answers) and os.path.getmtime(answers) < os.path.getmtime(a.selection): os.remove(answers)      # of other pages
    found = password_fields(addresses, a.chrome, answers)
    write_json(a.out, found)
    if os.path.exists(answers): os.remove(answers)
    print(f'{sum(bool(v) for v in found.values())} of {len(addresses)} selected pages show a password field, {sum(v is None for v in found.values())} could not be loaded for the check')


def take_command(a):
    taken = take_first_passing(load(a.selection), load(a.gate), by_live_address(load(a.logins), load(a.frozen)))
    taken['rejected'] += load(a.dropped)
    write_json(a.out, taken)
    print(f"{len(taken['sample'])} pages taken")
    return 0 if len(taken['sample']) >= FEWEST_FROZEN else 1


# A11-1177: a reading of a few pages takes a slot and a share of the host, as dev_loop.sh's --only does. An exam that compares fewer than PAGES_BAR pages fails by its own rule (`verdict`), so such a reading is never an exam
FEW_COPIES = reading_turn.SHARDS_AT_ONCE // 2      # so that another reading has room beside it


def share(count, asked):
    """The copies of a reading of `count` pages that runs beside others, or 0 for an exam, which runs alone. `asked` is SHARDS as the caller set it, which can only lower them."""
    if not 0 < count < records.PAGES_BAR: return 0
    copies = min(FEW_COPIES, count)
    return min(copies, int(asked)) if asked.isdigit() and int(asked) > 0 else copies


def share_command(a):
    try: count = len(load(a.pages)['sample'])
    except (OSError, ValueError, KeyError, TypeError): count = 0      # counted as an exam: the run then says what is wrong
    print(count, share(count, a.asked))


def sizing_command(a):
    with open(a.meminfo, encoding='utf-8') as f: high, workers = sizing(mem_available(f.read()))
    print(high, workers)


def differing_command(a):
    pages = load(a.pages)
    out = differing(a.records, [p['address'] for p in pages['sample']])
    write_json(a.out, {**pages, 'sample': [p for p in pages['sample'] if p['address'] not in out]})
    print('\n'.join(f'{p}: {why}' for p, why in out.items()) or 'no page differs between its two captures')


COMMANDS = {
    'candidates': (candidates_command, ('candidates', 'first', 'second', 'out')),
    'logins': (logins_command, ('selection', 'chrome', 'out')),
    'take': (take_command, ('selection', 'gate', 'logins', 'frozen', 'dropped', 'out')),
    'batches': (lambda a: print(write_batches(load(a.pages), a.out)), ('pages', 'out')),
    'share': (share_command, ('pages', 'asked')),
    'differing': (differing_command, ('records', 'pages', 'out')),
    'sides': (lambda a: make_sides(a.pages, a.records, a.score, a.sides), ('pages', 'records', 'score', 'sides')),
    'alone': (lambda a: alone(a.round, a.reading), ('round', 'reading')),
    'keep': (lambda a: keep(a.score, a.out), ('score', 'out')),
    'leave-out': (leave_out_command, ('results',)),
    'pack': (pack_command, ('records', 'results', 'home')),
    'verdict': (lambda a: print(verdict_text(a.score)), ('score',)),
    'exam-pages': (exam_pages_command, ('frozen', 'records', 'out')),
    'unquoted': (lambda a: write_json(a.out, unquoted(load(a.file), a.server)), ('file', 'server', 'out')),
    'refuse-scored': (refuse_scored_command, ('score', 'side', 'build')),
    'refuse-other-pages': (refuse_other_pages_command, ('host', 'frozen', 'serve')),
    'cut-to-exam': (cut_to_exam_command, ('frozen', 'home')),
}


def parser():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    for name, (run, arguments) in COMMANDS.items():
        p = sub.add_parser(name, description=run.__doc__)
        for argument in arguments: p.add_argument(argument)
    sub.add_parser('sizing').add_argument('meminfo', nargs='?', default='/proc/meminfo')
    return ap


def main(argv):
    a = parser().parse_args(argv)
    run = sizing_command if a.command == 'sizing' else COMMANDS[a.command][0]
    return run(a) or 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
