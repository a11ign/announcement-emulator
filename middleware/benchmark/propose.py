"""Writes an optimization proposal from a comparison's `result.json` (A11-1202):

    python3 middleware/benchmark/propose.py <result.json> [--out <file.md>]

It names the costliest part, how to measure it again, the paired figures, the checks of words and counts, what is uncertain and how to undo a change; the change itself is left for the author. It writes a file or prints,
and opens, sends and publishes nothing."""
import argparse, json, shlex, sys

import judge, report

NOT_PROPOSABLE = 'there is nothing to propose from'


def parts_of(figures):
    """[(seconds of the base's median, case and form, part)], the costliest first."""
    found = []
    for each in figures:
        name, marked, part = each['figure'].partition(' part: ')
        if marked: found.append((each['base']['median'], name, part))
    return sorted(found, reverse=True)


def command_of(result):
    """The command that measures the same cases of the same two commits again."""
    sides, settings = result['sides'], result['settings']
    cases = [*settings['cases'], *settings['browserCases']]
    chosen = ' '.join(f'--case {shlex.quote(case)}' for case in dict.fromkeys(cases))
    half = f" --half {settings['half']}" if settings.get('half') else ''
    base, candidate = (sides[name]['commit'] for name in ('base', 'candidate'))
    # a candidate with changes that are in no commit is the checkout it was run in, which the command without a candidate measures
    measured = '' if candidate.endswith('+changes') else f' {candidate}'
    only = ' --only memory' if settings.get('only') else ''
    form = f" --form {settings['browserForm']}" if report.is_short(result) and settings['browserCases'] else ''
    minutes = f" --minutes {settings['minutes']:g}" if report.is_short(result) else ''
    suite = 'long' if settings['suite'] == 'quick' and not report.is_short(result) else settings['suite']      # a result from before A11-1231 calls the long form quick
    return f"python3 middleware/benchmark/compare.py {base.split('+')[0]}{measured} --{suite}{only}{half}{form}{minutes} --pairs {settings['pairs']} {chosen}"


def expensive(figures):
    found = parts_of(figures)
    if not found: return ['No part was measured: the comparison ran no browser case.']
    seconds, name, part = found[0]
    return [f'**{part}** in `{name}`: {seconds * 1000:.0f} ms a run (median of the base).', '', '| part | case and form | base median |', '| --- | --- | --- |',
            *(f'| {part} | {name} | {seconds * 1000:.0f} ms |' for seconds, name, part in found[:8])]


def uncertainty(result):
    if report.is_short(result):
        untold = [each for each in result['figures'] if each['verdict'] == judge.NO_DIFFERENCE]
        return ['Each figure is judged by its own pairs; the base was not run against itself.', f"{len(untold)} of {len(result['figures'])} figures show no difference that can be told.", *(f'- {line}' for line in result['undecided'])]
    unsettled = [each['figure'] for each in result['figures'] if each['verdict'] == 'inconclusive']
    return [f"Noise floor {result['noiseFloor']:.3f}: a time has to move by more than that to be called faster or slower.", f"{len(unsettled)} of {len(result['figures'])} figures are inconclusive.",
            *(f'- {line}' for line in [*result['undecided'], *result.get('varied', [])])]


def proposal(result):
    if result.get('failure') or not result.get('figures'): raise ValueError(f'{NOT_PROPOSABLE}: {result.get("failure") or "no times were measured (--counts-only)"}')
    sides = result['sides']
    lines = ['# Optimization proposal', '', f"Measured: `{sides['base']['commit']}` (base) against `{sides['candidate']['commit']}` (candidate). Machine: {result['machine']['processor']}, {result['machine']['cores']} cores.", '']
    lines += report.listed('The expensive operation', expensive(result['figures']))
    lines += report.listed('Reproduce', ['```bash', command_of(result), '```'])
    lines += report.listed('Proposed change', ['_To be written by the author: the change, and why it makes the operation above cheaper._'])
    lines += report.listed('Paired measurements', report.paired(result, [each for each in result['figures'] if each['judged']]))
    lines += report.listed('Quality checks', [f"Same predictions as the base: **{result['sameAsBase']}**. Agreement with NVDA: {result['agreementWithNvda']}. Being the same as the earlier prediction is no proof of what NVDA says.", '',
                                              *(f'- {line}' for line in result['differences']),
                                              *(f"- passed its limit: {row['case']} {row['stage']} {row['metric']} {row['ratio']}" for row in result['limits'] if not row['passed'])])
    lines += report.listed('Uncertainty', uncertainty(result))
    lines += report.listed('Rollback', ['The change is one pull request: revert its merge commit (`git revert -m 1 <merge>`) and release as any fix. Keep it off by default until a comparison shows it.'])
    return '\n'.join(lines)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('result'); ap.add_argument('--out')
    args = ap.parse_args(argv)
    try:
        with open(args.result, encoding='utf-8') as f: text = proposal(json.load(f))
    except (OSError, ValueError) as e:
        print(f'propose: {e}', file=sys.stderr)
        return 2
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f: f.write(text)
    else: print(text)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
