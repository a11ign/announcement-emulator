"""Foresay run on the fixtures of a set: one DevTools read of each page in each build (`fixtures.py`), with no browser and no Windows (A11-1298). It needs the emulator's virtualenv and NVDA's source."""
import gzip, json, os, pathlib, subprocess, sys

from rule_pages import make

HERE = pathlib.Path(__file__).resolve().parent
RUNTIME = HERE.parents[1] / 'runtime'
sys.path += [str(RUNTIME), str(HERE.parents[2] / 'emu')]
import axtree
from paths import DOWNLOADS

PYTHON = next((path for path in (DOWNLOADS / 'q2' / 'venv' / 'bin' / 'python', DOWNLOADS / 'python' / 'bin' / 'python3') if path.exists()), None)


def tree(path):
    with gzip.open(path, 'rt') as f: return dict(axtree.Converter().convert(json.load(f)), t=0, sel=None, page=1)


def said(family, build):
    """{page: {links, formFields, graphics, ..., lines, tab}} of the family's fixtures of one build, as `said.py` gives them."""
    pages = [entry['page'] for entry in json.loads((HERE / 'pages' / family / make.MANIFEST).read_text())['pages']]
    trees = [tree(HERE / 'fixtures' / family / build / f'{page}.json.gz') for page in pages]
    out = subprocess.run([str(PYTHON), '-I', str(HERE / 'said.py'), str(RUNTIME)], input=json.dumps(trees), capture_output=True, text=True, timeout=900, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
    if out.returncode: raise RuntimeError(out.stderr[-2000:])
    return dict(zip(pages, json.loads(out.stdout.splitlines()[-1])))
