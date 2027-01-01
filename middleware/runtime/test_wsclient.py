"""A11-598: what the browser sends is received in time that grows with its size. Every page's answers, events and new pages come by one socket and one thread, and the tree of a large page is tens of megabytes:
joining each chunk to what had come copied it all every time, seconds under Python's lock in which nothing else of the runtime ran."""
import time, unittest

import wsclient


class Chunks:
    """A socket that gives what it holds `size` bytes at a time."""
    def __init__(self, data, size): self.data = memoryview(data); self.size = size; self.at = 0
    def recv(self, limit):
        chunk = bytes(self.data[self.at:self.at + min(limit, self.size)]); self.at += len(chunk); return chunk


def frame(payload, final=True, opcode=0x1):
    return bytes([(0x80 if final else 0) | opcode, 127]) + len(payload).to_bytes(8, 'big') + payload


def client(data, size=65536):
    ws = wsclient.WebSocket.__new__(wsclient.WebSocket); ws.sock = Chunks(data, size); ws._buffer = b''
    return ws


class Receiving(unittest.TestCase):
    def test_a_large_message_is_received_without_copying_what_has_come_for_every_chunk(self):
        payload = b'x' * 16_000_000
        ws = client(frame(payload), size=4096)      # four thousand chunks: copied each time, 32 GB
        started = time.process_time(); got = ws.recv()
        self.assertLess(time.process_time() - started, 1.0); self.assertEqual(len(got), len(payload))

    def test_messages_that_share_chunks_and_frames_of_one_message_come_out_whole(self):
        ws = client(frame(b'first') + frame(b'sec', final=False) + frame(b'ond', opcode=0x0) + frame(b'third' * 100), size=7)
        self.assertEqual([ws.recv(), ws.recv(), ws.recv()], ['first', 'second', 'third' * 100])

    def test_a_browser_that_closes_in_the_middle_of_a_message_is_an_error(self):
        with self.assertRaises(ConnectionError): client(frame(b'x' * 100)[:50], size=7).recv()


class Handshake(unittest.TestCase):
    def host(self, url):
        """The `Host` line of the handshake with `url`."""
        said = []
        class Socket:
            def sendall(self, data): said.append(data.decode())
            def recv(self, limit): return b''
        real = wsclient.socket.create_connection
        wsclient.socket.create_connection = lambda *a, **k: Socket()
        try:
            with self.assertRaises(ConnectionError): wsclient.WebSocket(url)
        finally: wsclient.socket.create_connection = real
        return next(line for line in said[0].split('\r\n') if line.startswith('Host:'))

    def test_an_ipv6_address_keeps_its_brackets(self):
        self.assertEqual(self.host('ws://[::1]:9222/devtools/browser/a'), 'Host: [::1]:9222')
        self.assertEqual(self.host('ws://127.0.0.1:9222/devtools/browser/a'), 'Host: 127.0.0.1:9222')


if __name__ == '__main__': unittest.main()
