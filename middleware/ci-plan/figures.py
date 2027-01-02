#!/usr/bin/env python3
"""python3 middleware/ci-plan/figures.py <pull request number>...

What those pull requests cost in GitHub jobs from opening to merge (A11-1263), and what the merge queue found that a pull request's run had not: one line for each pull request and workflow, then the means.
A job counts where it got a runner, cancelled ones with the minutes they used. A pull request's runs are those of its branch made while it was open (a later step of a ticket uses the branch again) and those under
`refs/pull/<n>/head` (CodeQL), and its queue runs are those of the branches the queue made for it. It only reads, through `gh api`.
"""
import json, subprocess, sys
from collections import defaultdict
from datetime import datetime
from urllib.parse import quote

REPOSITORY = 'repos/a11ign/foresay'
QUEUE = 'gh-readonly-queue/main/pr-'


def gh(path):
    """Every page of `path`, as the list of its parsed answers."""
    printed = subprocess.run(['gh', 'api', '--paginate', '--slurp', path], capture_output=True, text=True, check=True).stdout
    return json.loads(printed)


def moment(text): return datetime.fromisoformat(text.replace('Z', '+00:00'))


def of_pull_request(run, pull):
    """Whether `run` was made for `pull`, an answer of `pulls/<n>`."""
    branch, number = run['head_branch'] or '', pull['number']
    if run['event'] == 'merge_group': return branch.startswith(f'{QUEUE}{number}-')
    if branch == f'refs/pull/{number}/head': return True
    until = pull['merged_at'] or pull['closed_at']
    return branch == pull['head']['ref'] and moment(pull['created_at']) <= moment(run['created_at']) and (until is None or moment(run['created_at']) <= moment(until))


def minutes(job): return (moment(job['completed_at']) - moment(job['started_at'])).total_seconds() / 60


def counted(runs, jobs_of):
    """{workflow: (jobs that got a runner, their minutes)} of `runs`; `jobs_of` gives a run's jobs of every attempt."""
    totals = defaultdict(lambda: (0, 0.0))
    for run in runs:
        for job in jobs_of(run):
            if not job.get('runner_id') or not job.get('completed_at'): continue
            count, spent = totals[run['name']]
            totals[run['name']] = (count + 1, spent + minutes(job))
    return dict(totals)


def checked_as(name):
    """The job `name` as it is compared between the two events: `python`'s shards are one check, as a pull request deals them over one and the queue over two."""
    return 'python' if name.startswith('python (') else name


def found_by_the_queue_alone(runs, jobs_of):
    """The names of the jobs that failed in a queue run of `ci` and in no run of it on the pull request."""
    failed = {'merge_group': set(), 'pull_request': set()}
    for run in runs:
        if run['name'] != 'ci' or run['event'] not in failed: continue
        failed[run['event']] |= {checked_as(job['name']) for job in jobs_of(run) if job['conclusion'] in ('failure', 'timed_out') and job['name'] != 'gate'}
    return sorted(failed['merge_group'] - failed['pull_request'])


def runs_where(question):
    """The runs that answer `question`. GitHub lists 1000 of one filtered question at most, so each is asked narrowly, and a list that reaches that many is said to be cut."""
    runs = [run for page in gh(f'{REPOSITORY}/actions/runs?per_page=100&{question}') for run in page['workflow_runs']]
    if len(runs) >= 1000: print(f'WARNING: GitHub cut the list of runs at 1000 for {question}: ask about later pull requests', file=sys.stderr)
    return runs


def runs_of(pull, queued):
    """The runs made for `pull`: those of its branch and of its ref, and of the queue's runs `queued` those of its branches."""
    asked = [run for branch in (pull['head']['ref'], f"refs/pull/{pull['number']}/head") for run in runs_where(f'branch={quote(branch, safe="")}')]
    return [run for run in asked + queued if of_pull_request(run, pull)]


def jobs_of_run(run):
    return [job for page in gh(f"{REPOSITORY}/actions/runs/{run['id']}/jobs?per_page=100&filter=all") for job in page['jobs']]


def main(numbers):
    pulls = [gh(f'{REPOSITORY}/pulls/{number}')[0] for number in numbers]
    queued = runs_where(f"event=merge_group&created=>={min(pull['created_at'] for pull in pulls)[:10]}")
    jobs, cached = 0, {}

    def jobs_of(run):
        if run['id'] not in cached: cached[run['id']] = jobs_of_run(run)
        return cached[run['id']]

    reports = [report(pull, runs_of(pull, queued), jobs_of) for pull in pulls]
    jobs, spent, queue_only = (sum(column) for column in zip(*reports))
    print(f'mean of {len(pulls)}: {jobs / len(pulls):.1f} jobs, {spent / len(pulls):.1f} job-minutes; the queue alone found something in {queue_only} of {len(pulls)}')


def report(pull, runs, jobs_of):
    """Prints the lines of one pull request, and gives back its jobs, its job-minutes and whether the queue alone found something."""
    totals = sorted(counted(runs, jobs_of).items())
    for name, (count, spent) in totals:
        print(f"#{pull['number']} {name}: {count} jobs, {spent:.1f} job-minutes")
    alone = found_by_the_queue_alone(runs, jobs_of)
    if alone: print(f"#{pull['number']} found by the queue alone: {', '.join(alone)}")
    return sum(count for _, (count, _) in totals), sum(spent for _, (_, spent) in totals), bool(alone)


if __name__ == '__main__': main(sys.argv[1:])
