"""A11-583: the state of a page's cookie-consent banner in one reading, and the rule that two readings are compared only when it is the same on both sides.

A reading is the channel lists measure.py makes of a fleet record or of a prediction (`{'stops': [...], 'formFields': [...], ...}`). Its state is
    open       it holds a consent choice (a button that accepts, rejects or closes) or a dialog about cookies: the banner is on the page;
    dismissed  it holds neither, and the page shows a banner: the passive side's test pressed it away, or the reading still has the banner's region, or another reading or `BANNER_PAGES` says the page has one;
    none       it holds neither, and nothing says the page has a banner.
`how` is what told it: `speech` (the fleet's words), `tree` (the words predicted from the tree) or `test` (the test's own dismissal), and `evidence` quotes it.
A cookie link, a "Cookie settings" button and a heading about cookies are on pages with no banner open, so none of them is a choice.

A banner is on the screen or it is not: `dismissed` and `none` are the same page to compare, `open` is another. Nothing here presses anything: Foresay is passive, and a dismissal is the test's (docs/playwright-middleware-spike.md)."""
import itertools, re

OPEN, DISMISSED, NONE = 'open', 'dismissed', 'none'
STATES = (OPEN, DISMISSED, NONE)
OTHER_PAGE_STATE = 'other page state'      # the status of a page whose two sides differ
NO_CONTROLS = ('title', 'typed')      # the channels that hold no control of the page

# the pages of agreement round one that show a consent banner to a first visit
BANNER_PAGES = ('https://caselaw.nationalarchives.gov.uk/search?query=', 'https://sheffield.ac.uk/postgraduate/taught/courses/2027', 'https://www.nidirect.gov.uk/information-and-services/motoring/mot-and-vehicle-testing',
                'https://www.mygov.scot/scottish-child-payment', 'https://tfl.gov.uk/plan-a-journey/')

# The wording of round one's five pages and its near forms. A banner whose buttons say only "Accept" or "Got it" is not told: those words are on pages with no banner too.
CHOICE = re.compile(r'^(i )?(accept|reject|decline|deny|allow|agree to|use)\b.*\bcookies\b|^(accept|reject|allow) all$|^close cookie (control|banner|notice)$', re.I)
ABOUT_COOKIES = re.compile(r'cookie|consent', re.I)


def tokens(unit): return [t.strip() for t in unit.split(',')]


def named_before(unit, role, name):
    """Whether a name that `name` finds stands right before the role in the spoken unit ("Accept cookies, button")."""
    said = tokens(unit)
    return any(after == role and name.search(before) for before, after in zip(said, said[1:]))


def shows_open_banner(unit): return named_before(unit, 'button', CHOICE) or named_before(unit, 'dialog', ABOUT_COOKIES)


def is_banner_region(unit): return any(named_before(unit, role, ABOUT_COOKIES) for role in ('region', 'landmark'))


def units_of(channels): return [unit for channel, units in channels.items() if channel not in NO_CONTROLS for unit in units]


def read(channels, how, has_banner=False, dismissed_by=None):
    """{state, how, evidence} of one reading: its banner record. The state is None when the reading has no unit at all and so says nothing of its banner (a walk the runtime recorded nothing of): a compared page with that is refused
    (`require`). `has_banner`: the page is known to show one. `dismissed_by`: the button the passive side's test pressed before its walk."""
    units = units_of(channels)
    if not units: return {'state': None, 'how': how, 'evidence': 'the reading has no unit'}
    choice = next((u for u in units if shows_open_banner(u)), None)
    if choice: return {'state': OPEN, 'how': how, 'evidence': choice}
    if dismissed_by: return {'state': DISMISSED, 'how': 'test', 'evidence': f'the test pressed "{dismissed_by}"'}
    region = next((u for u in units if is_banner_region(u)), None)
    if region: return {'state': DISMISSED, 'how': how, 'evidence': region}
    no_choice = f'no consent choice among {len(units)} units'
    return {'state': DISMISSED, 'how': how, 'evidence': f'{no_choice}, on a page that shows a banner'} if has_banner else {'state': NONE, 'how': how, 'evidence': no_choice}


def of_page(address, fleet, passive, dismissed_by=(None, None)):
    """{'fleet': [record, ...], 'passive': [record, ...]} for the readings of one page: `fleet` and `passive` are lists of channel dicts, None for a reading there is not, whose record is then None."""
    has_banner = address in BANNER_PAGES or any(shows_open_banner(u) for c in (*fleet, *passive) if c for u in units_of(c))
    return {'fleet': [read(c, 'speech', has_banner) if c else None for c in fleet],
            'passive': [read(c, 'tree', has_banner, pressed) if c else None for c, pressed in itertools.zip_longest(passive, dismissed_by)]}


def differ(a, b):
    """Whether the banner is on one of the two pages and not on the other. A reading that is not there, or records no state, differs from nothing."""
    states = [record['state'] for record in (a, b) if record and record['state']]
    return len(states) == 2 and states.count(OPEN) == 1


COMPARED = ('comparable', OTHER_PAGE_STATE)


def unread_second(record, number):
    """Whether a reading is a second one that recorded no unit at all (A11-612). On the passive side it is accepted: the figure reads the first reading of each side only, so such a run says nothing of the page's state and nothing is lost by it."""
    return number > 1 and bool(record) and record.get('state') is None


def second_without_unit(status):
    """The compared pages (sorted addresses) whose second passive reading recorded no unit, in a measurement's per-page status (`agreement.json`)."""
    return sorted(address for address, page in status.items() if page['status'] in COMPARED
                  and any(unread_second(record, number) for number, record in enumerate((page.get('bannerState') or {}).get('passive') or [], 1)))


def require(status):
    """Refuse a measurement's per-page status (`agreement.json`) in which a reading of a compared page records no banner state: the first of each side, and the second where there is one. A passive second
    run that recorded no unit is accepted (`second_without_unit` lists those pages): the figure does not read it (A11-612)."""
    for address, page in status.items():
        if page['status'] not in COMPARED: continue
        for side in ('fleet', 'passive'):
            records = (page.get('bannerState') or {}).get(side) or [None]
            for number, record in enumerate(records, 1):
                if record is None and number > 1: continue      # there is no second reading
                if side == 'passive' and unread_second(record, number): continue
                if not record or record.get('state') not in STATES: raise ValueError(f'{address}: {side} reading {number} records no banner state (agreement/banner_state.py): measure it again')
