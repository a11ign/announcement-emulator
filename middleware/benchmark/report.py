"""`result.json` as Markdown: what differs first, then the limits, then the figures."""
import judge

NAMES = {0: 'nothing slower', 1: 'something slower', 2: 'a side failed', 3: 'inconclusive'}
SHORT_NAMES = {0: 'nothing worse', 1: 'something worse', 2: 'a side failed', 3: 'inconclusive'}


def is_short(result): return bool(result.get('settings', {}).get('short'))


def name_of(result): return (SHORT_NAMES if is_short(result) else NAMES)[result['exit']]


def shown(value, unit):
    if value is None: return '-'
    if unit == 'bytes' and value < 1024 ** 2: return f'{value:.0f} B'
    if unit == 'count': return f'{value:g}'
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


def short_table(figures):
    head = ['| figure | pairs | base | candidate | ratio | lowest to highest | verdict |', '| --- | --- | --- | --- | --- | --- | --- |']
    def verdict(each):
        if not each['judged']: return f"{each['verdict']} (under 5 ms: not judged)"
        return f"{each['verdict']} (moves with the load)" if each['kind'] == 'wall' else each['verdict']
    return head + [f"| {each['figure']} | {len(each['pairs'])} | {shown(each['values'][0], each['unit'])} | {shown(each['values'][1], each['unit'])} | {each['ratio']:.3f} | {each['spread'][0]:.3f} to {each['spread'][1]:.3f} "
                   f"| {verdict(each)} |" for each in figures]


def paired(result, figures): return (short_table if is_short(result) else figure_table)(figures)


def head_of(result):
    sides, machine = result['sides'], result['machine']
    return [f"Base `{sides['base']['commit']}` ({sides['base']['hash'][:12]}), candidate `{sides['candidate']['commit']}` ({sides['candidate']['hash'][:12]}).",
            f"{machine['processor']}, {machine['cores']} cores, {machine['memoryBytes'] / 1024 ** 3:.0f} GB, load at start {machine['load']}. Python {result['versions']['python']}, inputs recorded in Chromium {result['versions']['chromium']}.",
            f"Same predictions as the base: **{result['sameAsBase']}**. Agreement with NVDA: {result['agreementWithNvda']}.", '']


def words_and_nodes(result):
    lines = listed('Differences in what was predicted', [f'    {line}' for line in result.get('differences', [])])
    if result.get('varied'): lines += listed('Live predictions that vary between runs of the base', [f'- {line}' for line in result['varied']])
    if result.get('nodes'): lines += listed('Accessibility nodes, as counted', [f'- {case}: {count}' for case, count in result['nodes'].items()])
    return lines


def counts_section(result):
    accepted = listed('Limits this change accepts', [f"- {each['file']}: {each['case']} {each['stage']} at most {each['limit']}: {each['reason']}" for each in result['accepted']]) if result['accepted'] else []
    return accepted + listed('Counts', [*limit_table(result['limits']), '', 'Calls do not show the cost of one large C call (a `json.dumps`, a comparison of dictionaries): the nodes and bytes handled are counted beside them.'])


def told_words(result):
    """In words: which form ran, and what size of change it could not tell, so that "no difference" is never read as "the same"."""
    figures = result.get('figures', [])
    only = ', peak memory alone' if result['settings'].get('only') else ''
    ways = sorted({'one after the other' if each['alternated'] else 'side by side' for each in figures if each['kind'] == judge.PROCESSOR})
    halves = f", the halves of each pair {' and '.join(ways)}" if ways else ''
    unseen = []
    for kind, words in ((judge.PROCESSOR, 'processor time'), (judge.MEMORY, 'peak memory')):
        found = [each for each in figures if each['kind'] == kind]
        if not found: continue
        # one pair of memory is told only past the Owner's 5%
        bars = sorted({max(each['least'], judge.ONE_PAIR_OF_MEMORY) if kind == judge.MEMORY and len(each['pairs']) < judge.LEAST_PAIRS else each['least'] for each in found})
        unseen.append(f"of {words} under {' or '.join(f'{bar:.0%}' for bar in bars)}")
    not_told = f"A change {', or '.join(unseen)}{',' if len(unseen) > 1 else ''} was not told" if unseen else 'No processor time or memory was measured'
    return f'This was the short form{only}{halves}. {not_told}: "no difference that can be told" does not mean "the same".'


def short_markdown(result):
    settings = result['settings']
    lines = [f"# Foresay comparison, short form: {name_of(result)}", '', *head_of(result)]
    if result.get('failure'): lines += ['## Failed', '', '```', result['failure'], '```', '']
    lines += [told_words(result), '', f"It took {result.get('seconds', 0)} s of {settings['minutes'] * 60:.0f}. Each figure is judged by its own pairs: better or worse where every pair is past the figure's least difference, else no difference that can be told. "
              f"A wall time moves with the load of the host. The base is not run against itself. For that, and for the heavy cases, use `--long` or `--full`. Memory: {result['memoryMethod']}, every 50 ms.", '']
    if 'figures' not in result: return '\n'.join(lines)
    lines += listed('Not measured', [f'- {line}' for line in result['notMeasured']])
    lines += listed('Could not be compared', [f'- {line}' for line in result['incomparable']])
    if result['hung']: lines += listed('Did not finish', [f'- {line}' for line in result['hung']])
    lines += listed('Figures', short_table(result['figures']))
    lines += words_and_nodes(result)
    if result['raised']: lines += listed('Least differences raised by runs of one code against itself', [f'- {name}: {why}' for name, why in result['raised'].items()])
    if result['kept']: lines += listed('Kept from an earlier call (`--fresh` measures it again)', [f'- {line}' for line in result['kept']])
    return '\n'.join(lines + counts_section(result))


LARGE = ('nodes-', 'large-then-small', 'mixed-2000')
TARGETS = (('50% lower p95 latency on large pages', lambda name: name.startswith(LARGE) and 'event to prediction, p95' in name, 0.5),
           ('30% lower peak memory of the process tree', lambda name: 'peak memory of the process tree' in name, 0.7),
           ('50% lower end-of-suite drain', lambda name: 'last test to finished reports' in name or 'end of run in the reporter' in name, 0.5))


def target(words, of_it, share, figures):
    """One of the assignment's three targets, as met, missed or not affected. It is no limit: a miss holds no merge."""
    found = [each for each in figures if of_it(each['figure'])]
    if not found: return f'- {words}: not measured'
    met = [each for each in found if each['ratio'] <= share and each['verdict'] == 'faster']
    changed = [each for each in found if each['verdict'] in ('faster', 'slower')]
    state = 'met' if len(met) == len(found) else 'missed' if changed else 'not affected'
    return f"- {words}: {state} ({len(met)} of {len(found)} figures met it; ratios {min(each['ratio'] for each in found):.3f} to {max(each['ratio'] for each in found):.3f})"


def markdown(result):
    if is_short(result): return short_markdown(result)
    lines = [f"# Foresay benchmark: {NAMES[result['exit']]}", '', *head_of(result)]
    if result.get('failure'): return '\n'.join([*lines, '## Failed', '', '```', result['failure'], '```', ''])
    lines += listed('Differences in what was predicted', [f'    {line}' for line in result['differences']])
    lines += listed('Could not be decided', [f'- {line}' for line in result['undecided']])
    if result.get('varied'): lines += listed('Live predictions that vary between runs of the base', [f'- {line}' for line in result['varied']])
    if result.get('nodes'): lines += listed('Accessibility nodes, as counted', [f'- {case}: {count}' for case, count in result['nodes'].items()])
    if result.get('pairsRun'): lines += listed('Pairs run', [f'- {case}: {count}' for case, count in result['pairsRun'].items()])
    lines += counts_section(result)
    if result['figures']:
        note = (f"Noise floor, from the base against itself: {result['noiseFloor']:.3f}. Memory: {result['memoryMethod']}, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. "
                'Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. '
                'Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright\'s main process and those.')
        lines += listed('The targets, which are not limits', [target(*each, result['figures']) for each in TARGETS])
        lines += listed('Times and memory', [note, '', *figure_table(result['figures'])])
    return '\n'.join(lines)
