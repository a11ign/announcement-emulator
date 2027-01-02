"""The figures of a pull request's jobs (figures.py, A11-1263)."""
import contextlib, io, unittest

import figures

PULL = {'number': 7, 'head': {'ref': 'topic'}, 'created_at': '2027-01-01T10:00:00Z', 'merged_at': '2027-01-01T12:00:00Z', 'closed_at': '2027-01-01T12:00:00Z'}


def run(event, branch, at='2027-01-01T11:00:00Z', name='ci', number=1): return {'id': number, 'event': event, 'head_branch': branch, 'created_at': at, 'name': name}


def job(name, conclusion='success', runner=5, seconds=90):
    return {'name': name, 'conclusion': conclusion, 'runner_id': runner, 'started_at': '2027-01-01T11:00:00Z', 'completed_at': f'2027-01-01T11:{seconds // 60:02}:{seconds % 60:02}Z'}


class Figures(unittest.TestCase):
    def test_a_run_belongs_by_its_queue_branch_its_ref_or_its_branch_while_open(self):
        for made in (run('merge_group', 'gh-readonly-queue/main/pr-7-abc'), run('dynamic', 'refs/pull/7/head'), run('pull_request', 'topic')):
            self.assertTrue(figures.of_pull_request(made, PULL), made)
        for made in (run('merge_group', 'gh-readonly-queue/main/pr-70-abc'), run('pull_request', 'topic', '2027-01-01T09:00:00Z'), run('pull_request', 'topic', '2027-01-01T13:00:00Z'), run('push', 'main')):
            self.assertFalse(figures.of_pull_request(made, PULL), made)

    def test_its_runs_are_asked_for_by_its_branch_and_its_ref_and_the_queue_runs_are_picked_from_what_is_given(self):
        asked = []
        real, figures.runs_where = figures.runs_where, lambda question: asked.append(question) or [run('pull_request', 'topic')] * question.endswith('topic')
        self.addCleanup(setattr, figures, 'runs_where', real)
        queued = [run('merge_group', 'gh-readonly-queue/main/pr-7-abc'), run('merge_group', 'gh-readonly-queue/main/pr-8-abc')]
        self.assertEqual(figures.runs_of(PULL, queued), [run('pull_request', 'topic'), queued[0]])
        self.assertEqual(asked, ['branch=topic', 'branch=refs%2Fpull%2F7%2Fhead'])

    def test_runs_jobs_and_pull_requests_are_asked_of_the_repository_under_its_name(self):
        asked = []
        real, figures.gh = figures.gh, lambda path: asked.append(path) or [{**PULL, 'workflow_runs': [], 'jobs': []}]
        self.addCleanup(setattr, figures, 'gh', real)
        with contextlib.redirect_stdout(io.StringIO()): figures.main(['7'])
        figures.jobs_of_run(run('pull_request', 'topic'))
        self.assertEqual({path.rsplit('/actions', 1)[0].rsplit('/pulls', 1)[0] for path in asked}, {'repos/a11ign/foresay'})
        self.assertTrue(any('/pulls/7' in path for path in asked) and any('/jobs' in path for path in asked))

    def test_a_pull_request_still_open_has_no_end(self):
        open_one = {**PULL, 'merged_at': None, 'closed_at': None}
        self.assertTrue(figures.of_pull_request(run('pull_request', 'topic', '2027-01-02T00:00:00Z'), open_one))

    def test_only_a_job_that_got_a_runner_counts_and_a_cancelled_one_counts_with_its_minutes(self):
        jobs = [job('a'), job('b', 'cancelled', seconds=30), job('skipped', 'skipped', runner=0)]
        self.assertEqual(figures.counted([run('pull_request', 'topic')], lambda _: jobs), {'ci': (2, 2.0)})

    def test_the_queue_alone_found_what_no_pull_request_run_failed_on(self):
        runs = [run('pull_request', 'topic', number=1), run('merge_group', 'q', number=2)]
        jobs = {1: [job('python', 'failure')], 2: [job('python', 'failure'), job('runtime-browser (1)', 'failure'), job('gate', 'failure')]}
        self.assertEqual(figures.found_by_the_queue_alone(runs, lambda made: jobs[made['id']]), ['runtime-browser (1)'])

    def test_a_failure_in_either_shard_of_python_is_the_one_the_pull_request_found(self):
        runs = [run('pull_request', 'topic', number=1), run('merge_group', 'q', number=2)]
        jobs = {1: [job('python (1)', 'failure')], 2: [job('python (2)', 'failure')]}
        self.assertEqual(figures.found_by_the_queue_alone(runs, lambda made: jobs[made['id']]), [])


if __name__ == '__main__': unittest.main()
