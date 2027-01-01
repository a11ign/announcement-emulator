"""A11-1059: whether every development page answers: the pages of the frozen-pages.json of each round rounds.txt lists, asked for once each at the address the page server binds.

    frozen_pages.sh check-pages      one line for each page (port, live address, `200` or what happened), then the count; exit 0 where all answer, 1 where one does not, 2 where it could not tell which pages to ask

The address is FROZEN_BIND, else the one FROZEN_HOME's serve.json has, and is printed as `capture-host` (ADR 0047)."""
import concurrent.futures, http.client, json, os, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import served_by           # noqa: E402
import snapshot_homes      # noqa: E402

ROUNDS = os.path.join(HERE, '..', 'results', 'dev-loop', 'rounds.txt')
PAGES = 'frozen-pages.json'
ANSWER_SECONDS = 10
THREADS = 4


def development_pages(rounds_file, kept=True):
    """[(port, path, live address)] of the saved pages of every round, each port and path once. A round without a pages file is of live pages, unless its line names a home of saved ones. `kept=False` leaves out the rounds whose records stay on this host."""
    middleware = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(rounds_file))))
    found = {}
    for round_ in snapshot_homes.rounds(rounds_file):
        path = os.path.join(middleware, round_.dir, PAGES)
        if (round_.kept and not kept) or round_.asked or (round_.snapshots is None and not os.path.exists(path)): continue      # no server of an `asked` round runs between passes
        with open(path, encoding='utf-8') as f: sample = json.load(f)['sample']
        for page in sample:
            url = urllib.parse.urlsplit(page['url'])
            found[url.port, url.path + (f'?{url.query}' if url.query else '')] = page['live']
    if not found: raise ValueError(f'no saved page in the rounds of {rounds_file}')
    return sorted((port, path, live) for (port, path), live in found.items())


def answer_of(bind, port, path, seconds):
    """`200`, or what happened instead. A redirect is not followed: the page is to answer at its own address."""
    connection = http.client.HTTPConnection(bind, port, timeout=seconds)
    try:
        connection.request('GET', path, headers={'Connection': 'close'})
        response = connection.getresponse()
        response.read()
        return str(response.status)
    except (OSError, http.client.HTTPException) as e: return f'no answer ({type(e).__name__})'
    finally: connection.close()


def check(bind, pages, seconds=ANSWER_SECONDS):
    """Prints each page's answer; how many did not answer 200."""
    with concurrent.futures.ThreadPoolExecutor(THREADS) as pool:
        answers = list(pool.map(lambda page: answer_of(bind, page[0], page[1], seconds), pages))
    for (port, path, live), answer in zip(pages, answers): print(f'{port}  {live}  http://{served_by.SERVER_NAME}:{port}{path}  {answer}')
    silent = sum(1 for answer in answers if answer != '200')
    print(f'{len(pages) - silent} of {len(pages)} development pages answer')
    return silent


def bind_address():
    if os.environ.get('FROZEN_BIND'): return os.environ['FROZEN_BIND']
    home = os.environ.get('FROZEN_HOME') or os.path.join(snapshot_homes.shared_folder(), 'frozen-pages')
    bind = snapshot_homes.serve_json(home).get('bind')
    if not bind: raise ValueError(f'no address to ask: set FROZEN_BIND, or serve {home} first')
    return bind


def main(rounds_file=ROUNDS):
    try: bind, pages = bind_address(), development_pages(rounds_file)
    except (OSError, ValueError, KeyError) as e:
        print(f'check-pages: {e}', file=sys.stderr)
        return 2
    return 1 if check(bind, pages) else 0


if __name__ == '__main__': sys.exit(main(*sys.argv[1:]))
