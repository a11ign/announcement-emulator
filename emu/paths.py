"""Where things are. CODE is this repository; DOWNLOADS holds what the repository does not (NVDA, Chromium and CLDR sources, the Chrome build,
the unpacked libraries and the Python virtualenv; see Reproduction in docs/announcement-emulator-spike.md). Set EMU_DOWNLOADS to relocate it.
Run as a script it prints DOWNLOADS, which is how setup.sh and the other scripts that are not Python ask for it."""
import os, pathlib, re
CODE = pathlib.Path(__file__).resolve().parent.parent


def default_downloads(pins=CODE / 'pins.env'):
    """The folder's name carries the pinned NVDA's revision, so that a new pin never meets a layout built for an older one (A11-1233). The runtime bundle holds no pins.env: it is its own downloads folder,
    and whoever starts it says so in EMU_DOWNLOADS."""
    pinned = re.search(r'^NVDA_REV=([0-9a-f]{8})', pins.read_text(encoding='utf-8'), re.M) if pins.is_file() else None
    return pathlib.Path.home() / 'spikes' / (f'announcement-emulator-nvda-{pinned[1]}' if pinned else 'announcement-emulator')


DOWNLOADS = pathlib.Path(os.environ.get('EMU_DOWNLOADS') or default_downloads())


def app_dir(downloads=DOWNLOADS):
    """NVDA's appDir: the overlay of its source whose locale/en/cldr.dic is the pinned one, which setup.sh builds as links so that the checkout stays unmodified. The runtime bundle has no second tree
    (A11-231): its nvda-src/source has the pinned names in place (NVDA's own checkout has no cldr.dic), and is the appDir. A layout with neither is not made to look like the bundle: the overlay's path is
    returned, and what NVDA reads from it fails where it is missing."""
    root = pathlib.Path(downloads)
    overlay, source = root / 'nvda-appdir', root / 'nvda-src' / 'source'
    return source if not overlay.is_dir() and (source / 'locale' / 'en' / 'cldr.dic').exists() else overlay


if __name__ == '__main__': print(DOWNLOADS)
