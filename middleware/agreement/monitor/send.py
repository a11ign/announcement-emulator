"""A11-1062: the one process of a computer that sends what its readings report (start.py starts it). It reads the events of every pass, keeps the figures, and every 15 s sends them and a line for each failure to
the address of the settings (README.md). It ends when no pass is left. No pass ever waits for it, and what cannot be sent is dropped, counted and told (`foresay_lost_total`) once the address answers again."""
import datetime, fcntl, http.client, json, os, shutil, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from monitor import events, gate, remote_write, settings, start, waiting      # noqa: E402

EVERY_SECONDS = 15
REQUEST_SECONDS = float(os.environ.get('FORESAY_MONITOR_REQUEST_SECONDS', 10))        # the limit the fleet's sender allows the same door; a reading of 2026-12-27 lost a line at 5
SILENT_SECONDS = 300          # a copy that lives and has given no sign for this long has stopped answering (progress.ts gives one every 60 s)
UNSTARTED_SECONDS = 120       # a pass folder in which no pass ever said it started
GIVEN_BACK = (0, 3, 75, 76, 77)      # read, scored with a lost page, or a turn or lease given back
MIB = 1024 * 1024
LOG_BYTES = 256 * 1024        # past this the log is renamed to sender.log.1, in place of the one before


def post(url, body, headers):
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers, method='POST'), timeout=REQUEST_SECONDS): pass


def error_name(error):
    """The class of what stopped a request: urllib wraps a refused or unmade connection in a URLError, whose reason says which."""
    return type(error.reason if type(error) is urllib.error.URLError else error).__name__


def fresh_state():
    return {'pages': {}, 'seconds': {}, 'errors': {}, 'lost': {}, 'chromiums': [], 'longest': 0, 'memory': 0, 'open': False, 'passes': {}}


def fresh_pass():
    return {'offsets': {}, 'pid': None, 'born': None, 'label': None, 'tree': {'version': 'unknown', 'commit': 'unknown'}, 'runs': {}, 'discarded': False, 'ended': False, 'status': None}


def fresh_run(chromium='unknown'):
    return {'chromium': chromium, 'pid': None, 'born': None, 'held': [], 'kept': None, 'began': False, 'reported': False, 'seen': None, 'silent': False}


def add(counts, key, amount=1): counts[key] = counts.get(key, 0) + amount


LOST_KEYS = {f'{what} {reason}': (what, reason) for what in gate.WHAT for reason in gate.LOSSES}


class Sender:
    """What the events of the passes under `home` add up to. `gather` reads them; `send` sends what is due."""

    def __init__(self, home, config, proc='/proc', now=time.time):
        self.home, self.config, self.proc, self.now = home, config, proc, now
        self.lines, self.scores = [], []
        self.state = self.load()

    def load(self):
        try:
            with open(os.path.join(self.home, 'state.json'), encoding='utf-8') as f: state = {**fresh_state(), **json.load(f)}
        except (OSError, ValueError): return fresh_state()
        state['lost'] = {key: count for key, count in state['lost'].items() if key in LOST_KEYS}      # a count with no reason, of a sender before, is dropped
        return state

    def save(self):
        path = os.path.join(self.home, 'state.json')
        with open(path + '.new', 'w', encoding='utf-8') as f: json.dump(self.state, f)
        os.replace(path + '.new', path)

    def pass_folders(self):
        try: return sorted(entry.path for entry in os.scandir(os.path.join(self.home, 'passes')) if entry.is_dir())
        except FileNotFoundError: return []

    def lives(self, pid, born): return pid is not None and born is not None and events.born(pid, self.proc) == born

    # ---- the events of the passes

    def gather(self):
        folders = {os.path.basename(folder): folder for folder in self.pass_folders()}
        for name in [n for n in self.state['passes'] if n not in folders]: del self.state['passes'][name]      # a sender was killed between closing it and saving
        for name, folder in folders.items(): self.gather_pass(folder, self.state['passes'].setdefault(name, fresh_pass()))

    def gather_pass(self, folder, held):
        dead = held['pid'] is not None and not self.lives(held['pid'], held['born'])      # asked before the files are read, so that nothing it wrote is missed
        found = self.new_lines(folder, held) + self.new_lines(folder, held)      # twice: what was written before a line of the first look is there at the second
        if any(event.get('e') == 'pass-end' for event in found): found += self.new_lines(folder, held)
        for event in sorted(found, key=lambda e: e['t']): self.apply(held, event)
        unstarted = held['pid'] is None and not held['runs'] and self.now() - os.path.getmtime(folder) > UNSTARTED_SECONDS
        ended = held['ended'] or dead or unstarted
        for run_id, run in held['runs'].items(): self.check_answering(held, run_id, run, ended)
        if ended: self.close(folder, held)

    def new_lines(self, folder, held):
        found = []
        try: names = sorted(os.listdir(folder))
        except OSError: return found
        for name in names:
            offset = held['offsets'].get(name, 0)
            try:
                with open(os.path.join(folder, name), 'rb') as f: f.seek(offset); text = f.read()
            except OSError: continue
            whole = text[:text.rfind(b'\n') + 1]
            held['offsets'][name] = offset + len(whole)
            for line in whole.splitlines():
                try: event = json.loads(line)
                except (ValueError, RecursionError) as e: self.lose('line', 'unreadable', event='unknown', error=type(e).__name__); continue
                if not isinstance(event, dict): self.lose('line', 'unreadable', event='unknown', error='NotAnObject')
                elif not isinstance(event.get('t'), (int, float)): self.lose('line', 'unreadable', event=self.known(event.get('e')), error='NoTime')
                else: found.append(event)
        return found

    def handler(self, name): return getattr(self, 'on_' + str(name).replace('-', '_'), None)

    def apply(self, held, event):
        handler = self.handler(event.get('e'))
        if not handler: return
        try: handler(held, event)
        except (KeyError, TypeError, ValueError, AttributeError, ArithmeticError) as e:      # an event that cannot be read is what was lost
            self.lose('line', 'unreadable', event=self.known(event.get('e')), error=type(e).__name__)

    def run_of(self, held, event):
        run = held['runs'].setdefault(str(event.get('run')), fresh_run())
        if event.get('chromium'): run['chromium'] = str(event['chromium'])
        if run['chromium'] not in self.state['chromiums'] and gate.allows({'chromium': run['chromium']}): self.state['chromiums'].append(run['chromium'])
        return run

    def on_tree(self, held, event): held['tree'] = {'version': str(event['version']), 'commit': str(event['commit'])}

    def on_pass_start(self, held, event):
        label = event.get('label')
        held.update(pid=event['pid'], born=event['born'], label=label if gate.allows({'pass': label}) else None)      # a long or odd out dir name costs the word, not the lines

    def on_pass_end(self, held, event): held.update(ended=True, status=event['status'])

    def on_copy_wait(self, held, event):
        """A copy that waits for room in the cluster's queue (A11-1197): its pass is one that reads, and is told of where it dies, and the copy is not yet one that runs."""
        if not any(other['runs'] for other in self.state['passes'].values()): self.state.update(longest=0, memory=0)      # a new reading
        return self.run_of(held, event)

    def on_copy_start(self, held, event): self.on_copy_wait(held, event).update(pid=event['pid'], born=event['born'])

    def on_copy_end(self, held, event):
        run = self.run_of(held, event)
        run['kept'] = bool(event['kept'])
        self.memory(event.get('peakMb'))
        if event.get('killed'): self.line(held, 'memory-limit', event['t'], chromium=run['chromium'])
        if run['kept']: self.settle(held, run)
        run['held'] = []

    def on_report_begin(self, held, event): self.run_of(held, event).update(began=True, seen=event['t'])

    def on_alive(self, held, event): self.run_of(held, event)['seen'] = event['t']

    def on_report_end(self, held, event): self.run_of(held, event).update(reported=True, seen=event['t'])

    def on_page(self, held, event):
        run = self.run_of(held, event)
        run['seen'] = event['t']
        self.memory(event.get('copyMb'))
        self.hold(held, run, event)

    def on_list_empty(self, held, event): self.hold(held, self.run_of(held, event), event)

    def on_discarded(self, held, event): self.discard(held, event['reason'], event['t'])

    def on_idle(self, held, event): self.scores.append(('foresay_idle_copy_minutes', {'chromium': str(event['chromium'])}, float(event['minutes']), int(event['t'] * 1000)))

    def on_figure(self, held, event):
        for row in event['rows']:
            labels = {'chromium': str(row['chromium']), 'set': str(row['set']), 'source': str(event['source'])}
            for name, key in (('foresay_figure_percent', 'percent'), ('foresay_coverage_percent', 'coverage'), ('foresay_misses', 'misses')):
                if row.get(key) is not None: self.scores.append((name, labels, float(row[key]), int(event['t'] * 1000)))
        for chromium, valid in event['valid'].items(): self.scores.append(('foresay_figure_valid', {'chromium': str(chromium)}, float(bool(valid)), int(event['t'] * 1000)))

    # ---- pages, held until their run of a copy is settled: a run that is dropped and read again is not in the result files, and is not counted

    def hold(self, held, run, event):
        run['held'].append(event)
        if run['pid'] is None or run['kept']: self.settle(held, run)      # no copy to wait for
        elif run['kept'] is False: run['held'] = []

    def settle(self, held, run):
        for event in run['held']:
            if event['e'] == 'list-empty': self.line(held, 'list-empty', event['t'], page=event.get('page'), list=event['list'], chromium=run['chromium'])
            else: self.count_page(held, run, event)
        run['held'] = []

    def count_page(self, held, run, event):
        result, chromium = event['result'], run['chromium']
        refused = gate.refused({'result': result, 'chromium': chromium})
        if refused: self.lose('figure', 'word-refused', event='page', words=refused); return
        add(self.state['pages'], f'{chromium} {result}')
        add(self.state['seconds'], chromium, float(event['seconds']))
        self.state['longest'] = max(self.state['longest'], float(event['seconds']))
        for kind in event.get('errors', []): self.line(held, kind, event['t'], page=event.get('page'), chromium=chromium)

    def memory(self, mb):
        if isinstance(mb, (int, float)): self.state['memory'] = max(self.state['memory'], mb * MIB)

    # ---- failures

    def line(self, held, kind, at, **words):
        """One line for a failure, and its count. A word that is not known is left out; one that does not pass the gate drops the line."""
        words = {name: str(value) for name, value in {**words, 'pass': held['label']}.items() if value is not None}
        refused = gate.refused({'kind': kind, **words})
        if refused: self.lose('line', 'word-refused', event=self.known(kind), words=refused); return
        add(self.state['errors'], kind)
        message = ' '.join([kind, *(f'{name}={value}' for name, value in words.items())])
        stamp = datetime.datetime.fromtimestamp(at, datetime.timezone.utc).isoformat(timespec='milliseconds')
        self.lines.append({'timestamp': stamp, 'message': message, 'host': self.config['name'], 'unit': 'foresay', 'event': kind, 'level': 'error'})

    def discard(self, held, reason, at):
        """One line for a pass that loses a reading, with the first reason known."""
        if held['discarded']: return
        held['discarded'] = True
        self.line(held, 'reading-discarded', at, reason=reason)

    def check_answering(self, held, run_id, run, ended):
        if not run['began'] or run['reported'] or run['silent']: return
        over = run['kept'] is not None      # the copy ended, and its reporter never said it had
        quiet = not ended and (self.now() - run['seen'] > SILENT_SECONDS or not self.lives(run['pid'], run['born']))
        if over or (quiet and run['pid'] is not None):
            run['silent'] = True
            self.line(held, 'copy-stopped-answering', self.now(), chromium=run['chromium'])

    def close(self, folder, held):
        for run in held['runs'].values():
            if run['kept'] is None: self.settle(held, run)      # nothing was said of the run: its pages are sent
        if held['runs'] and (held['status'] is None or held['status'] not in GIVEN_BACK):
            self.discard(held, 'pass-killed' if held['status'] is None else 'pass-failed', self.now())
        del self.state['passes'][os.path.basename(folder)]
        shutil.rmtree(folder, ignore_errors=True)

    # ---- what was lost

    def known(self, kind):
        """An event's or a line's kind where it is one of this sender's, so that the log takes no word it was given."""
        return kind if isinstance(kind, str) and (kind in gate.KINDS or self.handler(kind)) else 'unknown'

    def lose(self, what, reason, count=1, **said):
        """Counts what was lost under its reason, and says it in the log of this computer. `said` holds kinds, names and exception classes, never a value of an event."""
        add(self.state['lost'], f'{what} {reason}', count)
        stamp = datetime.datetime.fromtimestamp(self.now(), datetime.timezone.utc).isoformat(timespec='milliseconds')
        words = {'what': what, 'reason': reason, 'count': count, **said}
        path = os.path.join(self.home, 'sender.log')
        try:
            if os.path.exists(path) and os.path.getsize(path) > LOG_BYTES: os.replace(path, path + '.1')
            with open(path, 'a', encoding='utf-8') as f: f.write(' '.join([stamp, *(f'{name}={",".join(value) if isinstance(value, list) else value}' for name, value in words.items())]) + '\n')
        except OSError: pass

    # ---- the figures of now

    def readings(self):
        """The passes that are reading: from their first copy."""
        return [held for held in self.state['passes'].values() if held['runs']]

    def figures(self):
        at, state, readings = int(self.now() * 1000), self.state, self.readings()
        if readings: state['open'] = True
        out = []

        def figure(name, value, **labels): out.append((name, labels, float(value), at))

        running = [run['chromium'] for held in readings for run in held['runs'].values() if run['kept'] is None and self.lives(run['pid'], run['born'])]
        for chromium in state['chromiums']:
            figure('foresay_copies_running', running.count(chromium), chromium=chromium)
            for result in ('read', 'failed'): figure('foresay_pages_total', state['pages'].get(f'{chromium} {result}', 0), result=result, chromium=chromium)
            figure('foresay_page_seconds_total', state['seconds'].get(chromium, 0), chromium=chromium)
        if state['open']:
            figure('foresay_page_longest_seconds', state['longest'])
            figure('foresay_copy_memory_bytes', state['memory'])
        figure('foresay_readings', len(readings), state='running')
        figure('foresay_readings', waiting.waiting(self.proc), state='waiting')
        for chromium, version, commit in sorted({(run['chromium'], held['tree']['version'], held['tree']['commit']) for held in readings for run in held['runs'].values()}):
            figure('foresay_info', 1, chromium=chromium, version=version, commit=commit)
        # 0 once the reading has ended, and no 0 of a computer that should read all the time: it turns red where it stops
        if readings: figure('foresay_pass_open', 1)
        elif state['open'] and not self.config['alwaysReading']: figure('foresay_pass_open', 0)
        for kind in gate.KINDS: figure('foresay_errors_total', state['errors'].get(kind, 0), kind=kind)
        for key, (what, reason) in LOST_KEYS.items(): figure('foresay_lost_total', state['lost'].get(key, 0), what=what, reason=reason)
        return out

    # ---- sending

    def send(self):
        samples, scores = self.figures(), self.scores
        lines, self.lines, self.scores = self.lines, [], []
        host, passing = self.config['name'], []
        for name, labels, value, at in samples + scores:
            # an exam's score is one figure however often and wherever it is recorded, so it names no computer
            named = labels if labels.get('source') == 'exam' else {**labels, 'host': host}
            known, refused = name in gate.FIGURES, gate.refused(labels)
            if known and not refused: passing.append((name, named, value, at))
            else: self.lose('figure', 'word-refused', event='figure', figure=name if known else 'unknown', words=refused)
        self.deliver('figure', len(passing), self.config['metrics'], remote_write.request(passing), remote_write.HEADERS)
        if lines: self.deliver('line', len(lines), self.config['logs'], ''.join(json.dumps(line) + '\n' for line in lines).encode(), {'Content-Type': 'application/stream+json'})

    def deliver(self, what, count, url, body, headers):
        try: post(url, body, headers)
        except (OSError, ValueError, http.client.HTTPException) as e:
            status = {'status': e.code} if isinstance(e, urllib.error.HTTPError) else {}
            self.lose(what, 'not-sent', count, error=error_name(e), **status)

    def round(self):
        self.gather()
        self.send()
        self.save()


def serve(sender, every, sleep=time.sleep):
    """Rounds until no pass is left."""
    while True:
        sender.round()
        if not sender.pass_folders(): return
        sleep(every)


def run(home, config, every):
    """Serves the passes, one sender to a computer. Before it ends it lets the lock go and looks once more, so that a pass that started at that moment is served."""
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, 'sender.lock'), 'a', encoding='utf-8') as lock:
        while True:
            try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: return
            sender = Sender(home, config)
            serve(sender, every)
            fcntl.flock(lock, fcntl.LOCK_UN)
            if not sender.pass_folders(): return


def main():
    config = settings.load()
    if config: run(start.state_home(), config, float(os.environ.get('FORESAY_MONITOR_EVERY', EVERY_SECONDS)))
    return 0


if __name__ == '__main__': sys.exit(main())
