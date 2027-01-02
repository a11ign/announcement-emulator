"""`python3 -m first_difference <capture or job folder> <pass dir> [--port P] [--unit CHANNEL N] [--build B] [--json FILE]`: the earliest place where Foresay and NVDA part, for each miss. It ends with 0 where every place is equal or the pages have no miss, 1 where a difference is confirmed or probable,
2 for wrong arguments or a file that cannot be read, and 3 where the comparison is incomplete.

Run with the bundle's Python and NVDA, as `box_tree` is."""
import argparse, dataclasses, json, os, sys, traceback

from box_tree import __main__ as box_command

from first_difference import places, sides, walk


def units_of(table, port):
    try:
        with open(table, encoding='utf-8') as f: return [row for row in map(json.loads, f) if row['port'] == port and row['reading'] == 'devtools-linux']
    except (OSError, ValueError, KeyError) as e: raise sides.Refused(f'the table of units cannot be read ({table}): {e!r}') from None


def chosen(args, found, table):
    """(port, the capture, the pass's units of the build, the unit) of each unit asked for."""
    ports = [args.port] if args.port else sorted(found)
    held = any_unit = False
    for port in ports:
        if port not in found: raise sides.Refused(f'no capture of page {port}')
        rows = units_of(table, port)
        if not rows:
            if args.port: raise sides.Refused(f'the pass holds no unit of page {port}')
            continue
        build = sides.build_of(rows, found[port][1], args.build)
        units = [row for row in rows if row['build'] == build]
        held = True
        if args.unit: wanted = [row for row in units if (row['channel'], row['i']) == (args.unit[0], int(args.unit[1]))]
        else: wanted = box_command.missed(units)
        for unit in wanted:
            any_unit = True
            yield port, found[port], units, unit
    if not held: raise sides.Refused('the pass holds no unit of a page the capture holds')
    if args.unit and not any_unit: raise sides.Refused(f'no page that both sides have holds the unit {args.unit[0]} {args.unit[1]}')


def miss(port, file, body, units, unit, table, folders, trees):
    """The judgement of one unit, with its places."""
    from first_difference import swap
    box, record = sides.box_of(file, body, units, unit)
    ours = sides.ours_of(units, unit, table, folders, trees)
    found = walk.places_of(box, ours)
    no_swap = 'no key and buffer of the box to put a value back into'
    if record is not None and box.nodes is not None and any(p.findings for p in found if p.name in places.INPUTS):
        no_swap = swap.prove(record, box.key, found, box.words, unit['foresay_text'], unit['channel'])
    return found, places.judge(found, port), no_swap


def _value(value): return json.dumps(value, ensure_ascii=False)


def _finding(f):
    of = f' of {f.element}' if f.element else ''
    lines = [f'{f.name}{of}: box {_value(f.box)}, ours {_value(f.ours)}', f'  box from {f.box_from}', f'  ours from {f.ours_from}']
    if f.changes is not None: lines.append(f'  our value put back: {_value(f.says)}' + (' (the words change to ours)' if f.changes else ' (does not make our words)'))
    return lines


def text(port, unit, found, judged, no_swap):
    lines = [f"== {port} {unit['channel']} {unit['i']} (build {unit['build']}): {judged.answer or 'every place is equal'}"]
    lines += [f'  {n}. {place.name}: {place.status}' + (f" ({'; '.join(place.missing)})" if place.missing else '') for n, place in enumerate(found, 1)]
    if judged.named:
        lines.append(f'earliest difference seen (not called the cause), at {judged.earliest.name}:')
        lines += ['  ' + line for line in _finding(judged.named)]
    if judged.unrecorded:
        lines.append('not recorded before it: ' + ', '.join(p.name for p in judged.unrecorded))
        lines.append(f'  what would settle the first: {judged.observation}')
    if judged.ruled_out: lines.append(f'{judged.ruled_out} other values put back did not make our words')
    if judged.also: lines += ['what else could explain the words:', *('  ' + one for one in judged.also)]
    if no_swap and judged.named: lines.append(f'no put-back: {no_swap}')
    return '\n'.join(lines)


def record_of(port, unit, found, judged, no_swap):
    return {'port': port, 'channel': unit['channel'], 'i': unit['i'], 'build': unit['build'], 'answer': judged.answer, 'status': judged.status,
            'places': [{'name': p.name, 'status': p.status, 'missing': p.missing, 'findings': [dataclasses.asdict(f) for f in p.findings]} for p in found],
            'earliest': judged.earliest.name if judged.earliest else None, 'difference': dataclasses.asdict(judged.named) if judged.named else None,
            'unrecorded': [p.name for p in judged.unrecorded], 'observation': judged.observation, 'also': judged.also, 'ruledOut': judged.ruled_out, 'noPutBack': no_swap}


def parser():
    p = argparse.ArgumentParser(prog='python3 -m first_difference')
    p.add_argument('capture', help='a capture file, a fetched job folder, or a folder of them')
    p.add_argument('pass_dir', help="the pass: the folder with units/units.jsonl and pass.json")
    p.add_argument('--port', type=int)
    p.add_argument('--unit', nargs=2, metavar=('CHANNEL', 'N'))
    p.add_argument('--build')
    p.add_argument('--json', metavar='FILE')
    return p


def main(argv):
    args = parser().parse_args(argv)
    if args.unit and not args.unit[1].isdigit(): parser().error('--unit takes a channel and a number')
    if args.json and box_command.inside_checkout(os.path.dirname(os.path.abspath(args.json))):
        print(f'{args.json} is inside a git checkout: what is written holds page text (ADR 0047)', file=sys.stderr)
        return places.REFUSED
    try:
        path, pass_dir, out = os.path.abspath(args.capture), os.path.abspath(args.pass_dir), args.json and os.path.abspath(args.json)      # NVDA's boot changes the working directory
        table = os.path.join(pass_dir, 'units', 'units.jsonl')
        folders = sides.readings_of(pass_dir)
        asked = list(chosen(args, sides.captures(path), table))
        from predictor.nvda import boot_nvda
        boot_nvda()
        status, results, trees = places.SAME, [], {}
        for port, (file, body), units, unit in asked:
            found, judged, no_swap = miss(port, file, body, units, unit, table, folders, trees)
            print(text(port, unit, found, judged, no_swap), flush=True)
            results.append(record_of(port, unit, found, judged, no_swap))
            status = max(status, judged.status)
        if not asked: print('no missed unit on the pages that both sides have')
        if out:
            with open(os.open(out, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f: json.dump(results, f, indent=1, ensure_ascii=False, default=list)
        return status
    except Exception as e:      # a traceback would end with 1, which says a difference was found
        if not isinstance(e, (sides.Refused, OSError)): traceback.print_exc()
        print(f'first_difference: {type(e).__name__}: {e}', file=sys.stderr)
        return places.REFUSED


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
