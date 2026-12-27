"""A11-1062: where this computer reports to, or nothing. Off unless a settings file (~/.config/a11ign/foresay-monitor.json, or the file $FORESAY_MONITOR names) names an address:

    { "name": "agents", "address": "http://127.0.0.1", "metrics": "<url>", "logs": "<url>", "alwaysReading": false }"""
import json, os, re, sys

DEFAULT = os.path.join('~', '.config', 'a11ign', 'foresay-monitor.json')
NAME = re.compile(r'[A-Za-z0-9.-]{1,63}')
METRICS = ':8428/api/v1/write'
LOGS = ':9428/insert/jsonline?_stream_fields=host,unit&_msg_field=message&_time_field=timestamp'


def load(env=None):
    """{name, metrics, logs, alwaysReading}, or None where nothing is to be sent. A file that cannot be used is said on stderr."""
    path = (os.environ if env is None else env).get('FORESAY_MONITOR') or os.path.expanduser(DEFAULT)
    try:
        with open(path, encoding='utf-8') as f: held = json.load(f)
        address = held.get('address')
        if not address: return None
        if not NAME.fullmatch(held.get('name') or ''): raise ValueError('"name" takes letters, digits, "." and "-"')
        address = address.rstrip('/')
        return {'name': held['name'], 'metrics': held.get('metrics') or address + METRICS, 'logs': held.get('logs') or address + LOGS, 'alwaysReading': held.get('alwaysReading') is True}
    except FileNotFoundError: return None
    except (OSError, ValueError, AttributeError, TypeError) as e:
        print(f'foresay monitor: nothing is sent: {path} cannot be used ({e})', file=sys.stderr)
        return None
