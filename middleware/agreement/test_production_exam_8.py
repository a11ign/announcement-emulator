"""A11-1031: the eighth production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_8.py'   (from the repository root)"""
import json, os, tempfile, unittest

import quiet_monitoring  # noqa: F401
import production_exam as pe
import round2_records as records
import test_production_exam_5 as five

RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', 'production-exam-8')
# third parties' speech, which this exam never commits (ADR 0047), though exam 7 did
SPEECH_FILES = {'fleet-records.tar.gz', 'misses.json', 'causes.txt'}


def loaded(address, *events, error=None):
    found = five.record(address)
    found['capture']['diagnostics'] = [{'event': event, **({'error': error} if error else {})} for event in events]
    return found


def folder(test, passes):
    """A records folder holding `passes`, {address: [the first pass's record, the second's]}."""
    holder = tempfile.TemporaryDirectory(); test.addCleanup(holder.cleanup)
    for address, found in passes.items():
        for name, record in zip(records.names_of(address), found):
            with open(os.path.join(holder.name, name), 'w', encoding='utf-8') as f: json.dump(record, f)
    return holder.name


class RegisteredEight(unittest.TestCase):
    def test_exam_8_freezes_60_pages_at_least_48_taken_in_turn_and_read_at_1920x1009(self):
        code = "import production_exam as pe, inspect; print(pe.MOST, pe.FEWEST_FROZEN, inspect.signature(pe.take_first_passing).parameters['interleave'].default, pe.WINDOW)"
        self.assertEqual(five.in_exam('production-exam-8', code), '60 48 True (1920, 1009)')

    def test_exam_8_takes_44_pages_and_every_earlier_exam_40(self):
        code = 'import production_exam as pe, inspect; print(pe.EXAM_PAGES, inspect.signature(pe.choose_exam).parameters["size"].default)'
        self.assertEqual(five.in_exam('production-exam-8', code), '44 44')
        for exam in ('production-exam', *(f'production-exam-{n}' for n in range(2, 8))):
            with self.subTest(exam): self.assertEqual(five.in_exam(exam, code), '40 40')


class ALoadThatDidNotEnd(unittest.TestCase):
    def test_either_pass_read_before_its_load_ended_puts_the_page_out(self):
        first, second, ended, silent = (f'http://capture-host:{port}/' for port in (19040, 19041, 19042, 19043))
        records_dir = folder(self, {
            first: [loaded(first, 'pageLoadTimedOut'), loaded(first, 'pageLoaded')],
            second: [loaded(second, 'pageLoaded'), loaded(second, 'walkStartReload', error='Page.loadEventFired timed out')],
            ended: [loaded(ended, 'pageLoaded'), loaded(ended, 'pageLoaded')],
            silent: [five.record(silent), five.record(silent)],
        })
        self.assertEqual(pe.lost_pages(records_dir, [first, second, ended, silent]), {first: pe.LOAD_DID_NOT_END, second: pe.LOAD_DID_NOT_END})

    def test_a_page_with_another_fault_keeps_that_reason(self):
        address = 'http://capture-host:19044/'
        records_dir = folder(self, {address: [loaded(address, 'pageLoadTimedOut'), {'status': 500, 'capture': {'error': 'timeout'}}]})
        self.assertEqual(pe.lost_pages(records_dir, [address]), {address: pe.NOT_CAPTURED})


class NothingAPageSaidIsCommitted(unittest.TestCase):
    def test_titles_quoting_reasons_and_the_servers_address_are_taken_out(self):
        found = {'sample': [{'address': 'http://capture-host:19040/', 'title': 'Secret', 'order': 3}], 'rejected': [
            {'why': 'the frozen gate: the title is \'Secret\', live \'Other secret\''},
            {'why': 'differ between boxes: (\'http://capture-host:19040/\', \'Secret\') and (\'x\', \'y\')'},
            {'why': 'the frozen gate: opened a dialog: alert \'Secret\' after 1 s'},
            {'why': 'a bot check: the title is "Secret"'},
            {'why': 'not opened: http://10.0.0.9:19040/ timed out'}]}
        self.assertEqual(pe.unquoted(found, '10.0.0.9'), {'sample': [{'address': 'http://capture-host:19040/', 'order': 3}], 'rejected': [
            {'why': 'the frozen gate: the title is not the live one'},
            {'why': 'differ between boxes: the address or the title'},
            {'why': 'the frozen gate: opened a dialog'},
            {'why': 'a bot check: its title'},
            {'why': 'not opened: http://capture-host:19040/ timed out'}]})

    def test_exam_8s_exam_pages_files_quote_no_title_and_exam_7s_still_do(self):
        address = 'http://capture-host:19040/'
        reserve = 'http://capture-host:19200/'
        others = [f'http://capture-host:{19100 + i}/' for i in range(43)]
        records_dir = folder(self, {address: [five.record(address, 'Secret'), five.record(address, 'Restore pages')], **{a: [five.record(a), five.record(a)] for a in (reserve, *others)}})
        frozen = os.path.join(records_dir, 'frozen.json')
        for exam, size, quoted in (('production-exam-8', 44, False), ('production-exam-7', 40, True)):
            with self.subTest(exam):
                sample = [*({'address': a, 'role': 'exam'} for a in others[:size - 1]), {'address': address, 'role': 'exam'}, {'address': reserve, 'role': 'reserve', 'title': 'Secret'}]
                with open(frozen, 'w', encoding='utf-8') as f: json.dump({'sample': sample}, f)
                out = os.path.join(records_dir, exam)
                five.in_exam(exam, f'import production_exam as pe; pe.main(["exam-pages", {frozen!r}, {records_dir!r}, {out!r}])')
                for name in ('substitutions.json', 'held-out-pages.json', 'frozen-pages.json'):
                    with open(os.path.join(out, name), encoding='utf-8') as f: self.assertEqual('Secret' in f.read(), quoted, name)

    def test_the_results_folder_holds_no_page_title(self):
        for folder_path, _, names in os.walk(RESULTS):
            for name in (n for n in names if n.endswith('.json')):
                with open(os.path.join(folder_path, name), encoding='utf-8') as f: self.assertNotRegex(f.read(), r'"title":\s*"', name)


class NoSpeechInTheRepository(unittest.TestCase):
    def test_the_results_folder_holds_no_records_archive_misses_or_causes(self):
        names = [name for _, _, found in os.walk(RESULTS) for name in found]
        self.assertIn('candidates.json', names)      # or the folder was not found, and nothing was looked at
        self.assertEqual(sorted(SPEECH_FILES.intersection(names)), [])


if __name__ == '__main__': unittest.main()
