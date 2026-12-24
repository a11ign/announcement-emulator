"""Which browser on this machine is this runtime's own (A11-945). The browser chooses its DevTools port (`--remote-debugging-port=0`) and writes it, with its WebSocket's path, into its profile folder; the launch carries a
mark no other has (`--foresay-browser=<mark>`, launch.ts), and a browser is read only once it has said that mark back. A port chosen for it could be taken by another run's browser before it was bound, and the
tests of one run were then told the other's pages.

A browser that is not this runtime's is asked `SystemInfo.getInfo` and nothing else, and let go."""
import json, os, socket, sys, time

from wsclient import Refused, WebSocket

LOOK_EVERY = 0.01      # seconds between two looks for a browser: Playwright makes its first page a few hundred ms after the browser starts
ANSWER_LIMIT = 2.0     # seconds a browser is given to answer
ASK_AGAIN = 1.0        # seconds before an address that did not answer is asked again
PORT_FILE = 'DevToolsActivePort'
MARK = '--foresay-browser='


def port_files(profiles):
    """The `DevToolsActivePort` of each profile folder Playwright has made under `profiles` (`playwright_chromiumdev_profile-XXXXXX`), the newest folder first. A suite that gives `launchPersistentContext` a folder
    of its own is not found. (No `glob`: the runtime's Python holds only what the bundle's keep lists name.)"""
    found = []
    try:
        with os.scandir(profiles) as entries:
            for entry in entries:
                if not (entry.name.startswith('playwright_') and 'dev_profile-' in entry.name): continue
                try: found.append((entry.stat().st_mtime, os.path.join(entry.path, PORT_FILE)))
                except OSError: pass      # removed since it was listed
    except OSError: return []
    return [path for _, path in sorted(found, reverse=True)]


def address_in(path):
    """The browser's WebSocket address as `path` says it (the port, then the path), or None where there is no file or it is still being written."""
    try:
        with open(path, encoding='utf-8') as f: lines = f.read().split()
    except (OSError, ValueError): return None
    if len(lines) < 2 or not lines[0].isdigit() or not lines[1].startswith('/devtools/browser/'): return None
    return f'ws://127.0.0.1:{lines[0]}{lines[1]}'


def ask(ws, number, method):
    ws.send(json.dumps({'id': number, 'method': method}))
    while (message := json.loads(ws.recv())).get('id') != number: pass
    if 'error' in message: raise Refused(message['error'].get('message'))
    return message['result']


def proven(address, mark):
    """(socket, version) of the browser at `address` whose launch carries `mark`, on the very socket it said so on, so that nothing can change between the proof and the use. Raises `Refused` for one that answers and is
    not it, and OSError for one that does not answer."""
    ws = WebSocket(address, timeout=ANSWER_LIMIT)
    try:
        ws.sock.settimeout(ANSWER_LIMIT)
        if MARK + mark not in str(ask(ws, 1, 'SystemInfo.getInfo').get('commandLine', '')).replace('"', ' ').split(): raise Refused("its launch does not carry this runtime's mark")
        version = ask(ws, 2, 'Browser.getVersion')
        ws.sock.settimeout(None)
    except BaseException:
        ws.close()
        raise
    return ws, version


class OwnBrowser:
    """Where `Cdp` finds its browser: `connect` returns when this worker's browser is up and proven. A browser that is launched again (a restarted worker) has a new profile folder and the same mark."""
    def __init__(self, mark, profiles):
        self.mark, self.profiles = mark, profiles
        self.refused = set(); self.later = {}      # `later`: address -> when an address that did not answer is asked again

    def connect(self, stopped):
        """(socket, the browser's `product`, its address), or (None, None, None) once `stopped()`."""
        while not stopped():
            for path in port_files(self.profiles):
                address = address_in(path)
                if address is None or address in self.refused or time.monotonic() < self.later.get(address, 0): continue
                try: ws, version = proven(address, self.mark)
                except Refused as why:
                    self.refused.add(address)
                    print(f'foresay: the browser at {address.split("/")[2]} is not this worker\'s and is not read: {why}', file=sys.stderr)
                except (OSError, ValueError): self.later[address] = time.monotonic() + ASK_AGAIN
                else: return ws, version.get('product'), address
                if stopped(): break
            time.sleep(LOOK_EVERY)
        return None, None, None
