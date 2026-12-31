"""A11-1191: what a crash of the browser means to a pass, decided here and asked of this file.

A crash is what the corpus test noted of the browser's own signals (sample-suite/tests/corpus/browser-end.ts): the page crashed, or the browser's process ended. No error's words are read."""
import base64, json

ATTACHMENT = 'test-browser-end.json'
ROUNDS = 2      # a crashed page is read at most this often again, each time from a browser and a runtime of its own
WHAT = {'page': 'its page crashed', 'browser': "the browser's process ended"}


def ends_in(spec):
    """The ends noted in the last result of a spec's last test, or [] (a report of before the note has none)."""
    tests = spec.get('tests') or [{}]
    results = tests[-1].get('results') or [{}]
    return [end for a in results[-1].get('attachments', []) if a['name'] == ATTACHMENT for end in json.loads(base64.b64decode(a['body']))]


def said(ends):
    return list(dict.fromkeys(f"{WHAT[end['ended']]} ({end['phase']})" for end in ends))


def lost_its_browser(worker):
    """Whether a worker of a run summary never had a browser to name, and its runtime did not fail: a browser that ended before the runtime reached it leaves such a worker."""
    return 'startup' in worker and not worker['startup'].get('chromium') and not worker.get('failure')
