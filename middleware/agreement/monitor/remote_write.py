"""A11-1062: a Prometheus remote write request, the one form the store takes figures in: a protobuf `WriteRequest` in a snappy block. Written here with the standard library alone, as atomaut's
src/ticket-mode/failure-alerts/remote-write.ts writes its own. The block holds literals only, which every snappy reader takes: nothing is compressed."""
import struct

CHUNK = 65536
HEADERS = {'Content-Type': 'application/x-protobuf', 'Content-Encoding': 'snappy', 'X-Prometheus-Remote-Write-Version': '0.1.0'}


def varint(number):
    out = bytearray()
    while number > 0x7f: out.append(number & 0x7f | 0x80); number >>= 7
    out.append(number)
    return bytes(out)


def field(number, payload):
    """A length-delimited protobuf field."""
    return varint(number << 3 | 2) + varint(len(payload)) + payload


def series(name, labels, value, time_ms):
    pairs = sorted({'__name__': name, **labels}.items())
    named = b''.join(field(1, field(1, k.encode()) + field(2, str(v).encode())) for k, v in pairs)
    sample = varint(1 << 3 | 1) + struct.pack('<d', value) + varint(2 << 3) + varint(time_ms)
    return named + field(2, sample)


def snappy(data):
    out = bytearray(varint(len(data)))
    for start in range(0, len(data), CHUNK):
        chunk = data[start:start + CHUNK]
        length = len(chunk) - 1
        out += bytes([length << 2]) if length < 60 else bytes([61 << 2]) + struct.pack('<H', length)
        out += chunk
    return bytes(out)


def request(samples):
    """The body for [(name, labels, value, time in ms)]."""
    return snappy(b''.join(field(1, series(*sample)) for sample in samples))
