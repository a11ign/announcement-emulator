"""The captures of fetched fleet jobs (`fleet job fetch <id> --to <dir>`), one object a capture."""
import dataclasses, datetime, json, os, urllib.parse

from two_readers.design import GUIDEPUP, READERS


@dataclasses.dataclass
class Capture:
    job: str
    port: int
    path: str
    box: str
    number: int      # the pass
    reader: str
    body: dict
    edge: str      # the Edge the job's manifest names
    started: str
    finished: str
    record: dict
    status: str = None      # what the job's manifest says of the capture, so that one that failed with no record still has a reason
    http_status: int = None
    error: str = None

    @property
    def capture(self): return (self.record or {}).get('capture') or {}

    @property
    def worker_code(self): return (self.capture.get('environment') or {}).get('workerCode')

    @property
    def seconds(self): return (instant(self.finished) - instant(self.started)).total_seconds()

    @property
    def name(self): return f'{self.job} {self.port} {self.reader} {self.box} pass {self.number}'


@dataclasses.dataclass(frozen=True)
class Sides:
    """The two things a comparison sets against each other (A11-1178): the two readers, or, where `reader` is set, two worker versions of that reader, each side named by its worker code."""
    names: tuple = READERS
    reader: str = None

    def holds(self, capture):
        """Whether the capture is of a reader that is compared, whatever its version."""
        return self.reader is None or capture.reader == self.reader

    def of(self, capture):
        """The name of the side the capture is on, or None where it is on neither."""
        if self.reader is None: return capture.reader
        return capture.worker_code if self.holds(capture) and capture.worker_code in self.names else None

    def reader_of(self, name): return self.reader or name

    def split(self, counted):
        """check's {port: {reader: [capture]}} as {port: {side: [capture]}}."""
        if self.reader is None: return counted
        return {port: {name: [c for c in by_reader.get(self.reader, []) if self.of(c) == name] for name in self.names} for port, by_reader in counted.items()}


def instant(text): return datetime.datetime.fromisoformat(text.replace('Z', '+00:00'))


def reader_of(body, records):
    """The reader a job asked for, or where it named none, the one its captures say read them: which reader the worker takes by itself changed with worker 0.46.0. A job that says neither is as old as the first reader."""
    said = (((record or {}).get('capture') or {}).get('environment') or {} for record in records)
    return body.get('screenReaderBackend') or next((of['screenReaderBackend'] for of in said if of.get('screenReaderBackend')), GUIDEPUP)


def load_job(folder, ports=None):
    """The job's captures; with `ports`, only those pages' records are opened."""
    with open(os.path.join(folder, 'manifest.json'), encoding='utf-8') as f: manifest = json.load(f)
    body = manifest.get('body') or {}
    edge = (((manifest.get('pins') or {}).get('pins') or {}).get('fleetVersions') or {}).get('edge', {}).get('version')
    found = []
    for entry in manifest['captures']:
        if entry.get('status') == 'pending': continue      # never started, e.g. left in a cancelled job: not a failed capture
        url = urllib.parse.urlsplit(entry['page'])
        if ports is not None and url.port not in ports: continue
        record = None
        if entry.get('file') and os.path.exists(os.path.join(folder, entry['file'])):
            with open(os.path.join(folder, entry['file']), encoding='utf-8') as f: record = json.load(f)
        found.append(Capture(job=manifest['job'], port=url.port, path=url.path + (f'?{url.query}' if url.query else ''), box=entry.get('box'), number=entry['pass'],
                             reader=None, body=body, edge=edge, started=entry.get('startedAt'), finished=entry.get('finishedAt'), record=record,
                             status=entry.get('status'), http_status=entry.get('httpStatus'), error=entry.get('error')))
    reader = reader_of(body, [capture.record for capture in found])
    for capture in found: capture.reader = reader
    return found


def load(folders, ports=None):
    """Every capture of the job folders, in the order the jobs were submitted (their ids are stamped with the time)."""
    return sorted((c for folder in folders for c in load_job(folder, ports)), key=lambda c: (c.job, c.port, c.number))


def job_folders(root):
    """The folders under `root` that hold a manifest.json."""
    return sorted(path for path, _, files in os.walk(root) if 'manifest.json' in files)
