"""The kinds of list that a walk began later than the box did (A11-1230): counted in a reading's output, each with its age in the box's capture and in the walk.

A report's tests attach their sweeps (`predicted-nvda-speech.json`); an `asked` sweep that was walked at the box's ages says for each kind the box's age and the page's own when it began (`planned.kindAges`,
middleware/runtime/predictor/asked.py). Where the step plan was cut short, a second walk was made that waits for no age (`planned.listedAgain`): a kind whose list is taken from it has no age, and is said as such beside
the late ones (the ticket's Decision of 1 January 2027). No page's text is read."""
import measure
import silent_readings

LATE_MS = 100      # a kind begun this long or longer after its age is late: less is the step the held clock is moved by
LIST_OF = {'heading': 'headings', 'landmark': 'landmarks', 'formField': 'formFields', 'graphic': 'graphics', 'link': 'links', 'list': 'lists', 'frame': 'frames'}      # measure.py's name of the list each walk makes


def asked_sweeps(report):
    """`(page, planned)` of each walk the report's tests asked for."""
    for suite in report.get('suites', []):
        for title, _, result in silent_readings.results(suite):
            spoken = silent_readings.attachment(result, 'predicted-nvda-speech.json') or {}
            for sweep in (each for each in spoken.get('sweeps', []) if each.get('trigger') == 'asked'): yield silent_readings.page_of(title), sweep.get('planned') or {}


def late_of(report):
    """`(begun, [(page, kind, box ms, own ms)])`: how many kinds the report's walks began at an asked age, and those begun LATE_MS or more after it."""
    begun, late = 0, []
    for page, planned in asked_sweeps(report):
        for kind, (asked, own) in (planned.get('kindAges') or {}).items():
            begun += 1
            if own - asked >= LATE_MS: late.append((page, kind, asked, own))
    return begun, late


def from_second_walk(planned):
    """The kinds whose list is taken from the second walk. measure.py takes the walk made under the plan for a list that ended `budget` and for a container walked after one that did (`followed_lists`, `moved_walks`)."""
    if not planned.get('listedAgain'): return []
    walked = planned.get('walks') or {}
    cut = [LIST_OF[kind] for kind, mark in walked.items() if measure.BUDGET in (mark.get('prevStop'), mark.get('nextStop'))]
    def of_the_plan(name):
        return name in cut or name in measure.CONTAINER_LISTS and any(measure.LISTS.index(earlier) < measure.LISTS.index(name) for earlier in cut)
    return [kind for kind in walked if not of_the_plan(LIST_OF[kind])]


def said(report):
    """The lines a reading prints, or '' where no walk began a kind at an asked age."""
    begun, late = late_of(report)
    if not begun: return ''
    pages, second = {}, {page: kinds for page, planned in asked_sweeps(report) if (kinds := from_second_walk(planned))}
    for page, kind, asked, own in late: pages.setdefault(page, []).append(f'{kind} {asked / 1000:.1f} -> {own / 1000:.1f} s')
    def line(page):
        parts = [', '.join(pages[page])] if page in pages else []
        if page in second: parts.append(f'no age: second walk, {len(second[page])} kinds ({", ".join(second[page])})')
        return f'  {page}: {"; ".join(parts)}'
    return '\n'.join([f'lists begun late: {len(late)} of {begun} kinds, on {len(pages)} pages (the box\'s age -> the walk\'s); '
                      f'no age: second walk, {sum(map(len, second.values()))} kinds on {len(second)} pages',
                      *(line(page) for page in sorted({*pages, *second}))])
