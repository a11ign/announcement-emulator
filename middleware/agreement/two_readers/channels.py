"""What a capture says, channel by channel, and whether the worker's clock cut what it asked."""
import json

import measure

PROBE_CHANNELS = {'focusContext': 'focusContext', 'focusReveal': 'focusReveal', 'routeChange': 'routeChange', 'dialogEscape': 'escape'}      # interaction key: channel
CHANNELS = (*measure.CHANNELS, 'transcript', *PROBE_CHANNELS.values())
# the `observed` entry that says whether each channel was asked
OBSERVED = {**measure.OBSERVED, 'focusContext': 'focusContext', 'focusReveal': 'focusReveal', 'routeChange': 'routeChange', 'escape': 'dialogEscape'}
DEADLINE = 'deadline'
OUT_OF_TIME = 'ran out of time'      # in the `why` of a probe the worker skipped for the clock; its other reasons for not asking (a failed reload, focus held in a field, a throw) are not the clock's


def probe_units(value):
    """A probe's answer as one string a field, and one an item where the field is a list."""
    if not isinstance(value, dict): return []
    out = []
    for key in sorted(value):
        for item in value[key] if isinstance(value[key], list) else [value[key]]: out.append(f'{key}: {json.dumps(item, ensure_ascii=False, sort_keys=True)}')
    return out


def channels(record):
    """{channel: [phrase]} of one record, or None where the capture did not succeed. The Tab walk is its first lap, without Edge's own controls, as the measure reads it."""
    out = measure.fleet_channels(record)
    if out is None: return None
    out['stops'] = [phrase for _, phrase in measure.first_lap(out['stops'])[0]]
    capture = record['capture']
    out['transcript'] = list(capture.get('transcript') or [])
    out.update({channel: probe_units((capture.get('interaction') or {}).get(key)) for key, channel in PROBE_CHANNELS.items()})
    return out


def failed(capture, channel):
    """{step, message} where an error of ours stopped the probe this channel is read from (A11-1122), else None."""
    return measure.failed_probes(capture).get(OBSERVED.get(channel))


def cut(capture, channel):
    """Whether the worker's clock cut what this channel was read from: a sweep that ended on its deadline, a probe skipped for lack of time, or a read-through that ran out of it."""
    if channel == 'transcript': return (measure.last_mark(capture, 'readThrough') or {}).get('stopReason') == DEADLINE
    entry = (capture.get('observed') or {}).get(OBSERVED.get(channel)) or {}
    skipped = entry.get('asked') is False and OUT_OF_TIME in str(entry.get('why'))
    return skipped or DEADLINE in (entry.get('stop') or {}).values()
