"""A11-1150: the pages of one build's reading, one to a file (`dev_loop.py batches <pages> 1 <folder>`), which its copies take one at a time as they come free (dev_loop.sh).

    python3 page_queue.py init <queue.json> --build <b> --copies <n> --say <log> [--copies-log <log>] [--bind <address>] <page file>...
    python3 page_queue.py take <queue.json> <copy>                      prints the page file the copy reads next, or nothing where there is none for it
    python3 page_queue.py done <queue.json> <copy> <page file> <status> how its run ended
    python3 page_queue.py reclaim <queue.json>                          after the loops have ended: prints `more` where one more loop is to read what is left
    python3 page_queue.py kept <queue.json>                             the folders of the runs that are the reading, in the set's order; status 1 where a page has not exactly one
    python3 page_queue.py idle <queue.json>                             the copy-minutes that were idle

A run of a page is dead where its status is not 0, it left no `report.json` or `run.json`, or its runtime failed, and where its loop ended with the page still taken. A dead page goes back to the front once, for another
copy than the one it died on, and its run's folder is moved out of the build's batches, so that it is never joined or replayed. A second death stands: a run that left no report keeps the build from being kept, and
one whose runtime failed spoils the reading, as before. A copy that has had REFUSE_AT pages a kill at the memory limit was blamed on (copy_limit.py) ends the build's reading."""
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


def say(queue, text):
    print(f'page_queue.py: {text}', file=sys.stderr, flush=True)
    with open(queue['say'], 'a', encoding='utf-8') as f: f.write(f'page_queue.py: {text}\n')


def size_of(log): return os.path.getsize(log) if log and os.path.exists(log) else 0


def init(path, build, copies, say_to, copies_log, bind, files):
    """Writes the queue: pages with no time first, then the slowest first."""
    addresses = [page_times.named(load(file)[0]['address'], bind) for file in files]
    times = page_times.load_or_say()
    known = [page_times.time_of(address, build, times) for address in addresses]
    pages = {file: {'address': address, 'state': 'pending', 'deaths': 0, 'diedOn': None, 'copy': None, 'seconds': None} for file, address in zip(files, addresses)}
    save(path, {'build': build, 'copies': copies, 'say': say_to, 'copiesLog': copies_log, 'from': size_of(copies_log),
                'set': files, 'pending': [files[i] for i in page_times.order(known)], 'pages': pages, 'takes': 0, 'takesAtReclaim': 0, 'refused': False, 'firstStart': None, 'lastEnd': None, 'busy': 0.0})


def take(queue, copy, now):
    """The next page file for this copy, or None. It never takes again a page that died on it."""
    if queue['refused']: return None
    file = next((f for f in queue['pending'] if queue['pages'][f]['diedOn'] != copy), None)
    if file is None: return None
    queue['pending'].remove(file)
    page = queue['pages'][file]
    if page['diedOn'] is not None: say(queue, f"copy {page['diedOn']} died on page {page_times.port(page['address'])}: read again by copy {copy}")
    page.update(state='taken', copy=copy, started=now, logFrom=size_of(queue['copiesLog']))
    queue['takes'] += 1
    queue['firstStart'] = queue['firstStart'] or now
    return file


def folder_of(file): return file.removesuffix('.json')


def why_dead(file, status):
    """(why the run of the page file is dead, or None; whether it left a reading)."""
    folder = folder_of(file)
    report, run = (os.path.join(folder, name) for name in ('report.json', 'run.json'))
    if not (os.path.isfile(report) and os.path.isfile(run)): return 'it left no reading', False
    if status: return f'it ended with status {status}', False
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


def blamed_on(queue, copy):
    """The pages that the runs of this copy, in this build, lost a process at the memory limit on."""
    return sorted({address for line in lines_of(queue, copy, queue['from']) for address in line.get('blamed', [])})


def refuse_over_limit(queue, copy):
    blamed = blamed_on(queue, copy)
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
    refuse_over_limit(queue, copy)


def reclaim(queue):
    """Every loop has ended: a page still taken died with its loop. True where one more loop is to read what is pending: not where the last one took nothing."""
    for file, page in queue['pages'].items():
        if page['state'] == 'taken': died(queue, file, 'its loop ended', False)
    more = bool(queue['pending']) and not queue['refused'] and queue['takes'] > queue['takesAtReclaim']
    queue['takesAtReclaim'] = queue['takes']
    return more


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
    p = sub.add_parser('take'); p.add_argument('queue'); p.add_argument('copy', type=int)
    p = sub.add_parser('done'); p.add_argument('queue'); p.add_argument('copy', type=int); p.add_argument('file'); p.add_argument('status', type=int)
    for name in ('reclaim', 'kept', 'idle'): sub.add_parser(name).add_argument('queue')
    a = ap.parse_args(argv)
    if a.command == 'init': init(a.queue, a.build, a.copies, a.say, a.copies_log, a.bind, a.files)
    elif a.command == 'take':
        with held(a.queue) as queue: print(take(queue, a.copy, time.time()) or '')
    elif a.command == 'done':
        with held(a.queue) as queue: done(queue, a.copy, a.file, a.status, time.time())
    elif a.command == 'reclaim':
        with held(a.queue) as queue: print('more' if reclaim(queue) else '')
    elif a.command == 'idle': print(f'{page_times.idle_minutes(load(a.queue)):.1f}')
    else:
        folders, wrong = kept(load(a.queue))
        if wrong: print(f"page_queue.py: {'; '.join(wrong)}", file=sys.stderr); return 1
        print(' '.join(folders))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
