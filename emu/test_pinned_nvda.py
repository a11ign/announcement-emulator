"""Whether a downloads folder holds the NVDA that pins.env pins (A11-1017), which every test that boots NVDA asks before it runs: the driver is written for that release, and an older one does not boot.
A test helper, named test_* so that middleware/bundle/build.sh leaves it out of the runtime bundle."""
import functools, pathlib, re, sys
from paths import CODE, DOWNLOADS


def pinned_version(pins=CODE / 'pins.env'):
    year, major, minor = re.search(r'^NVDA_TAG=release-(\d+)\.(\d+)(?:\.(\d+))?\b', pins.read_text(encoding='utf-8'), re.M).groups()
    return int(year), int(major), int(minor or 0)      # a release with minor 0 is tagged without it: release-2026.3


def source_version(source):
    """(year, major, minor) as NVDA's own buildVersion.py states them, or None where they cannot be read."""
    try: text = (source / 'buildVersion.py').read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError): return None
    found = [re.search(rf'^version_{part} *= *(\d+)', text, re.M) for part in ('year', 'major', 'minor')]
    return tuple(int(m[1]) for m in found) if all(found) else None


def dotted(version): return '.'.join(map(str, version))


def remedy(downloads):
    """setup.sh can move a checkout to the pin, and nothing else: a layout build.sh made (--full-dir, or an unpacked bundle) has no .git."""
    if (pathlib.Path(downloads) / 'nvda-src' / '.git').is_dir(): return f'`EMU_DOWNLOADS={downloads} ./setup.sh` brings it to the pin, or set EMU_DOWNLOADS to another folder.'
    return 'Build it again from this checkout, or set EMU_DOWNLOADS to another folder.'


@functools.cache      # one answer, and one line of why, to a process
def have_pinned_nvda(downloads=DOWNLOADS):
    source = pathlib.Path(downloads) / 'nvda-src' / 'source'
    if not source.is_dir(): return False
    found, wanted = source_version(source), pinned_version()
    if found == wanted: return True
    held = dotted(found) if found else 'of a version that cannot be read'
    print(f'{downloads} holds NVDA {held}, not the pinned {dotted(wanted)}: the tests that boot NVDA are skipped. '
          f'{remedy(downloads)}', file=sys.stderr)
    return False
