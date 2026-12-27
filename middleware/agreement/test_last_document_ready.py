"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_last_document_ready.py'   (from the repository root)

A11-865: a capture that was recovered can hold the discarded attempt's marks before the last attempt's, so the last mark is the one read. The records are made up for the purpose."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import measure            # noqa: E402
import production_exam    # noqa: E402
import sweep_plans        # noqa: E402

ADDRESS = 'http://capture-host/page'


def record(*marks):
    return {'status': 200, 'capture': {'url': ADDRESS, 'structure': {}, 'diagnostics': list(marks)}}


def ready(title):
    return {'event': 'documentReady', 'title': title}


def census(links):
    return {'event': 'structureCensus', 'heading': 1, 'link': links}


class LastDocumentReady(unittest.TestCase):
    def titles(self, taken):
        return measure.fleet_channels(taken)['title'], production_exam.shown(taken)

    def test_two_marks_give_the_last_ones_title(self):
        self.assertEqual(self.titles(record(ready('Discarded'), ready('Kept'))), (['Kept'], (ADDRESS, 'Kept')))

    def test_one_mark_gives_its_own_title(self):
        self.assertEqual(self.titles(record(ready('Only'))), (['Only'], (ADDRESS, 'Only')))

    def test_no_mark_gives_no_title(self):
        self.assertEqual(self.titles(record()), ([], (ADDRESS, '')))


class LastStructureCensus(unittest.TestCase):
    def test_two_marks_give_the_last_ones_counts(self):
        self.assertEqual(measure.fleet_census(record(census(3), census(9))), {'heading': 1, 'link': 9})

    def test_no_mark_gives_no_census(self):
        self.assertIsNone(measure.fleet_census(record(ready('Only'))))


def plan(cap):
    return {'event': 'sweepStepPlan', 'fromCensus': True, 'caps': {'link': cap}}


def sweep(**fields):
    return {'event': 'sweep', 'type': 'link', 'prevStop': 'budget', **fields}


class LastStepPlan(unittest.TestCase):
    def test_two_attempts_give_the_last_ones_plan(self):
        taken = record(ready('Discarded'), sweep(forward='fromHere', head=True), plan(3), ready('Kept'), sweep(forward='fromTop'), plan(9))
        self.assertEqual(sweep_plans.step_plan(taken), {'caps': {'link': 9}, 'forward': {'link': 'fromTop'}})


if __name__ == '__main__':
    unittest.main()
