"""What is captured, in what order: the pages, the batches of nine, which reader goes first and each job's body (A11-1050)."""
import json, os, shlex

import check_pages

GUIDEPUP, OWN = 'guidepup', 'own'
READERS = (GUIDEPUP, OWN)
PILOT = (18506, 18514, 18662, 18160, 18101)      # the three units the ticket looks at first, and the two `level 1` pages
APART = (18129, 18149)      # failed in every capture of the current records (a JavaScript alert, a `beforeunload` dialog): one capture a reader, reported apart
FROZEN_PAGE_PORTS = (18115, 18149)      # their current records were captured with `frozenPage: {}`
BATCH_PAGES = 9
PASSES = 3
BATCHES_A_PART = 5
STEPS = 600
PROBES = ('typing', 'dialog')


def development_pages(rounds_file=check_pages.ROUNDS):
    """[{port, path, live}] of every page check-pages asks for."""
    return [{'port': port, 'path': path, 'live': live} for port, path, live in check_pages.development_pages(rounds_file)]


def body(reader, port, max_ms=None):
    out = {'screenReaderBackend': reader, 'reuseScreenReader': False, 'reuseBrowser': False}
    if port in FROZEN_PAGE_PORTS: out['frozenPage'] = {}
    if max_ms: out['maxMs'] = max_ms
    return out


def chunks(items, size): return [items[i:i + size] for i in range(0, len(items), size)]


def batches_of(ports):
    """The batches in the order they are read: the pilot, then the pages by port in nines. A page with a body of its own is a batch of its own, since a job takes one body."""
    compared = [p for p in ports if p not in APART]
    missing = [p for p in PILOT if p not in compared]
    if missing: raise ValueError(f'the pilot pages {missing} are not among the development pages')
    rest = [p for p in compared if p not in PILOT]
    groups = [(list(PILOT), PASSES)]
    groups += [(chunk, PASSES) for chunk in chunks([p for p in rest if p not in FROZEN_PAGE_PORTS], BATCH_PAGES)]
    groups += [([p], PASSES) for p in rest if p in FROZEN_PAGE_PORTS]
    groups += [([p], 1) for p in APART if p in ports]
    return [{'batch': n, 'part': (n - 1) // BATCHES_A_PART + 1, 'ports': group, 'passes': passes, 'readers': list(READERS if n % 2 else READERS[::-1])}
            for n, (group, passes) in enumerate(groups, 1)]


def design(pages):
    ports = sorted(page['port'] for page in pages)
    if len(set(ports)) != len(ports): raise ValueError('two development pages share a port')
    return {'steps': STEPS, 'probes': list(PROBES), 'compared': [p for p in ports if p not in APART], 'apart': [p for p in APART if p in ports], 'pages': pages, 'batches': batches_of(ports)}


def submit_command(pages_file, body_file, plan, trial, label, box_options):
    """`fleet capture submit` of one reader's job; `box_options` say which boxes, and are empty for a job that another option places."""
    return shlex.join(['fleet', 'capture', 'submit', '--pages', pages_file, *box_options, '--steps', str(plan['steps']), '--probe', ','.join(plan['probes']),
                       '--body-json', body_file, '--trial', trial, '--label', label])


def job_files(plan, out, bind, boxes, trial, label='A11-1050'):
    """Writes each batch's pages file and each reader's body file into `out`, and returns one shell line for each batch, in order: it submits the first reader's job, then the second's with `--same-box-as` that job, so that each page and pass is on one box for both readers and no box waits for another (A11-1119). One line, since `submit` prints the job ID and the next call of an agent's shell keeps no variable. The pages files hold this host's address, so `out` is never committed (ADR 0047)."""
    os.makedirs(out, exist_ok=True)
    paths = {page['port']: page['path'] for page in plan['pages']}
    lines = []
    for batch in plan['batches']:
        pages_file = os.path.join(out, f"batch-{batch['batch']:02d}.pages.json")
        with open(pages_file, 'w', encoding='utf-8') as f: json.dump([f'http://{bind}:{port}{paths[port]}' for port in batch['ports']], f)
        body_files = []
        for reader in batch['readers']:
            body_files.append(os.path.join(out, f"batch-{batch['batch']:02d}.{reader}.body.json"))
            with open(body_files[-1], 'w', encoding='utf-8') as f: json.dump(body(reader, batch['ports'][0]), f)
        first, second = body_files
        leader = submit_command(pages_file, first, plan, trial, label, ['--boxes', boxes, '--passes', str(batch['passes'])])
        follower = submit_command(pages_file, second, plan, trial, label, [])
        lines.append(f'first=$({leader}) && {follower} --same-box-as "$first"')
    return lines
