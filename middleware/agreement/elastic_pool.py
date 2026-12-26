"""A11-989: a pool of threads whose width follows the lease. Under `atomaut budget run --elastic` it asks `atomaut budget share` as it works and starts a task only while fewer than the number it last heard are
under way, so that cores come back as the tasks run out. With nothing to ask it keeps the width it was given. atomaut's docs/guide/elastic-commands.md has the pattern and its rules.

`run` hands back ({task: result}, what was asked). The clock, the wait, the sleep and the executor are handed in so that a test moves time by hand."""
import concurrent.futures, functools, os, shutil, subprocess, sys, time

BETWEEN_ASKS = 5        # seconds: the board looks at the host no more often
UNPROMPTED = 60         # seconds: while tasks wait to start, ask though none ended, so that a host that turned calm is noticed
ASK_TIMEOUT = 30


def board(environ=os.environ):
    """What asks the board how many may be under way, or None outside a lease of atomaut's: CI, a person's shell, the older agent-org."""
    if not (environ.get('ATOMAUT_BUDGET_JOBS') or environ.get('ATOMAUT_BUDGET_RUN')) or not shutil.which('atomaut', path=environ.get('PATH')): return None
    return share


def share(running, most, last):
    """The number `atomaut budget share` prints for `running` tasks under way and `most` it can use from now on; `last` where the ask fails, is slow or cannot be read. Where that is another number than `last`, or
    there is none, why is said on stderr."""
    command = ['atomaut', 'budget', 'share', f'--running={running}', f'--jobs={max(1, most)}']
    try:
        done = subprocess.run(command, capture_output=True, text=True, check=True, timeout=ASK_TIMEOUT)
        answer = max(1, int(done.stdout))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f'replay_pass: the board could not be asked, so {last} stays: {e}', file=sys.stderr, flush=True)
        return last
    if answer != last and done.stderr: print(done.stderr.strip(), file=sys.stderr, flush=True)
    return answer


def run(tasks, work, width, ask=None, afterwards=1, say=functools.partial(print, flush=True), clock=time.monotonic, wait=concurrent.futures.wait, sleep=time.sleep, executor=concurrent.futures.ThreadPoolExecutor):
    """`work(task)` for each of `tasks`, started in their order, `width` at a time until `ask(running, most, last)` says another number. It asks before the first start, after an end and, while tasks wait, every
    UNPROMPTED seconds, never twice within BETWEEN_ASKS: an ask that falls inside them is made late, not dropped. A task under way is never stopped. After the last one it asks for the `afterwards` jobs that the
    caller goes on to use. A task that fails raises here: nothing more is started, and those under way are waited for."""
    waiting, under_way, results = list(tasks), {}, {}
    log = {'width': width, 'asks': []}
    began = seen = clock()
    asked, due, busy = None, ask is not None, 0.0

    def hear(running, most):
        nonlocal asked, width
        asked = clock()
        answer = ask(running, most, width)
        log['asks'].append({'at': round(asked - began, 1), 'running': running, 'left': most, 'answer': answer})
        if answer != width: say(f"== {time.strftime('%H:%M:%S', time.gmtime())} {running} under way, {most} left: {answer} at a time")
        width = answer

    def until_next_ask():
        return None if asked is None else max(0.0, asked + BETWEEN_ASKS - clock())

    with executor(max_workers=max(1, len(waiting), width)) as pool:
        while waiting or under_way:
            if due and not until_next_ask():
                hear(len(under_way), len(under_way) + len(waiting)); due = False
            while waiting and len(under_way) < width:
                task = waiting.pop(0)
                under_way[pool.submit(work, task)] = task
            timeout = None
            if due: timeout = until_next_ask()
            elif ask and waiting: timeout = max(0.0, asked + UNPROMPTED - clock())
            done, _ = wait(list(under_way), timeout=timeout, return_when=concurrent.futures.FIRST_COMPLETED)
            now = clock(); busy += len(under_way) * (now - seen); seen = now
            for future in done: results[under_way.pop(future)] = future.result()
            if ask and (done or (waiting and now - asked >= UNPROMPTED)): due = True
    log['meanUnderWay'] = round(busy / (seen - began), 2) if seen > began else 0
    if ask:
        sleep(until_next_ask() or 0)
        hear(0, afterwards)
    return results, log
