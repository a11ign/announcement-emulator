"""python3 -m unittest discover -s middleware/bundle -t middleware/bundle   (from the repository root)

Every Chromium build that is listed or read has its tables proven (A11-1056): emu/tables.json records it (`python3 emu/gen_tables.py add <build>`). No network: `add` is run on small made-up sources."""
import contextlib, io, json, pathlib, re, sys, tempfile, unittest
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.append(str(REPO / 'emu'))
import gen_tables as gt      # noqa: E402

LISTED = REPO / 'middleware/supported-versions.json'
READERS = ('dev_loop.sh', 'frozen_pages.sh', 'production_exam.sh')


def default_builds(script):
    """The builds `script` reads unless it is told others."""
    found = re.search(r'^BUILDS="\$\{DEV_LOOP_BUILDS:-([^}]+)\}"', script, re.M)
    if not found: raise ValueError('no default BUILDS')
    return [spec.split('=')[0] for spec in found.group(1).split()]


def needed_builds():
    listed = [b['chromium'] for b in json.loads(LISTED.read_text())['builds']]
    pinned = re.search(r'^CHROME=([\d.]+)', (REPO / 'pins.env').read_text(), re.M).group(1)      # build.sh's full layout holds its sources
    return listed + [pinned] + [b for name in READERS for b in default_builds((REPO / 'middleware/agreement' / name).read_text())]


class TheRecord(unittest.TestCase):
    def test_every_listed_and_read_build_has_its_tables_proven(self):
        self.assertEqual(gt.problems(json.loads(gt.TABLES.read_text()), needed_builds(), gt.nvda_rev(), json.loads(gt.ROLES.read_text())), [])

    def test_the_file_is_as_the_command_writes_it(self):
        self.assertEqual(gt.TABLES.read_text(), gt.serialized(json.loads(gt.TABLES.read_text())))

    def test_the_builds_needed_are_those_of_the_list_and_of_each_reading_script(self):
        self.assertEqual(default_builds('x\nBUILDS="${DEV_LOOP_BUILDS:-1.0.0.1=1.2 2.0.0.1=1.3}"\n'), ['1.0.0.1', '2.0.0.1'])
        with self.assertRaises(ValueError): default_builds('BUILDS="1.0.0.1=1.2"\n')
        self.assertLessEqual({b['chromium'] for b in json.loads(LISTED.read_text())['builds']}, set(needed_builds()))
        self.assertIn(re.search(r'^CHROME=(\S+)', (REPO / 'pins.env').read_text(), re.M).group(1), needed_builds())


CC = """void AXPlatformNodeWin::Caller() {
  Use(AXPlatformNodeWin::MSAARole());
}
int AXPlatformNodeWin::MSAARole() {
  switch (GetRole()) {
    case ax::mojom::Role::kNone:
      break;
    case ax::mojom::Role::kButton:
      return ROLE_SYSTEM_PUSHBUTTON;
    case ax::mojom::Role::kCheckBox:
    case ax::mojom::Role::kSwitch:
      return ROLE_SYSTEM_CHECKBUTTON;
  }
}
int32_t AXPlatformNodeWin::ComputeIA2Role() {
  switch (GetRole()) {
    case ax::mojom::Role::kHeading:
      ia2_role = IA2_ROLE_HEADING;
      break;
  }
}
int32_t AXPlatformNodeWin::ComputeIA2State() {
  return IA2_STATE_EDITABLE;  // why
}
int AXPlatformNodeWin::MSAAState() const {
  return 0;
}
"""
IDL = """enum IA2Role { IA2_ROLE_UNKNOWN = 0, IA2_ROLE_CANVAS, /* c */ IA2_ROLE_HEADING = 0x40 };
const long IA2_STATE_EDITABLE = 0x8;
"""
OLEACC = 'ROLE_SYSTEM_PUSHBUTTON = 43\nSTATE_SYSTEM_CHECKED = 0x10\nOTHER = 1\n'
MOJOM = """enum Other {
  kNot = 9,
};
enum Role {
  kNone = 0,
  // kCommented = 7,
  [Default]kUnknown = 1,  /* a note, with a comma */
  [MinVersion=4] kSectionWithoutName = 2,
};
"""
ROLES = {'0': 'none', '1': 'unknown', '2': 'sectionWithoutName'}
OLD, NEW = '1.0.0.1', '2.0.0.1'
REV = 'abc'


class Add(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name) / 'tables.json'
        self.path.write_text(gt.serialized(gt.generate(CC, IDL, OLEACC)))
        self.roles = self.path.with_name('roles.json'); self.roles.write_text(json.dumps(ROLES))
        self.assertEqual(self.add(OLD), [])

    def add(self, build, cc=CC, idl=IDL, oleacc=OLEACC, mojom=MOJOM):
        return gt.add(build, cc, idl, mojom, oleacc, REV, self.path, self.roles)

    def doc(self): return json.loads(self.path.read_text())

    def refused(self, cc=CC, idl=IDL, mojom=MOJOM):
        before = self.path.read_text()
        differences = self.add(NEW, cc, idl, mojom=mojom)
        self.assertEqual(self.path.read_text(), before)
        return differences

    def test_the_tables_are_read_from_the_three_sources(self):
        t = gt.generate(CC, IDL, OLEACC)
        self.assertEqual(t['msaa'], {'button': 'ROLE_SYSTEM_PUSHBUTTON', 'checkBox': 'ROLE_SYSTEM_CHECKBUTTON', 'switch': 'ROLE_SYSTEM_CHECKBUTTON'})
        self.assertEqual(t['ia2'], {'heading': 'IA2_ROLE_HEADING'})
        self.assertEqual(t['ia2_role'], {'IA2_ROLE_UNKNOWN': 0, 'IA2_ROLE_CANVAS': 1, 'IA2_ROLE_HEADING': 64})
        self.assertEqual((t['ia2_state'], t['ole']), ({'IA2_STATE_EDITABLE': 8}, {'ROLE_SYSTEM_PUSHBUTTON': 43, 'STATE_SYSTEM_CHECKED': 16}))

    def test_a_build_with_equal_sources_is_recorded_beside_the_tables(self):
        self.assertEqual(self.add(NEW), [])
        self.assertEqual(sorted(self.doc()['builds']), [OLD, NEW])
        self.assertEqual(gt.tables_of(self.doc()), gt.generate(CC, IDL, OLEACC))
        self.assertEqual(sorted(self.doc()['builds'][NEW]['ported']), sorted(gt.PORTED))
        self.assertEqual(gt.problems(self.doc(), [OLD, NEW], REV, ROLES), [])

    def test_comments_and_spacing_are_not_differences(self):
        self.assertEqual(self.add(NEW, CC.replace('  return IA2_STATE_EDITABLE;  // why', '  /* another\n     reason */\n  return\n      IA2_STATE_EDITABLE ;')), [])

    def test_a_changed_role_writes_nothing_and_is_named(self):
        differences = self.refused(CC.replace('return ROLE_SYSTEM_PUSHBUTTON;', 'return ROLE_SYSTEM_LINK;'))
        self.assertIn('table msaa: button: ROLE_SYSTEM_PUSHBUTTON in tables.json, ROLE_SYSTEM_LINK in this build', differences)
        self.assertIn(f'function AXPlatformNodeWin::MSAARole() differs from that of {OLD}', differences)

    def test_a_changed_state_function_writes_nothing_though_the_tables_are_equal(self):
        self.assertEqual(self.refused(CC.replace('return 0;', 'return STATE_SYSTEM_BUSY;')), [f'function AXPlatformNodeWin::MSAAState() differs from that of {OLD}'])

    def test_a_changed_constant_writes_nothing(self):
        self.assertEqual(self.refused(CC, IDL.replace('0x40', '0x41')), ['table ia2_role: IA2_ROLE_HEADING: 64 in tables.json, 65 in this build'])

    def test_a_changed_or_added_role_number_writes_nothing_and_is_named(self):
        changed = MOJOM.replace('kSectionWithoutName = 2,', 'kRenamed = 2,\n  [MinVersion=5] kNew = 10,')
        self.assertEqual(self.refused(mojom=changed), ['role 2: sectionWithoutName in roles.json, renamed in this build', 'role 10: None in roles.json, new in this build'])

    def test_a_later_build_that_adds_a_role_is_added_once_roles_json_names_it_and_the_earlier_one_still_is(self):
        later = MOJOM.replace('kSectionWithoutName = 2,', 'kSectionWithoutName = 2,\n  kNew = 3,')
        self.roles.write_text(json.dumps({**ROLES, '3': 'new'}))
        self.assertEqual((self.add(NEW, mojom=later), self.add(OLD)), ([], []))
        self.assertEqual(gt.problems(self.doc(), [OLD, NEW], REV, {**ROLES, '3': 'new'}), [])

    def test_a_number_two_roles_have_is_an_error(self):
        with self.assertRaisesRegex(ValueError, 'one number'): self.add(NEW, mojom=MOJOM.replace('kNone = 0,', 'kNone = 0,\n  kOther = 0,'))

    def test_a_role_line_that_is_not_read_is_an_error_and_not_a_gap(self):
        with self.assertRaisesRegex(ValueError, 'kImplicit'): self.add(NEW, mojom=MOJOM.replace('kNone = 0,', 'kNone = 0,\n  kImplicit,'))
        with self.assertRaisesRegex(ValueError, 'no Role enum'): self.add(NEW, mojom='enum Other {\n};\n')

    def test_a_build_recorded_again_is_not_compared_with_itself(self):
        self.assertEqual(self.add(OLD, CC.replace('return 0;', 'return 1;')), [])

    def test_remake_writes_the_new_tables_and_leaves_every_other_build_to_be_added_again(self):
        self.assertEqual(self.add(NEW), [])
        gt.remake(NEW, CC, IDL, MOJOM, OLEACC.replace('43', '44'), 'def', self.path)
        self.assertEqual(self.doc()['ole']['ROLE_SYSTEM_PUSHBUTTON'], 44)
        self.assertEqual(list(self.doc()['builds']), [NEW])
        self.assertEqual(gt.problems(self.doc(), [NEW], 'def', ROLES), [])

    def test_a_source_without_a_ported_function_is_an_error(self):
        with self.assertRaisesRegex(ValueError, 'MSAAState'): self.add(NEW, CC.replace('MSAAState', 'Renamed'))


class CommandLine(unittest.TestCase):
    """`main`, with the download and the two writers stood in for."""
    def run_main(self, *argv, differences=()):
        with mock.patch.object(gt, 'sources', return_value=('cc', 'idl', 'mojom', 'ole')), mock.patch.object(gt, 'add', return_value=list(differences)) as add, mock.patch.object(gt, 'remake') as remake:
            said = io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said): code = gt.main(list(argv))
        return code, said.getvalue(), add.call_args, remake.call_args

    def test_add_exits_0_and_1_with_each_difference(self):
        code, _, add, remake = self.run_main('add', NEW)
        self.assertEqual((code, add.args[:4], remake), (0, (NEW, 'cc', 'idl', 'mojom'), None))
        code, said, _, _ = self.run_main('add', NEW, differences=['table msaa: x', 'function y'])
        self.assertEqual(code, 1)
        self.assertIn('nothing was written:\n  table msaa: x\n  function y', said)

    def test_remake_writes_and_does_not_add(self):
        code, _, add, remake = self.run_main('remake', NEW)
        self.assertEqual((code, add, remake.args[:4]), (0, None, (NEW, 'cc', 'idl', 'mojom')))

    def test_another_command_or_a_tag_that_is_no_build_is_usage(self):
        for argv in (['make', NEW], ['add', 'main'], ['add'], []):
            code, said, add, remake = self.run_main(*argv)
            self.assertEqual((code, add, remake), (2, None, None), argv)
            self.assertIn('usage', said)


class Problems(unittest.TestCase):
    def record(self):
        doc = {'msaa': {'button': 'x'}}
        entry = {'tables': gt.sha(gt.serialized(doc)), 'ported': {name: 'a' for name in gt.PORTED}, 'roles': gt.roles_record(ROLES, 2), 'nvda': REV}
        return {**doc, 'builds': {OLD: entry, NEW: json.loads(json.dumps(entry))}}

    def test_a_whole_record_has_none(self):
        self.assertEqual(gt.problems(self.record(), [OLD, NEW], REV, ROLES), [])

    def test_a_build_without_an_entry_is_named_with_the_command(self):
        self.assertEqual(gt.problems(self.record(), [OLD, '3.0.0.1'], REV, ROLES), ['Chromium 3.0.0.1 has no tables proven for it: run `python3 emu/gen_tables.py add 3.0.0.1`'])

    def test_tables_edited_by_hand_are_no_longer_proven(self):
        found = gt.problems({**self.record(), 'msaa': {'button': 'y'}}, [OLD], REV, ROLES)
        self.assertEqual([p.split(' was proven')[0] for p in found], [f'Chromium {OLD}', f'Chromium {NEW}'])

    def test_a_roles_file_that_is_not_the_builds_is_named(self):
        for roles in ({**ROLES, '2': 'renamed'}, {'0': 'none'}, {'1': 'unknown', '2': 'sectionWithoutName'}):
            self.assertEqual([p.split(':')[0] for p in gt.problems(self.record(), [], REV, roles)], [f'Chromium {b} has other role numbers than roles.json holds' for b in (OLD, NEW)])

    def test_a_later_builds_role_in_roles_json_leaves_the_earlier_builds_proven(self):
        self.assertEqual(gt.problems(self.record(), [OLD, NEW], REV, {**ROLES, '3': 'later'}), [])

    def test_a_build_proven_before_the_roles_were_held_is_named(self):
        doc = self.record(); del doc['builds'][OLD]['roles']
        self.assertEqual([p.split(' has other')[0] for p in gt.problems(doc, [], REV, ROLES)], [f'Chromium {OLD}'])

    def test_a_build_proven_with_another_nvda_is_named(self):
        self.assertEqual([p.split(':')[0] for p in gt.problems(self.record(), [], 'def', ROLES)], [f'Chromium {b} was proven with another NVDA than pins.env NVDA_REV' for b in (OLD, NEW)])

    def test_two_builds_with_different_functions_are_named(self):
        doc = self.record(); doc['builds'][NEW]['ported']['MSAAState'] = 'b'
        self.assertEqual(gt.problems(doc, [], REV, ROLES), [f'the builds do not have one AXPlatformNodeWin::MSAAState(): {OLD} a, {NEW} b'])

    def test_an_entry_that_lacks_a_function_is_named(self):
        doc = self.record()
        for entry in doc['builds'].values(): del entry['ported']['MSAARole']
        self.assertEqual(len(gt.problems(doc, [], REV, ROLES)), 1)


if __name__ == '__main__': unittest.main()
