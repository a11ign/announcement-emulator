"""A11-645: a static page for each reading of a pass, listing its misses by page, the fleet's words and Foresay's side by side, with the page's frozen copy linked at the stop.

    python3 -I units_view.py <a pass's out folder>

reads `<out>/units/units.jsonl` (build_units.py) and writes `<out>/units/view-<build>-<reading>.html`. The words are third parties' pages': the files stay on this host (ADR 0047). No script runs in them."""
import argparse, collections, datetime, difflib, html, json, os, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unexplained_split as split    # noqa: E402

STYLE = """body{font:14px/1.45 system-ui,sans-serif;margin:1.5rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:.3rem .5rem;text-align:left;vertical-align:top}
summary{font-weight:600;margin:.8rem 0 .3rem;cursor:pointer}.second,.note{color:#555}mark{background:#ffe27a}td:nth-child(2),td:nth-child(3){width:28%;overflow-wrap:anywhere}"""
UNFINDABLE = ('landmarks', 'lists', 'frames', 'title', 'typed')
SERVE = 'the development pages are served by announcement-emulator-frozen-pages.service on the agents host (frozen_pages.sh serving); an exam serves its own: FROZEN_HOME=<its home> sh middleware/agreement/frozen_pages.sh serve-start --own --recorded <the address in its serve.json> 18300 (each page on the port its serve.json records)'


def marked(said, other):
    """`said` as HTML, the words `other` does not have in that place marked."""
    words = said.split(' ')
    bare, others = [word.rstrip(',') for word in words], [word.rstrip(',') for word in (other or '').split(' ')]      # a comma more or less after a word is not another word
    out = []
    for tag, i1, i2, _, _ in difflib.SequenceMatcher(None, bare, others, autojunk=False).get_opcodes():
        part = html.escape(' '.join(words[i1:i2]))
        if part: out.append(part if tag == 'equal' else f'<mark>{part}</mark>')
    return ' '.join(out)


def said_cell(said, other): return '<i class="note">nothing</i>' if said is None else marked(said, other)


def fleet_cell(unit):
    cell = said_cell(unit['fleet_text_1'], unit['foresay_text'])
    if unit['fleet_agrees'] is False: cell += f'<div class="second">the fleet\'s second capture: {said_cell(unit["fleet_text_2"], unit["fleet_text_1"])}</div>'
    return cell


def geometry_cell(unit):
    """Where the element was at the key press and after it: stops and the clicked field only."""
    if unit['before_top'] is None: return ''
    shown = lambda side: f'{unit[f"{side}_top"]}' + (' (off screen)' if unit[f'{side}_offscreen'] else '')
    after = 'not read' if unit['after_top'] is None else shown('after')
    scrolled = '' if unit['scroll_dy'] is None else f'<br>page {unit["scroll_dy"]:g} further down in the second tree'
    return f'top at press {shown("before")}<br>after {after}{scrolled}'


def words_at(unit):
    """The words of the page a stop can be found by: its name, without what NVDA says before or after it. None for a unit that is told by what it is (a landmark, a list, a frame) or is not on the page (title, typing)."""
    if unit['channel'] in UNFINDABLE: return ''
    said = unit['fleet_text_1'].split(', heading, level ')[0].removeprefix('visited, ').removeprefix('clickable, ')
    return split.label(said).rstrip('.')


def link_cell(unit):
    """The frozen copy, at the words of the stop where it has a name; a live page as it is."""
    url = unit['frozen_url']
    if url is None:
        if unit['port'] is not None: return 'a frozen copy, and no server of them is set up on this host'
        if not unit['address'].startswith(('http://', 'https://')): return ''
        return f'<a href="{html.escape(unit["address"])}">page (live, may have changed)</a>'
    name = words_at(unit)
    if name: url = url.split('#')[0] + '#:~:text=' + urllib.parse.quote(name, safe='').replace('-', '%2D')
    return f'<a href="{html.escape(url)}">frozen copy at this stop</a>'


def verdict_cell(unit):
    if unit['verdict'] == 'fleet-differs': return 'fleet-differs (no miss, in no figure)'
    if unit['verdict'] == 'unfinished-sweep': return 'unfinished-sweep (the fleet\'s sweep of the list gave up: no miss, in no figure)'
    if unit['verdict'] == 'probe-failed': return 'probe-failed (a probe of ours failed on the channel: no miss, in no figure)'
    return f'{html.escape(str(unit["class"]))}<br>{html.escape(str(unit["whose"]))}'


def row_of(unit):
    cells = (html.escape(f'{unit["channel"]}, key {unit["key"]}, index {unit["i"]}'), fleet_cell(unit), said_cell(unit['foresay_text'], unit['fleet_text_1']),
             verdict_cell(unit), geometry_cell(unit), link_cell(unit))
    return '<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr>'


def listed(unit): return unit['verdict'] == 'miss' or (unit['verdict'] == 'fleet-differs' and unit['foresay_text'] != unit['fleet_text_1'])


def page_section(units):
    first = units[0]
    misses = sum(unit['verdict'] == 'miss' for unit in units)
    facts = [f'{misses} {"miss" if misses == 1 else "misses"}', first['round'], f'scroll-behavior {first["scroll_behavior"] or "not recorded"}', f'consent banner {first["consent_vendor"] or "none found"}', f'banner state {first["banner_state"]}']
    head = ''.join(f'<th>{name}</th>' for name in ('unit', 'fleet', 'Foresay', 'class, whose', 'element', 'page'))
    rows = ''.join(row_of(unit) for unit in sorted(units, key=lambda unit: (unit['channel'], unit['i'])))
    return f'<details open><summary>{html.escape(first["address"])} <span class="note">{html.escape(" · ".join(facts))}</span></summary><table><tr>{head}</tr>{rows}</table></details>'


def figures(units):
    """One line for each round: the units in the figure and how many agreed."""
    counts = collections.defaultdict(lambda: [0, 0])
    for unit in units:
        if unit['in_figure']: counts[unit['round']][0] += unit['verdict'] == 'agree'; counts[unit['round']][1] += 1
    return ''.join(f'<li>{html.escape(name)}: {agreed} of {total} units agreed, figure {100 * agreed / total:.2f}%</li>' for name, (agreed, total) in sorted(counts.items()))


def view(units, build, reading, built):
    """The page of one reading of one build."""
    pages = collections.defaultdict(list)
    for unit in units:
        if listed(unit): pages[(unit['round'], unit['address'])].append(unit)
    ordered = sorted(pages.items(), key=lambda item: (-sum(unit['verdict'] == 'miss' for unit in item[1]), item[0]))
    body = ''.join(page_section(page) for _, page in ordered)
    if not any(unit['verdict'] == 'miss' for unit in units): body = '<p>No misses in this reading.</p>' + body
    title = html.escape(f'Misses of {reading}, Chromium {build}')
    return (f'<!DOCTYPE html>\n<html lang="en"><meta charset="utf-8"><title>{title}</title><style>{STYLE}</style><h1>{title}</h1>'
            f'<p>Pass folder {html.escape(units[0]["out"])}, built {html.escape(built)}.</p><ul>{figures(units)}</ul>'
            f'<p class="note">The links to frozen copies work while their server runs: <code>{html.escape(SERVE)}</code></p>{body}</html>\n')


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('out')
    folder = os.path.join(os.path.abspath(parser.parse_args(argv).out), 'units')
    readings = collections.defaultdict(list)
    with open(os.path.join(folder, 'units.jsonl'), encoding='utf-8') as f:
        for line in f:
            unit = json.loads(line); readings[(unit['build'], unit['reading'])].append(unit)
    built = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    for (build, reading), units in sorted(readings.items()):
        path = os.path.join(folder, f'view-{build}-{reading}.html')
        with open(path, 'w', encoding='utf-8') as f: f.write(view(units, build, reading, built))
        print(path)
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
