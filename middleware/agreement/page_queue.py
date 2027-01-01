"""A11-1150: the pages of one build's reading, one to a file (`dev_loop.py batches <pages> 1 <folder>`), in a queue of the build's own. The copies take one at a time as they come free, across the queues of every build of the pass (A11-1194, dev_loop.sh).

    python3 page_queue.py init <queue.json> --build <b> --copies <n> --say <log> [--copies-log <log>] [--bind <address>] <page file>...
    python3 page_queue.py take <copy> <queue.json>...                   prints the queue and the page file the copy reads next, or nothing where there is none for it
    python3 page_queue.py done <queue.json> <copy> <page file> <status> how its run ended
    python3 page_queue.py reclaim <queue.json>...                       after the loops have ended: prints `more` where one more loop is to read what is left of any queue
    python3 page_queue.py kept <queue.json>                             the folders of the runs that are the reading, in the set's order; status 1 where a page has not exactly one
    python3 page_queue.py idle <queue.json> [--among <queue.json>...]   the copy-minutes that were idle; of queues read together, told of the one whose page ended last

A run of a page is dead where its status is not 0, it left no `report.json` or `run.json`, its browser did not start, or its runtime failed, and where its loop ended with the page still taken. A dead page goes back to the front once, for another
copy than the one it died on, ahead of every other queue's pages, and its run's folder is moved out of the build's batches, so that it is never joined or replayed. A second death stands: a run that left no report keeps the build from being kept, and
one whose runtime failed spoils the reading, as before. A copy that has had REFUSE_AT of a build's pages a kill at the memory limit was blamed on (copy_limit.py) ends that build's reading."""
import argparse, contextlib, fcntl, json, os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import copy_limit                                    # noqa: E402
import page_times                                    # noqa: E402
from dev_loop import broken_runtimes, load           # noqa: E402

DEATHS = 2      # the second is not read again


def save(path, value):
    with open(f'{path}.part', 'w', encoding='utf-8') as f: json.dump(value, f)
    os.replace(f'{path}.part', path)


@contextlib.contextmanager
def held(path):
    """The queue, under its lock, written back when the block ends."""
    with open(f'{path}.lock', 'a', encoding='utf-8') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        queue = load(path)
        yield queue
        save(path, queue)


@contextlib.contextmanager
def held_all(paths):
    """Each queue under its lock, taken in the order given: every copy is given the same order, so none waits on another's."""
    with contextlib.ExitStack() as stack: yield [stack.enter_context(held(path)) for path in paths]


def say(queue, text):
    print(f'page_queue.py: {text}', file=sys.stderr, flush=True)
    with open(queue['say'], 'a', encoding='utf-8') as f: f.write(f'page_queue.py: {text}\n')


def size_of(log): return os.path.getsize(log) if log and os.path.exists(log) else 0


def init(path, build, copies, say_to, copies_log, bind, files):
    """Writes the queue: pages with no time first, then the slowest first."""
    addresses = [page_times.named(load(file)[0]['address'], bind) for file in files]
    times = page_times.load_or_say()
    known = [page_times.time_of(address, build, times) for address in addresses]
    pages = {file: {'address': address, 'known': time_known, 'state': 'pending', 'deaths': 0, 'diedOn': None, 'copy': None, 'seconds': None} for file, address, time_known in zip(files, addresses, known)}
    save(path, {'build': build, 'copies': copies, 'say': say_to, 'copiesLog': copies_log, 'blamed': {},
                'set': files, 'pending': [files[i] for i in page_times.order(known)], 'pages': pages, 'takes': 0, 'takesAtReclaim': 0, 'refused': False, 'firstStart': None, 'lastEnd': None, 'busy': 0.0})


def next_of(queue, copy):
    """The page file this queue would give the copy, or None. It never gives again a page that died on it."""
    if queue['refused']: return None
    return next((f for f in queue['pending'] if queue['pages'][f]['diedOn'] != copy), None)


def take(queues, copy, now):
    """(the place of the queue, the next page file) for this copy, or None. A tie goes to the queue named first. A page that died is at the front of its queue and, having been taken before every page still pending, is the slowest of them all."""
    found = [(page_times.rank(queue['pages'][file]['known']), place, file) for place, queue in enumerate(queues) if (file := next_of(queue, copy))]
    if not found: return None
    _, place, file = min(found)
    queue = queues[place]
    queue['pending'].remove(file)
    page = queue['pages'][file]
    if page['diedOn'] is not None: say(queue, f"copy {page['diedOn']} died on page {page_times.port(page['address'])}: read again by copy {copy}")
    page.update(state='taken', copy=copy, started=now, logFrom=size_of(queue['copiesLog']))
    queue['takes'] += 1
    queue['firstStart'] = queue['firstStart'] or now
    return place, file


def folder_of(file): return file.removesuffix('.json')


def browser_did_not_start(suite):
    """True where a test of the report's suite failed as its browser was started: it never began, so its page was not read, though the run leaves a report."""
    errors = (error.get('message', '') for spec in suite.get('specs', []) for test in spec['tests'] for result in test['results'] for error in result.get('errors', []))
    return any('browserType.launch:' in message for message in errors) or any(map(browser_did_not_start, suite.get('suites', [])))


def why_dead(file, status):
    """(why the run of the page file is dead, or None; whether it left a reading)."""
    folder = folder_of(file)
    report, run = (os.path.join(folder, name) for name in ('report.json', 'run.json'))
    if not (os.path.isfile(report) and os.path.isfile(run)): return 'it left no reading', False
    if status: return f'it ended with status {status}', False
    if browser_did_not_start(load(report)): return 'its browser did not start', False
    if broken_runtimes(load(run)): return 'its runtime failed', True
    return None, True


def lines_of(queue, copy, start):
    """The lines that the runs of this copy wrote into the copies' log from `start` on."""
    log = queue['copiesLog']
    if not (log and os.path.exists(log)): return []
    with open(log, encoding='utf-8') as f:
        f.seek(start)
        lines = [json.loads(line) for line in f]
    return [line for line in lines if line.get('copy') == str(copy)]


def note_blamed(queue, copy, page):
    """Adds the pages the run of `page`, which just ended, lost a process at the memory limit on, and returns those of every run of this copy in this build. That run's lines alone are read: the copy reads other builds' pages between."""
    blamed = queue['blamed'].get(str(copy), [])
    here = {address for line in lines_of(queue, copy, page['logFrom']) for address in line.get('blamed', [])}
    queue['blamed'][str(copy)] = sorted(here.union(blamed))
    return queue['blamed'][str(copy)]


def refuse_over_limit(queue, copy, page):
    blamed = note_blamed(queue, copy, page)
    if len(blamed) < copy_limit.REFUSE_AT or queue['refused']: return
    queue['refused'] = True
    say(queue, f"the reading is refused: processes were killed at the memory limit on {', '.join(blamed)}")
    copy_limit.report('discarded', reason='memory-limit')


def died(queue, file, why, left_reading):
    """A dead run: back to the front the first time, its folder moved aside; a second death stands."""
    page = queue['pages'][file]
    name = page_times.port(page['address'])
    page['deaths'] += 1
    page['diedOn'] = page['copy']
    page['why'] = why      # said beside the figure (own_page.py `queued`, A11-1191)
    if page['deaths'] >= DEATHS:
        # a failed runtime is joined, so that the reading is found spoiled and its recordings are kept apart
        page['state'] = 'spoiled' if left_reading else 'lost'
        say(queue, f"copy {page['copy']} died on page {name} ({why}), the second time: not read again")
        refused = any(line.get('refused') for line in lines_of(queue, page['copy'], page['logFrom']))
        if not left_reading: copy_limit.report('discarded', reason='memory-limit' if refused else 'runtime-failed')
        return
    say(queue, f"copy {page['copy']} died on page {name} ({why}): another copy is to read it")
    folder = folder_of(file)
    if os.path.isdir(folder):
        aside = os.path.join(os.path.dirname(folder), 'dead'); os.makedirs(aside, exist_ok=True)
        shutil.move(folder, os.path.join(aside, f"{os.path.basename(folder)}-copy-{page['copy']}"))
    page['state'] = 'pending'
    queue['pending'].insert(0, file)


def done(queue, copy, file, status, now):
    page = queue['pages'][file]
    queue['busy'] += now - page['started']
    queue['lastEnd'] = now
    why, left_reading = why_dead(file, status)
    if why: died(queue, file, why, left_reading)
    else:
        # A11-1197: the time the copy waited for room is not the page's: it would order the next reading by the queue, and foretell its end too late
        waited = sum(line.get('waited', 0) for line in lines_of(queue, copy, page['logFrom']))
        page.update(state='kept', seconds=round(max(0.0, now - page['started'] - waited), 1))
    refuse_over_limit(queue, copy, page)


def reclaim(queues):
    """Every loop has ended: a page still taken died with its loop. True where one more loop is to read what is pending: not where the last one took nothing. The loops are all queues' alike, so what one took of any queue counts for each."""
    for queue in queues:
        for file, page in queue['pages'].items():
            if page['state'] == 'taken': died(queue, file, 'its loop ended', False)
    took = any(queue['takes'] > queue['takesAtReclaim'] for queue in queues)
    for queue in queues: queue['takesAtReclaim'] = queue['takes']
    return took and any(queue['pending'] and not queue['refused'] for queue in queues)


def kept(queue):
    """(the folders that are the reading, in the set's order; what is wrong). Each page of the set has exactly one."""
    wrong = ['it was refused'] if queue['refused'] else []
    wrong += [f"page {page_times.port(queue['pages'][file]['address'])} was not read" for file in queue['set'] if queue['pages'][file]['state'] not in ('kept', 'spoiled')]
    addresses = [page['address'] for page in queue['pages'].values()]
    wrong += [f'page {page_times.port(a)} is in the set twice' for a in sorted({a for a in addresses if addresses.count(a) > 1})]
    return [folder_of(file) for file in queue['set']], wrong


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    p = sub.add_parser('init'); p.add_argument('queue'); p.add_argument('--build', required=True); p.add_argument('--copies', type=int, required=True); p.add_argument('--say', required=True); p.add_argument('--copies-log'); p.add_argument('--bind'); p.add_argument('files', nargs='+')
    p = sub.add_parser('take'); p.add_argument('copy', type=int); p.add_argument('queues', nargs='+')
    p = sub.add_parser('done'); p.add_argument('queue'); p.add_argument('copy', type=int); p.add_argument('file'); p.add_argument('status', type=int)
    sub.add_parser('reclaim').add_argument('queues', nargs='+')
    sub.add_parser('kept').add_argument('queue')
    p = sub.add_parser('idle'); p.add_argument('queue'); p.add_argument('--among', nargs='+')
    a = ap.parse_args(argv)
    if a.command == 'init': init(a.queue, a.build, a.copies, a.say, a.copies_log, a.bind, a.files)
    elif a.command == 'take':
        with held_all(a.queues) as queues:
            taken = take(queues, a.copy, time.time())
            print(f'{a.queues[taken[0]]} {taken[1]}' if taken else '')
    elif a.command == 'done':
        with held(a.queue) as queue: done(queue, a.copy, a.file, a.status, time.time())
    elif a.command == 'reclaim':
        with held_all(a.queues) as queues: print('more' if reclaim(queues) else '')
    elif a.command == 'idle': print(f'{page_times.idle_share(load(a.queue), [load(path) for path in a.among or [a.queue]]):.1f}')
    else:
        folders, wrong = kept(load(a.queue))
        if wrong: print(f"page_queue.py: {'; '.join(wrong)}", file=sys.stderr); return 1
        print(' '.join(folders))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
