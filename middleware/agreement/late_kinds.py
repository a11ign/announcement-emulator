"""The kinds of list that a walk began later than the box did (A11-1230): counted in a reading's output, each with its age in the box's capture and in the walk.

A report's tests attach their sweeps (`predicted-nvda-speech.json`); an `asked` sweep that was walked at the box's ages says for each kind the box's age and the page's own when it began (`planned.kindAges`,
middleware/runtime/predictor/asked.py). No page's text is read."""
import silent_readings

LATE_MS = 100      # within this the two are the same moment (the ticket's tolerance)


def late_of(report):
    """`(begun, [(page, kind, box ms, own ms)])`: how many kinds the report's walks began at an asked age, and those begun more than LATE_MS after it."""
    begun, late = 0, []
    for suite in report.get('suites', []):
        for title, _, result in silent_readings.results(suite):
            spoken = silent_readings.attachment(result, 'predicted-nvda-speech.json') or {}
            for sweep in (each for each in spoken.get('sweeps', []) if each.get('trigger') == 'asked'):
                for kind, (asked, own) in ((sweep.get('planned') or {}).get('kindAges') or {}).items():
                    begun += 1
                    if own - asked > LATE_MS: late.append((silent_readings.page_of(title), kind, asked, own))
    return begun, late


def said(report):
    """The lines a reading prints, or '' where no walk began a kind at an asked age."""
    begun, late = late_of(report)
    if not begun: return ''
    pages = {}
    for page, kind, asked, own in late: pages.setdefault(page, []).append(f'{kind} {asked / 1000:.1f} -> {own / 1000:.1f} s')
    return '\n'.join([f'lists begun late: {len(late)} of {begun} kinds, on {len(pages)} pages (the box\'s age -> the walk\'s)',
                      *(f'  {page}: {", ".join(kinds)}' for page, kinds in sorted(pages.items()))])
