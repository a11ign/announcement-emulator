"""A11-1031: the eighth production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_8.py'   (from the repository root)"""
import json, os, tempfile, unittest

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


class NoSpeechInTheRepository(unittest.TestCase):
    def test_the_results_folder_holds_no_records_archive_misses_or_causes(self):
        names = [name for _, _, found in os.walk(RESULTS) for name in found]
        self.assertIn('candidates.json', names)      # or the folder was not found, and nothing was looked at
        self.assertEqual(sorted(SPEECH_FILES.intersection(names)), [])


if __name__ == '__main__': unittest.main()
