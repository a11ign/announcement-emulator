"""`result.json` as Markdown: what differs first, then the limits, then the figures."""

NAMES = {0: 'nothing slower', 1: 'something slower', 2: 'a side failed', 3: 'inconclusive'}


def shown(value, unit):
    if value is None: return '-'
    if unit == 's': return f'{value * 1000:.2f} ms'
    return f'{value / 1024 ** 2:.1f} MB'


def listed(title, lines): return [f'## {title}', '', *(lines or ['None.']), '']


def limit_table(rows):
    head = ['| limit | case | stage | counted | from | to | ratio | at most | |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    return head + [f"| {row['kind']} | {row['case']} | {row['stage']} | {row['metric']} | {row['from']} | {row['to']} | {row['ratio']} | {row['limit']} | {'' if row['passed'] else '**passed the limit**'} |" for row in rows]


def figure_table(figures):
    head = ['| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    return head + [f"| {each['figure']} | {each['base']['count']}, {each['candidate']['count']} | {shown(each['base']['median'], each['unit'])} | {shown(each['base']['p95'], each['unit'])} | {shown(each['candidate']['median'], each['unit'])} "
                   f"| {shown(each['candidate']['p95'], each['unit'])} | {each['ratio']:.3f} | {each['interval'][0]:.3f} to {each['interval'][1]:.3f} | {each['verdict']} |" for each in figures]


def markdown(result):
    sides, machine = result['sides'], result['machine']
    lines = [f"# Foresay benchmark: {NAMES[result['exit']]}", '',
             f"Base `{sides['base']['commit']}` ({sides['base']['hash'][:12]}), candidate `{sides['candidate']['commit']}` ({sides['candidate']['hash'][:12]}).",
             f"{machine['processor']}, {machine['cores']} cores, {machine['memoryBytes'] / 1024 ** 3:.0f} GB, load at start {machine['load']}. Python {result['versions']['python']}, inputs recorded in Chromium {result['versions']['chromium']}.",
             f"Same predictions as the base: **{result['sameAsBase']}**. Agreement with NVDA: {result['agreementWithNvda']}.", '']
    if result.get('failure'): return '\n'.join([*lines, '## Failed', '', '```', result['failure'], '```', ''])
    lines += listed('Differences in what was predicted', [f'    {line}' for line in result['differences']])
    lines += listed('Could not be decided', [f'- {line}' for line in result['undecided']])
    if result['accepted']: lines += listed('Limits this change accepts', [f"- {each['file']}: {each['case']} {each['stage']} at most {each['limit']}: {each['reason']}" for each in result['accepted']])
    lines += listed('Counts', [*limit_table(result['limits']), '', 'Calls do not show the cost of one large C call (a `json.dumps`, a comparison of dictionaries): the nodes and bytes handled are counted beside them.'])
    if result['figures']:
        note = (f"Noise floor, from the base against itself: {result['noiseFloor']:.3f}. Memory: {result['memoryMethod']}, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. "
                'Cold is the first pass of a new process, warm a later one.')
        lines += listed('Times and memory', [note, '', *figure_table(result['figures'])])
    return '\n'.join(lines)
