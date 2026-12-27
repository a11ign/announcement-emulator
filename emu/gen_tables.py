"""Role/state tables for the stand-in, generated from the real sources (not from memory), and the proof that they are each Chromium build's (A11-1056):

    python3 emu/gen_tables.py add <chromium build>
    python3 emu/gen_tables.py remake <chromium build>

It downloads, from that build's tag, Chromium's ui/accessibility/platform/ax_platform_node_win.cc (MSAARole, ComputeIA2Role) and third_party/iaccessible2/ia2_api_all.idl (IA2_ROLE_*, IA2_STATE_* values), and
from NVDA's pinned commit (pins.env NVDA_REV) source/oleacc.py (ROLE_SYSTEM_*, STATE_SYSTEM_* values). It also reads ui/accessibility/ax_enums.mojom, whose role numbers middleware/runtime/roles.json names (gen_roles.py).
When the tables it generates are the ones in emu/tables.json, the Chromium functions the stand-in follows (PORTED) are those of the builds recorded there and each of the build's role numbers has the same name in roles.json, it records the
build under `builds`. Otherwise it writes nothing, prints what differs and exits 1.

`remake` is for a change of this generator or of NVDA_REV: it writes that build's tables over the file's and records that build alone, so every other one has to be added again.

middleware/bundle/test_build_tables.py fails on a build that is listed or read and is not recorded, was recorded with another NVDA_REV, or has a role number that roles.json names otherwise."""
import ast, base64, hashlib, json, pathlib, re, sys, urllib.request

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.append(str(REPO / 'middleware/runtime'))      # appended: a name there must not shadow one here
import gen_roles      # noqa: E402

ROLES = REPO / 'middleware/runtime/roles.json'
TABLES = REPO / 'emu/tables.json'
# MSAARole and ComputeIA2Role make the role tables; MSAAState and ComputeIA2State are not in the tables, and standin.py follows them by hand
PORTED = ('MSAARole', 'ComputeIA2Role', 'MSAAState', 'ComputeIA2State')
CHROMIUM_SOURCES = ('ui/accessibility/platform/ax_platform_node_win.cc', 'third_party/iaccessible2/ia2_api_all.idl', 'ui/accessibility/ax_enums.mojom')


def func_range(cc, name):
    """(first, last) line of `AXPlatformNodeWin::<name>()` in the lines `cc`."""
    start = next((i for i, l in enumerate(cc) if f'AXPlatformNodeWin::{name}()' in l and l.startswith('int')), None)
    if start is None: raise ValueError(f'ax_platform_node_win.cc has no AXPlatformNodeWin::{name}()')
    return start, next(i for i in range(start + 1, len(cc)) if cc[i] == '}')


def camel(k):  # kHeading -> heading (chrome.automation role string)
    return k[1].lower() + k[2:]


def parse(cc, name, assign_re):
    s, e = func_range(cc, name)
    table, pending = {}, []
    for l in cc[s:e]:
        m = re.search(r'case ax::mojom::Role::(k\w+):', l)
        if m: pending.append(m.group(1)); continue
        m = re.search(assign_re, l)
        if m:
            for p in pending: table[camel(p)] = m.group(1)
            pending = []; continue
        if l.strip() in ('break;', 'default:') or l.strip().startswith('return'): pending = []
    return table


def ia2_constants(idl):
    """({IA2Role member: value}, {IA2_STATE_*: value}); an enum member without '=' is the previous one plus 1."""
    idl = re.sub(r'/\*.*?\*/', '', idl, flags=re.S); idl = re.sub(r'//[^\n]*', '', idl)
    roles, cur = {}, -1
    for item in re.search(r'enum IA2Role\s*\{(.*?)\}', idl, flags=re.S).group(1).split(','):
        item = item.strip()
        if not item: continue
        if '=' in item:
            n, v = [x.strip() for x in item.split('=')]; cur = int(v, 0)
        else:
            n = item; cur += 1
        roles[n] = cur
    return roles, {n: int(v, 0) for n, v in re.findall(r'(IA2_STATE_\w+)\s*=\s*(0x[0-9a-fA-F]+|\d+)', idl)}


def oleacc_constants(source):
    """The ROLE_SYSTEM_* and STATE_SYSTEM_* of NVDA's oleacc.py: plain NAME = int lines."""
    ole = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, int):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id.startswith(('ROLE_SYSTEM_', 'STATE_SYSTEM_')): ole[t.id] = node.value.value
    return ole


def generate(cc, idl, oleacc):
    """The tables, from the three sources' text."""
    lines = cc.splitlines()
    ia2_role, ia2_state = ia2_constants(idl)
    return dict(msaa=parse(lines, 'MSAARole', r'return (ROLE_SYSTEM_\w+);'),
                ia2=parse(lines, 'ComputeIA2Role', r'(?:ia2_role = |return )(IA2_ROLE_\w+|ROLE_SYSTEM_\w+)'),
                ia2_role=ia2_role, ia2_state=ia2_state, ole=oleacc_constants(oleacc))


def serialized(doc):
    return json.dumps(doc, indent=1, sort_keys=True)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def tables_of(doc):
    """`doc`, the content of tables.json, without the record of its builds."""
    return {k: v for k, v in doc.items() if k != 'builds'}


def ported_hashes(cc):
    """{function: sha256 of its tokens}, so that comments and spacing are not differences."""
    lines, out = cc.splitlines(), {}
    for name in PORTED:
        start, end = func_range(lines, name)
        code = re.sub(r'/\*.*?\*/|//[^\n]*', ' ', '\n'.join(lines[start:end + 1]), flags=re.S)
        out[name] = sha(' '.join(re.findall(r'\w+|[^\w\s]', code)))
    return out


def table_differences(committed, generated):
    out = []
    for table in sorted({*committed, *generated}):
        was, now = committed.get(table, {}), generated.get(table, {})
        out += [f'table {table}: {key}: {was.get(key)} in tables.json, {now.get(key)} in this build' for key in sorted({*was, *now}) if was.get(key) != now.get(key)]
    return out


def nvda_rev():
    return re.search(r'^NVDA_REV=(\w+)', (REPO / 'pins.env').read_text(), re.M).group(1)


def roles_record(roles, last):
    """What is recorded of a build whose highest role number is `last`: that number, and the hash of `roles` (the content of roles.json) up to it. Chromium adds roles at the end, so a later build's role is in
    roles.json and in no earlier build."""
    return {'last': last, 'sha': sha(gen_roles.serialized({number: name for number, name in roles.items() if int(number) <= last}))}


def record(generated, ported, roles, rev):
    return {'tables': sha(serialized(generated)), 'ported': ported, 'roles': roles_record(roles, max(map(int, roles))), 'nvda': rev}


def role_differences(committed, build):
    last = max(map(int, build))
    compared = sorted({*build, *(number for number in committed if int(number) <= last)}, key=int)      # past the build's last role, roles.json may hold a later build's
    return [f'role {number}: {committed.get(number)} in roles.json, {build.get(number)} in this build' for number in compared if committed.get(number) != build.get(number)]


def remake(build, cc, idl, mojom, oleacc, rev, path=TABLES):
    """Writes `build`'s tables to `path`, with that build as the only one recorded."""
    generated = generate(cc, idl, oleacc)
    pathlib.Path(path).write_text(serialized({**generated, 'builds': {build: record(generated, ported_hashes(cc), gen_roles.roles_of(mojom), rev)}}))


def add(build, cc, idl, mojom, oleacc, rev, path=TABLES, roles_path=ROLES):
    """Records `build` in `path` and returns []; or, where its tables, a ported function or a role number differ, writes nothing and returns each difference."""
    doc = json.loads(pathlib.Path(path).read_text())
    builds, generated, ported = doc.get('builds', {}), generate(cc, idl, oleacc), ported_hashes(cc)
    differences = table_differences(tables_of(doc), generated)
    for name in PORTED:
        others = sorted(other for other, entry in builds.items() if other != build and entry['ported'].get(name) != ported[name])
        if others: differences.append(f'function AXPlatformNodeWin::{name}() differs from that of {", ".join(others)}')
    roles = gen_roles.roles_of(mojom)
    differences += role_differences(json.loads(pathlib.Path(roles_path).read_text()), roles)
    if differences: return differences
    builds[build] = record(generated, ported, roles, rev)
    pathlib.Path(path).write_text(serialized({**generated, 'builds': builds}))
    return []


def problems(doc, needed, rev, roles):
    """What is wrong with the record of builds in `doc` (the content of tables.json), given the builds `needed`, the pinned NVDA commit `rev` and `roles`, the content of roles.json: [] when every one has its proof."""
    builds = doc.get('builds', {})
    out = [f'Chromium {b} has no tables proven for it: run `python3 emu/gen_tables.py add {b}`' for b in sorted(set(needed) - set(builds))]
    current = sha(serialized(tables_of(doc)))
    out += [f'Chromium {b} was proven for other tables than tables.json holds (was it edited by hand?)' for b, e in sorted(builds.items()) if e['tables'] != current]
    out += [f'Chromium {b} was proven with another NVDA than pins.env NVDA_REV: run `python3 emu/gen_tables.py remake {b}`, then add the others' for b, e in sorted(builds.items()) if e.get('nvda') != rev]
    out += [f'Chromium {b} has other role numbers than roles.json holds: make roles.json from the newest build\'s enum (middleware/runtime/gen_roles.py), then `python3 emu/gen_tables.py add {b}`'
            for b, e in sorted(builds.items()) if 'roles' not in e or e['roles'] != roles_record(roles, e['roles']['last'])]
    for name in PORTED:
        hashes = {b: e['ported'].get(name, 'none') for b, e in sorted(builds.items())}
        if len(set(hashes.values())) > 1 or 'none' in hashes.values():
            out.append(f'the builds do not have one AXPlatformNodeWin::{name}(): ' + ', '.join(f'{b} {h[:8]}' for b, h in hashes.items()))
    return out


def download(url):
    with urllib.request.urlopen(url, timeout=60) as response: return response.read()


def sources(build, rev):
    """The text of the four sources of `build`: (ax_platform_node_win.cc, ia2_api_all.idl, ax_enums.mojom, oleacc.py)."""
    chromium = [base64.b64decode(download(f'https://chromium.googlesource.com/chromium/src/+/refs/tags/{build}/{p}?format=TEXT')).decode() for p in CHROMIUM_SOURCES]
    return (*chromium, download(f'https://raw.githubusercontent.com/nvaccess/nvda/{rev}/source/oleacc.py').decode('utf-8-sig'))


def main(argv):
    if len(argv) != 2 or argv[0] not in ('add', 'remake') or not re.fullmatch(r'\d+\.\d+\.\d+\.\d+', argv[1]):
        print('usage: python3 emu/gen_tables.py add|remake <chromium build, such as 160.0.8195.19>', file=sys.stderr)
        return 2
    command, build = argv
    rev = nvda_rev()
    if command == 'remake':
        remake(build, *sources(build, rev), rev)
        print(f'{TABLES.relative_to(REPO)} is made again from Chromium {build}, the only build it records: add the others')
        return 0
    differences = add(build, *sources(build, rev), rev)
    if differences:
        print(f'Chromium {build} is NOT added, and nothing was written:', *differences, sep='\n  ')
        return 1
    print(f'Chromium {build}: its tables are those of {TABLES.relative_to(REPO)}, and it is recorded there')
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
