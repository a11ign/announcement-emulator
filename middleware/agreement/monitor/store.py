"""A11-1062's stand-in for the monitoring store, for its tests: it listens on 127.0.0.1, unpacks remote write and JSON lines, and keeps what it got. `silent()` is a listener that takes a connection and never answers."""
import json, socket, struct, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def varint(data, at):
    number = shift = 0
    while True:
        byte = data[at]; at += 1; number |= (byte & 0x7f) << shift; shift += 7
        if byte < 0x80: return number, at


def unsnappy(data):
    """A block of literals."""
    length, at = varint(data, 0)
    out = bytearray()
    while at < len(data):
        tag = data[at]; at += 1
        assert tag & 3 == 0, 'not a literal'
        size = tag >> 2
        if size >= 60:
            extra = size - 59
            size = int.from_bytes(data[at:at + extra], 'little'); at += extra
        out += data[at:at + size + 1]; at += size + 1
    assert len(out) == length
    return bytes(out)


def fields(data):
    at = 0
    while at < len(data):
        key, at = varint(data, at)
        number, wire = key >> 3, key & 7
        if wire == 2: size, at = varint(data, at); value = data[at:at + size]; at += size
        elif wire == 1: value = struct.unpack('<d', data[at:at + 8])[0]; at += 8
        else: value, at = varint(data, at)
        yield number, value


def decode(body):
    """[(name, labels, value, time in ms)] of a remote write request."""
    found = []
    for _, series in fields(unsnappy(body)):
        labels, samples = {}, []
        for number, value in fields(series):
            if number == 1: pair = dict(fields(value)); labels[pair[1].decode()] = pair[2].decode()
            else: sample = dict(fields(value)); samples.append((sample[1], sample[2]))
        name = labels.pop('__name__')
        found += [(name, labels, value, at) for value, at in samples]
    return found


class Store:
    def __init__(self):
        self.samples, self.lines, self.bodies = [], [], []
        store = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                store.bodies.append((self.path, body))
                if self.path.startswith('/api/v1/write'): store.samples += decode(body)
                else: store.lines += [json.loads(line) for line in body.splitlines()]
                self.send_response(204); self.end_headers()

            def log_message(self, *_): pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}'

    def config(self, name='box1', **more):
        return {'name': name, 'metrics': self.url + '/api/v1/write', 'logs': self.url + '/insert/jsonline', 'alwaysReading': False, **more}

    def latest(self, name, **labels):
        """The last value of the figure with these labels, or None."""
        found = [value for n, has, value, _ in self.samples if n == name and all(has.get(k) == v for k, v in labels.items())]
        return found[-1] if found else None

    def close(self):
        self.server.shutdown(); self.server.server_close()


def silent():
    """(its URL, the socket): connections are taken by the kernel and nothing answers them."""
    listener = socket.socket(); listener.bind(('127.0.0.1', 0)); listener.listen(16)
    return f'http://127.0.0.1:{listener.getsockname()[1]}', listener


def nobody():
    """The URL of a port nobody listens on."""
    url, listener = silent(); listener.close()
    return url
