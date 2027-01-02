"""What each side said of a set's pages (A11-1298), as the measure reads it: no reader and no parser of its own.

NVDA's side is a fetched fleet job (`nvda`), Foresay's a Playwright report of the corpus project over the same files (`foresay`). Both give, for each page, the lists a key asks for and the first lap of the Tab walk. NVDA's
words are kept with the job and the versions that said them; Foresay's are kept in a file of their own and never fill NVDA's place (ADR 0021)."""
import json, pathlib, urllib.parse

import measure

LISTS = ('links', 'formFields', 'graphics', 'headings', 'landmarks', 'lists', 'frames')


def page_of(address): return urllib.parse.urlsplit(address).path.rsplit('/', 1)[-1].removesuffix('.html')


def said(channels, stops):
    return {**{name: channels[name] for name in LISTS}, 'tab': stops}


def lines_of(record): return record['capture']['transcript']


def nvda(job):
    """The captures of a fetched job folder: {job, versions, pages: {page: [what each pass said]}}. A capture that failed is refused by name: a page read once is not a page NVDA is steady on."""
    job = pathlib.Path(job)
    manifest = json.loads((job / 'manifest.json').read_text())
    pages, versions = {}, set()
    for entry in sorted(manifest['captures'], key=lambda entry: (entry['page'], entry['pass'])):
        record = json.loads((job / entry['file']).read_text()) if entry['status'] == 'done' else None
        channels = measure.fleet_channels(record)
        if channels is None: raise ValueError(f"{entry['page']} pass {entry['pass']} was not captured: {entry.get('error') or entry['status']}")
        stops = [phrase for _, phrase in measure.first_lap(channels['stops'])[0]]
        pages.setdefault(page_of(entry['page']), []).append({**said(channels, stops), 'lines': lines_of(record)})
        heard = record['capture']['environment']
        versions.add(tuple((name, heard[name]) for name in ('screenReaderVersion', 'screenReaderBackend', 'browserVersion', 'windowsBuild', 'workerCode', 'captureProtocol', 'windowSize')))
    if len(versions) != 1: raise ValueError(f'the captures were made by {len(versions)} different sets of versions')
    return {'job': manifest['job'], 'date': manifest['startedAt'][:10], 'versions': dict(versions.pop()), 'pages': pages}


def foresay(report, build):
    """{build, date, pages: {page: what Foresay said}} of a Playwright JSON report of the corpus project over the same pages. A page whose test did not finish is refused."""
    report = json.loads(pathlib.Path(report).read_text())
    pages = {}
    for address, prediction in measure.passive_predictions(report).items():
        if not prediction.get('finished', True): raise ValueError(f'the reading of {address} did not finish')
        channels, _ = measure.passive_channels(prediction)
        stops = [phrase for _, phrase in measure.predicted_lap(channels['stops'], [])]
        pages[page_of(address)] = said(channels, stops)
    return {'build': build, 'date': report['stats']['startTime'][:10], 'pages': pages}
