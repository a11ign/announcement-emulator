"""Question 5 of A11-208: how often the passive predictions are the words the fleet's NVDA said for the same actions, by announcement shape.

    python3 measure.py --fleet <dir> --passive <report.json> <report.json> --pages <pages.json> [--freeze <freeze.json>] [--out <dir>]

Inputs. `--fleet` holds the worker's records, two for each page: `<slug>.f1.json` and `<slug>.f2.json`, as q3/fleet_capture.mjs writes them. `--passive` is the Playwright JSON report of each of two
runs of the sample suite's corpus project; a test's `predicted-nvda-speech.json` attachment is its prediction. A page's slug is `slug()` of its address.

Definitions, fixed before the first fleet capture of this ticket (they are among the files `freeze.json` names):
  channel   what the same actions produced on both sides:
              stops     the phrase for each Tab stop. The fleet's focus probe presses Tab and then asks NVDA to repeat the focus (NVDA+Tab) and records that phrase (`interaction.focusOrder`);
                        the prediction is what NVDA says when asked to repeat the focus on the node the page's focusin names (`repeatFocus`), for each stop of the walk;
              typed     the echo of the six digits typed into the first text field (`interaction.typedFeedback.echoed`) against the characters predicted for the same keys;
              field     the phrase for that field when it has the focus (`typedFeedback.focusBefore`) against `repeatFocus` of the focus move the click made;
              title     the document's title as spoken at the load (`documentReady`) against the first utterance of the predicted load;
              headings, landmarks, formFields, graphics, links, lists, frames
                        the lists of the fleet's structure sweep (`structure`) against the lists of the first sweep the middleware ran, over the tree at the load.
  outside   a stop of the fleet's Tab walk on one of Edge's own controls (`BROWSER_UI`): the walk left the page for the toolbar. It is not the page's, and is in no figure: kept under the kind `outside-page`.
  lap       of the fleet's `stops`, only the first lap of the page is compared. The second begins where the walk, with the stops outside the page taken out, is back on the control it started on and the rest
            of it repeats what followed that start, over at least `LAP_CONFIRM` stops with the returning one. The returning stop may read differently after its name. What is from there on is in no figure:
            kept under the kind `second-lap`. Both captures are cut this way before they are set beside anything. `outside` and `lap` apply from round three (A11-610): round
            two's figures stay as they were measured.
            From A11-965 the predicted walk of each passive run is cut to its first lap too (`predicted_lap`), so that a stop is never compared with, or paired by `order` with, a later lap's. Its laps differ in
            states, so it is read by the controls' names, a frame's `document` stops left out: the second begins at the first place, `LAP_CONFIRM` stops or more on, where the next `LAP_CONFIRM` names are the walk's first ones and the names from there
            on are `LAP_ALIKE` like those from its start, over as many stops as the shorter of the two has: what came before the return, or what follows it. Where the same rule finds a return inside the fleet's compared stops, the predicted walk is left whole. Figures published before A11-965 keep the
            figures they were measured with.
  not reached  of the fleet's `stops`, only those the test got to are compared when the test of the page did not finish (its last result is not `passed`: it hit its time limit or failed), as a test that ended says nothing
            of the stops it never pressed Tab for. The oracle-side run's walk is read as far as the last stop its prediction reached: the lap is cut at the longer of the predicted stops and the last of the
            fleet's stops matched in the order-preserving matching. The lap's stops from there on are in no figure: kept under the kind `not-reached`. The corpus test types only after its walk, so when
            the walk did not finish and the prediction has neither a `field` nor `typed`, the oracle's `field` and `typed` units are `not-reached` too. The two fleet captures are cut at the same stop, and the two
            passive runs are compared as far as the shorter went, so the ceiling counts the units the figure does. A prediction with no `finished` is a finished one. The corpus test's time limit is not raised
            (A11-608): a user's suite sets its own, and a limit only moves the line. Applies from round three: round two's figures stay as they were measured.
  banner    each reading records whether a cookie-consent banner was open, dismissed or none, and how that was told (banner_state.py, A11-583). A page whose fleet reading and passive reading differ
            in that is `other page state`: none of its units is agreed or missed, and its rows are kept under the kind `page-state`, which round.py lists as misses of that cause.
  loaded    a page where the load of either fleet capture that is read did not end (load_state.py, A11-967) is `other page state` too, on every round. A record that does not say is not one of them.
  leftOpen  from capture protocol 25 the fleet's record names the disclosures that were not shown closed when its Tab walk started (`observed.focusOrder.leftOpen`, A11-595). The sweep presses
            them while it reads the form fields, so a list that is not empty on the oracle capture says that what was read from then on was not of the page as loaded: that page's `formFields`, `graphics`,
            `links`, `lists`, `frames`, `stops`, `field` and `typed` are kept under the kind `page-state` and are in no figure (A11-602; `order of the sweep` takes back those swept before the form fields). `title`, `headings` and `landmarks` are read before the
            first press and are still compared. An empty list says all were shown closed. An absent one (an earlier capture, or a walk with no sweep before it) says nothing, is not the same as empty, and
            changes nothing.
  pressed   from round four (A11-620), a first capture that says nothing of `leftOpen` (capture protocol 24 records none) and whose `interaction.stateChanges` has a press that read `expanded` afterwards has its `formFields`,
            `graphics`, `links`, `lists` and `frames` kept under the kind `page-state` and in no figure: the sweep read them while that control was open. A press counts when the control that had the focus after it
            says `expanded` and not `collapsed`, whatever its role: a combo box that Enter only focused reads `collapsed` (A11-601), and a tool tip or a menu item that took the focus says neither. `stops`, `field`
            and `typed` stay compared: the probe closes most of what it presses before the Tab walk (of the 40 controls round three's first captures pressed to `expanded`, the same capture's walk reads 26 `collapsed`,
            9 `expanded` and 5 not reached), so the walk is not shown to have found them open. The page stays `comparable`, and is a compared page in every count. The units are counted for the reading, and the figure is
            given with and without them (`agreement.txt`, `rates.json`'s `pressedOpen` and `headlineWithPressedOpen`, `bars`). A `leftOpen` the record has, an empty list included, is read as it always was.
            A record of capture protocol 25 or later is read from its `leftOpen` only, and a page whose banner was open on one side only keeps its own reason and has no press set aside.
            Rounds one to three keep the figures they were measured with.
  order of the sweep  from A11-1236, which lists were read before which comes from the record's `sweep` marks and not from one worker's order: a later worker sweeps the links before the form fields and the graphics last. So
            under `leftOpen` and `pressed` the lists swept before the form fields are compared, and `moved` counts the walks the record made before a container list. A record with no marks is read in the old order. Figures
            published before A11-1236 keep the figures they were measured with.
  late      from round three, a page whose `load` went quiet and that then changed what a sweep lists (a widget drawn after the quiet, A11-609) is swept again, once: that sweep says `late` and has the load's
            own time, and its lists are the page's, the last of them where there are several. A report without one is read as it always was: the first sweep stands, and round two's figures stay as they
            were measured.
  fleet differs  from round four (A11-621), a unit of the fleet's first capture that the order-preserving matching (`agreed`) of the first capture against the second does not agree is the page's own state (content
            that rotates or grows, a control the probe opened) and not the prediction's to get right: no prediction can reproduce what the oracle itself does not. It is kept under the kind `fleet-differs`, with its
            `ok`, `predicted` and `class`, and is in no figure and in no miss class. `agreement.txt` gives the figure without these units on its `all channels` line, the figure with them on the line after it, and counts the
            units by page and channel: it is the matching the ceiling counts, so the figure without them and these units are exactly the figure with them, which is the figure as it was before the rule. A page with one fleet
            capture has nothing to disagree with, and its units are as they were. A stop that `outside`, `lap` or `not reached` already leaves out is not counted twice. The ceiling is over every unit, as before: it is what
            says how far the page moved. Rounds one to three keep the figures they were measured with.
  unfinished sweep  from round five (A11-712), a list of the fleet's first capture whose sweep gave up on its own limit, `cap` or `deadline` in either direction (`observed.<list>.stop`, screenreader-worker's `sweepObservation`),
            is the oracle's partial walk of the page and not the prediction's to get right: a sweep that gave up cannot support "the page has no more of these". Every unit of that list is kept under the kind
            `unfinished-sweep`, with its `ok`, `predicted` and `class`, and is in no figure and in no miss class; the list adds no fleet-against-fleet or passive-against-passive rows. The page stays `comparable`, and its
            status says `unfinishedSweeps: {list: {prev, next}}` (a list with no units included), which is not a `setAside`. `maxSteps` is the read-through's limit and no measured list is read from the read-through, so it
            sets nothing aside; `silent`, `repeat`, `cycled`, `stalled`, `focusModeStuck`, `left-page`, `channelReset`, `error` and `unknown` are the sweep's observations of the page and set nothing aside. A record with no
            `observed.<list>.stop` says nothing. Only the oracle capture decides. A page that is `other page state`, and a list already in `setAside`, keep their kind and are not counted twice. `agreement.txt` gives the
            figure with these units counted too after the pressed-open lines. Rounds one to four keep the figures they were measured with.
  failed probe  from A11-1122, a channel whose `observed` entry says `failed: {step, message}`: an error of OURS stopped the probe, so what the record holds there is not the page's answer. In the fleet's first capture
            every unit of the channel is kept under the kind `probe-failed`, with its `ok`, `predicted` and `class`, is in no figure and no miss class, and adds no fleet-against-fleet or passive-against-passive rows; the status says
            `failedProbes: {observed entry: {step, message}}` (one that fills no channel, as `stateChanges`, and a channel with no units included). Where only the second capture failed, the first is compared as if there were no second in that channel: a half reading of ours is not the page
            differing, and the status says `failedProbesSecond`. A page that is `other page state`, and a channel already in `setAside`, keep their kind. `title` has no `observed` entry. A record with no `failed` is read as before.
  planned sweep  from A11-805, a list of the fleet's first capture whose sweep ended on `budget` in either direction (worker 0.23.11 fixes a sweep's length in steps before it starts, and one that takes them all ends so) is the fleet's
            walk of part of the page, and the prediction is a walk made the same way: where the record has a step plan (`sweepStepPlan` made from the page's census: sweep_plans.py `step_plan`) and each passive run holds a
            `planned` sweep that was made under that very plan (`planned.plan`, middleware/runtime/sweeper.py `planned_sweep`, run with AE_SWEEP_PLANS), the list is compared with `planned.lists` and stays in the figure. Its rows say
            `planned`, and the status `plannedSweeps: {list: {prev, next}}`. Where a run holds no such sweep, or one made under another plan, or the record's `forward` after the `budget` stop is a walk the model does not make, the list is
            kept under `unfinished-sweep` as a `cap` or `deadline` list is. A list that also ended on `cap` or `deadline` either way stays `unfinished-sweep`. The record decides, not the date or the worker's version. A record with no step
            plan is compared exactly as before. From A11-909 a container list (landmarks, lists, frames) is compared with `planned.lists` also where its own walk did not end `budget` but an earlier one did (the worker walks the landmarks from
            where the heading walk left the caret, so they start elsewhere; the lists and frames from the top, so for them only the plan's conditions, its caps among them, can differ): the rows say `moved` and the status `movedSweeps: [list, ...]`. Where an earlier `budget` walk
            went on in a way the model does not make, such a list is compared as before, not set aside. The other lists keep the rule above. This changes what a figure measures, so one from before it is not comparable with one from after. Only the conditions of the walk come from the record: if Foresay's page runs out before the plan does, that is a miss. Figures published before A11-805 keep the figures they were measured with.
  window    from A11-914, the words the browser's window adds after the page's title are not the page's, and come off the fleet's `title` before it is compared (`page_title`): the count of other tabs, the
            profile and the browser's name, at the end only and once. The predicted title is not changed. Figures published before A11-914 keep the figures they were measured with.
  unit      one announcement of the fleet's record in a channel; the fleet is the oracle.
  exact     byte-equal strings. (`title` is compared after the normal form q3/measure.py uses: the fleet's title is what NVDA spoke, "GOV dot UK", and the page's is "GOV.UK".)
  agreed    an oracle unit is agreed when it is in the longest order-preserving matching of the two lists by exact equality: one missing or extra
            element costs one miss and not every one after it. The matching is computed exactly (`alignment`: a dynamic-programming LCS with a fixed tie-break) from A11-745; before it, it was difflib's
            block heuristic, which is not always the longest, and one changed element could unmatch a long run after it. Figures published before A11-745 (rounds one to five, production exams one to four,
            A11-740's passes) keep the figures they were measured with.
  order     from A11-755, in the `stops` channel only, a Tab stop that is on both sides but out of place is not a miss: it is one unit of the class `order` for each stop that moved (a swap of two stops is two, one stop moved
            anywhere is one, a block of k moved together is k, a permutation inside n places is at most n). It is paired by its exact phrase with the nearest free stop of the other side, and is not agreed: it stays in the
            figure as a difference, in its own class. A stop whose phrase changed is a content difference and stays a miss. Figures published before A11-755 keep the figures they were measured with.
  history   a miss that is what the reader's session said before, not the page: it differs from the fleet's phrase only in `visited`, or (from A11-965) only in where `level N` stands on a list item or a tree
            view item, which NVDA says first where the level differs from the last such item it spoke and last otherwise. It stays a miss. Figures published before A11-965 keep the classes they were measured with.
  shape     q3/shapes.py's shape of the oracle's unit (ROLE, STATE, NAME, LEVEL, COUNT, POSITION); the shapes are ranked by the number of units over every channel.
  stable    both fleet captures of the page give the same list in the channel, and both passive runs do. A channel that is not stable on a page is counted and not compared.
  comparable the page's title and its heading and link counts are the same in the fleet's census and the tree. A page that is not is listed and not compared.
  served    from A11-941, a saved page records what served it on each side (served_by.py). Where a fleet capture's hash differs from the reading's, and the pair is not listed in served_equal.json, the page is `served by
            different code`: it is named with both commits and gives no unit and no miss. A side that records nothing is compared as before, and the report says how many such pages there are.
Beside the figure: the two fleet captures against each other and the two passive runs against each other, by the same rules, so that how far the page itself moves between two readings is on the page.
Nothing here writes an a11ign evidence field: the output is a measurement of a prediction (ADR 0047)."""
import argparse, base64, bisect, collections, difflib, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'q3'))
import banner_state      # noqa: E402
import load_state      # noqa: E402
import lost_pages      # noqa: E402
import own_page      # noqa: E402
import served_by      # noqa: E402
import sweep_plans      # noqa: E402
from own_page import attached, chosen_sweep      # noqa: E402
from shapes import shape_of      # noqa: E402  (q3/shapes.py reads NVDA's source from $EMU_DOWNLOADS)

LISTS = ('headings', 'landmarks', 'formFields', 'graphics', 'links', 'lists', 'frames')
CHANNELS = ('title', 'stops', 'field', 'typed') + LISTS
CONTAINER_LISTS = ('landmarks', 'lists', 'frames')      # the lists of what holds other content, as against the leaf lists (A11-909)
# the `observed` entry of a record that says how each channel was asked. `title` is read from a mark and has none.
OBSERVED = {**{name: name for name in LISTS}, 'stops': 'focusOrder', 'field': 'typedFeedback', 'typed': 'typedFeedback'}
SWEEP_LIMITS = ('cap', 'deadline')      # the sweep's own step cap and time limit: the stops that say it gave up (A11-712)
BUDGET = 'budget'      # the step plan's end (A11-763): the stop of a sweep that took the steps its plan gave it. Not a limit of the sweep's own: it is the plan's, and Foresay walks the plan (A11-805)
# read after the sweep first presses a disclosure, by the order screenreader-worker reads in: `sweepEveryStructuralType` presses them during formFields and reads the extra lists next, then `runFocus`
READ_AFTER_A_PRESS = ('stops', 'field', 'typed', 'formFields', 'graphics', 'links', 'lists', 'frames')
READ_WHILE_OPEN = ('formFields', 'graphics', 'links', 'lists', 'frames')      # of those, the lists of the structure sweep: what a capture of protocol 24, which says what was pressed and not what stayed open, can be said to have read after a press (A11-620)
EXPANDED, COLLAPSED, FOCUSED = 'expanded', 'collapsed', 'focused'      # the state words of a phrase, and the word `reportCurrentFocus` adds for the control that has the focus
PHRASES_NAMED = 3      # of the disclosures left open, in a page's reason
LAP_CONFIRM = 3        # as the corpus test's `CYCLE` and screenreader-worker's `FOCUS_CYCLE_CONFIRM`: the stops, with the returning one, that show a walk has come round
LAP_ALIKE = 0.9        # of the predicted walk, how alike the names of the lap after a return are to those of the lap before it, for the return to be a second lap and not a passage said again (A11-965)
LEVEL_ROLES = {'list item', 'tree view item'}      # the items whose `level N` NVDA says first where it is not the level of the last one it spoke, else last; that level outlives the page (A11-965)
LEVEL = re.compile(r'level \d+\Z')
LEVEL_SAID_FIRST = re.compile(r'\Alevel \d+, ')
# Edge's own controls, which a Tab walk reaches when it leaves the page. Read from round two's committed records (Edge 156.0.4314.42), each with the number of the 5 captures that walked out of the page (of 44) it is in. A record does not say
# whether a stop was in the document, so the list is closed, and each pattern takes enough of Edge's wording that a page's own "Back" or "Refresh" button is not one.
BROWSER_UI = tuple(re.compile(pattern) for pattern in (
    r'Search tabs, button, focused, collapsed$',      # 5
    r'.+ - Memory usage - [\d.]+ [KMG]B, tab, ',      # 5: the page's own tab in the tab strip
    r'New Tab, button, focused, New tab \(Ctrl plus T\)',      # 5
    r'Back, button, focused, Press to go back \(Alt plus Left arrow\)',      # 5
    r'Refresh, button, focused, (collapsed, )?Refresh (\(Ctrl plus R\)|this page, hold to see more options)',      # 5
    r'View site information, button, focused, ',      # 5
    r'Address and search bar, search landmark, focused, ',      # 5
    r'App available\. Install .+, button, ',      # 1: the address bar's offer to install a site as an app
    r'Enter Reading mode \(F 9\), button, ',      # 2
    r'Add this page to favourites \(Ctrl plus D\), button, ',      # 5
    r'Control your music, videos and more, button, ',      # 4
    r'Favourites, button, focused, Favourites \(Ctrl plus Shift plus O\)',      # 5
    r'Profile \d+ Profile, button, ',      # 5
    r'Settings and more \(Alt plus F\), button, ',      # 5
    r'Chat, button, focused, Copilot \(Ctrl plus Shift plus \.\)',      # 5
    r'Copilot menu, button, focused$',      # 5
))


def slug(address): return re.sub(r'[^a-z0-9]+', '-', re.sub(r'^https?://', '', address.lower())).strip('-')[:80] + '-' + hashlib.sha256(address.encode()).hexdigest()[:8]


def norm(title):
    """q3/measure.py's normal form of a title."""
    return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'\bdot\b', ' ', (title or '').lower().replace('​', ''))).strip()


# ---- the fleet's Tab walk: its first lap of the page (A11-610)

def outside_page(phrase): return any(pattern.match(phrase) for pattern in BROWSER_UI)


def control_name(phrase):
    """What a stop is called, before its role and states: the part of a phrase that stays when a control reads differently."""
    return phrase.split(', ')[0]


def lap_end(phrases):
    """Where the second lap of a walk of these phrases begins, or their number where it never comes round."""
    for start in range(1, len(phrases) - LAP_CONFIRM + 1):
        returned = control_name(phrases[start]) == control_name(phrases[0])      # a walk stuck on its second stop repeats too, and has not come back to anything
        if returned and phrases[start + 1:] == phrases[1:len(phrases) - start]: return start
    return len(phrases)


def first_lap(stops):
    """(first lap, what follows it, stops outside the page) of a Tab walk, each a list of (index in `stops`, phrase)."""
    inside, outside = [], []
    for index, phrase in enumerate(stops): (outside if outside_page(phrase) else inside).append((index, phrase))
    end = lap_end([phrase for _, phrase in inside])
    return inside[:end], inside[end:], outside


# ---- the predicted Tab walk: its first lap too (A11-965)

def predicted_lap_end(phrases):
    """Where the second lap of a walk of these phrases begins, read by the controls' names, or their number where it never comes round. A `level N` said first is not the name: it moves between laps. A frame's
    `document` stops are left out of the reading: which of them a lap has is the load's timing."""
    read = [(index, control_name(LEVEL_SAID_FIRST.sub('', phrase))) for index, phrase in enumerate(phrases) if phrase.split(', ')[1:2] != ['document']]
    names = [name for _, name in read]
    for start in range(LAP_CONFIRM, len(names) - LAP_CONFIRM + 1):
        if names[start:start + LAP_CONFIRM] != names[:LAP_CONFIRM]: continue
        length = min(start, len(names) - start)      # one lap against the next, never the walk against itself shifted: that is alike after any early return
        if difflib.SequenceMatcher(None, names[:length], names[start:start + length], autojunk=False).ratio() >= LAP_ALIKE: return read[start][0] - read[0][0]      # the second lap begins with the `document` stops the walk itself began with
    return len(phrases)


def predicted_lap(predicted, fleet_compared):
    """The first lap of a predicted walk, as (index in `predicted`, phrase) with the stops outside the page left out. The whole walk where the fleet's compared stops come round by the same rule: they hold more
    than one lap by it, and a cut would make misses of the rest."""
    if predicted_lap_end(fleet_compared) < len(fleet_compared): return list(enumerate(predicted))
    inside = [(index, phrase) for index, phrase in enumerate(predicted) if not outside_page(phrase)]
    return inside[:predicted_lap_end([phrase for _, phrase in inside])]


def cut_to_first_lap(channels, fleet_compared):
    """A passive run's lists with its Tab walk cut as `predicted_lap` cuts it."""
    return {**channels, 'stops': [phrase for _, phrase in predicted_lap(channels['stops'], fleet_compared)]}


# ---- what each side said, as lists per channel

# What Edge writes after a page's title in its window's: how many other tabs are open, then the profile and the browser's name. The zero-width space is Edge's own, so a page's own "... - Microsoft Edge" is kept (A11-914).
WINDOW_SUFFIX = re.compile(r'(?: and \d+ more pages?)?(?: - Profile \d+)? - Microsoft\u200b Edge\Z')


def page_title(window_title): return WINDOW_SUFFIX.sub('', window_title or '')


def last_mark(capture, event):
    """The capture's last diagnostic mark of this event, or None. A recovered capture can hold the discarded attempt's marks before the last attempt's (A11-865)."""
    return next((e for e in reversed(capture.get('diagnostics', [])) if e.get('event') == event), None)


def fleet_channels(record):
    """The oracle's lists, or None if the capture did not succeed."""
    cap = (record or {}).get('capture') or {}
    if (record or {}).get('status') != 200 or cap.get('error') or 'structure' not in cap: return None
    interaction, typed = cap.get('interaction') or {}, (cap.get('interaction') or {}).get('typedFeedback') or {}
    title = page_title((last_mark(cap, 'documentReady') or {}).get('title'))
    out = {'title': [title] if title else [], 'stops': list(interaction.get('focusOrder') or []), 'field': [typed['focusBefore']] if typed.get('typed') and typed.get('focusBefore') else [],
           'typed': (typed.get('echoed') or '').split() if typed.get('typed') else []}
    out.update({ch: list(cap['structure'].get(ch, [])) for ch in LISTS})
    return out


def fleet_census(record):
    census = last_mark((record or {}).get('capture') or {}, 'structureCensus')
    return None if census is None else {k: census.get(k) for k in ('heading', 'link')}


def left_open(record):
    """The disclosures not shown closed when the capture's Tab walk started, or None where the record says nothing of them, which is not the same as none."""
    observed = ((record or {}).get('capture') or {}).get('observed') or {}
    return (observed.get('focusOrder') or {}).get('leftOpen')


def pressed_open(record):
    """The controls the fleet's probe pressed that then read `expanded`, by name and role and once each (A11-620): all that a capture of protocol 24 says of what its sweep opened, since it has no `leftOpen`. An entry of
    `interaction.stateChanges` is the control that was pressed and `after`, the control that had the focus once the press was made (screenreader-worker's `probeDisclosure`): the press opened something when `after`
    says `expanded` and not `collapsed`, whatever its role. A combo box that Enter only focused reads `collapsed` (A11-601), and a tool tip or a menu item that took the focus says neither. The probe closes
    most of what it opens before the Tab walk (round three: 26 of the 40 controls the first captures pressed read `collapsed` in their own walk), so this says what was open while the sweep read its lists, and not what the walk found."""
    if ((((record or {}).get('capture') or {}).get('environment') or {}).get('captureProtocol') or 0) >= 25: return []      # a later protocol says what was left open (`leftOpen`) and is read from that
    changes = ((((record or {}).get('capture') or {}).get('interaction') or {}).get('stateChanges'))
    found = {}
    for change in changes if isinstance(changes, list) else []:
        after = change.get('after') if isinstance(change, dict) else None
        parts = after.split(', ') if isinstance(after, str) else []
        if EXPANDED in parts and COLLAPSED not in parts:
            heard = parts[:min(parts.index(word) for word in (FOCUSED, EXPANDED) if word in parts)]      # what is said before the focus and the state: the name and the role
            found[', '.join([*heard, EXPANDED])] = True
    return list(found)


def unfinished_sweeps(record):
    """{list: {prev, next}} of the fleet capture's lists whose sweep gave up on its own limit (A11-712): `prev` or `next` of `observed.<list>.stop` is `cap` or `deadline`. A record that says nothing of a list's stop
    (an absent `observed` or `stop`, or a stop that is no pair) says nothing of it."""
    observed = ((record or {}).get('capture') or {}).get('observed')
    found = {}
    for ch in LISTS:
        entry = observed.get(ch) if isinstance(observed, dict) else None
        stop = entry.get('stop') if isinstance(entry, dict) else None
        if isinstance(stop, dict) and any(stop.get(way) in SWEEP_LIMITS for way in ('prev', 'next')): found[ch] = {'prev': stop.get('prev'), 'next': stop.get('next')}
    return found


def failed_probes(capture):
    """{`observed` entry: {step, message}} of every probe of a capture that an error of ours stopped (A11-1122): those that fill a channel, and those that fill none, such as the press walk's `stateChanges`."""
    observed = (capture or {}).get('observed')
    if not isinstance(observed, dict): return {}
    return {name: entry['failed'] for name, entry in observed.items() if isinstance(entry, dict) and entry.get('failed')}


def failed_channels(record):
    """{channel: {step, message}} of the fleet capture's channels whose probe an error of ours stopped."""
    probes = failed_probes((record or {}).get('capture'))
    return {ch: probes[name] for ch, name in OBSERVED.items() if name in probes}


def budget_sweeps(record, plan):
    """{list: {prev, next}} of the fleet capture's lists whose sweep ended `budget` in either direction and gave up on no limit of its own (A11-805), where the record has a step plan. Such a list is compared with the walk
    made under the same plan (`followed_lists`); a record with no plan says nothing of it, and is compared as it always was."""
    observed = ((record or {}).get('capture') or {}).get('observed')
    found = {}
    for ch in LISTS if plan else ():
        entry = observed.get(ch) if isinstance(observed, dict) else None
        stop = entry.get('stop') if isinstance(entry, dict) else None
        ways = [stop.get(way) for way in ('prev', 'next')] if isinstance(stop, dict) else []
        if BUDGET in ways and not any(way in SWEEP_LIMITS for way in ways): found[ch] = {'prev': stop.get('prev'), 'next': stop.get('next')}
    return found


def left_open_reason(phrases):
    named, more = '; '.join(phrases[:PHRASES_NAMED]), len(phrases) - PHRASES_NAMED
    return f"the fleet's form-field sweep left {len(phrases)} disclosure(s) not shown closed: {named}" + (f' and {more} more' if more > 0 else '')


def pressed_open_reason(phrases):
    named, more = '; '.join(phrases[:PHRASES_NAMED]), len(phrases) - PHRASES_NAMED
    return f"the fleet's form-field sweep pressed {len(phrases)} disclosure(s) open before it read its lists: {named}" + (f' and {more} more' if more > 0 else '')


def blank_load(utterances):
    """Whether a load announced an empty document ("document, blank"). A page can answer with one first and load itself again (caselaw.nationalarchives.gov.uk's bot check, HTTP 202, A11-583): the page that was
    walked, and that the fleet's capture read, is the one after it."""
    return utterances[:2] == ['document', 'blank']


def planned_lists(prediction, plan):
    """The lists of the walk a prediction made under `plan` (A11-805), or None where its sweep holds none, one that failed, or one made under another plan: a walk of other lengths is not the fleet's."""
    planned = (chosen_sweep(prediction) or {}).get('planned') if prediction else None
    if not isinstance(planned, dict) or planned.get('error') or planned.get('plan') != plan or not isinstance(planned.get('lists'), dict): return None
    return planned['lists']


def followed_lists(budgeted, plan, predictions):
    """{list: [its planned list in each of `predictions`]} for the `budget` lists that every run has a walk of under the record's plan, and whose forward walk after the stop is one the model makes. The others are not compared."""
    runs = [planned_lists(run, plan) for run in predictions]
    return {ch: [r[ch] for r in runs] for ch, stops in budgeted.items() if all(r is not None and ch in r for r in runs) and sweep_plans.walks_forward(plan, ch, stops)}


def budget_walks(record, predictions, counted):
    """(the oracle's lists that ended on `budget` and are compared, those of them every run has a walk of under the record's plan with that walk's lists in each run): the lists A11-805 compares with the walk the fleet made."""
    plan = sweep_plans.step_plan(record)
    budgeted = {ch: stops for ch, stops in budget_sweeps(record, plan).items() if counted(ch)}
    return budgeted, followed_lists(budgeted, plan, predictions)


def sweep_order(record):
    """The lists in the order the record's worker swept them, by its `sweep` marks, and [] where it has none. The order has changed between workers, so it is read from the record (A11-1236)."""
    marks = (((record or {}).get('capture') or {}).get('diagnostics')) or []
    lists = {label: ch for ch, label in sweep_plans.LABELS.items()}
    return list(dict.fromkeys(lists[m['type']] for m in marks if m.get('event') == 'sweep' and m.get('type') in lists))


def read_after_a_press(channels, order):
    """Those of `channels` (`READ_AFTER_A_PRESS`, `READ_WHILE_OPEN`) that a sweep in `order` read from its first press on: the sweep presses while it reads the form fields, so what it swept before them was read of the page as loaded.
    All of them where `order` does not say when the form fields were read."""
    before = order[:order.index('formFields')] if 'formFields' in order else []
    return [ch for ch in channels if ch not in before]


def moved_walks(record, plan, predictions, counted):
    """{list: [its planned list in each of `predictions`]} for the `CONTAINER_LISTS` the fleet walked after an earlier walk stopped on `budget`, where their own walk did not (A11-909): each is compared with the walk the fleet
    made, under its plan. The landmarks are walked from where the headings left the caret; the lists and frames from the top (screenreader-worker `anchorFirst`, sweep.structure_sweep). A list is left out, and compared as it always was,
    where an earlier `budget` walk went on in a way the model does not make, its own walk gave up on a limit, any run holds no walk of the plan, or the record has no plan."""
    stopped = budget_sweeps(record, plan)
    order = sweep_order(record)
    unfinished = unfinished_sweeps(record)
    runs = [planned_lists(run, plan) for run in predictions]
    moved = {}
    for ch in CONTAINER_LISTS:
        walks = order if ch in order else LISTS
        earlier = [walk for walk in walks[:walks.index(ch)] if walk in stopped]
        if not earlier or not counted(ch) or ch in stopped or ch in unfinished: continue
        if not all(sweep_plans.walks_forward(plan, walk, stopped[walk]) for walk in earlier): continue
        if all(run is not None and ch in run for run in runs): moved[ch] = [run[ch] for run in runs]
    return moved


FIELD_REACHED = ('clicked', 'focused')      # what a walk's `test-field.json` says where it got to its field (sample-suite/tests/corpus/field.ts)
TEXT_FIELD_ROLES = ('textField', 'searchBox', 'textFieldWithComboBox', 'spinButton')      # the runtime's text fields (middleware/runtime/node_facts.py `TEXT_FIELDS`)


def reached_text_field(prediction, last_move):
    """Whether `last_move` is the walk's click on its field where nothing was echoed, as on a read-only box (A11-956): the walk says it reached its field, and the move is to a text field. It reads no words."""
    return prediction.get('fieldReached') in FIELD_REACHED and (last_move.get('node') or {}).get('role') in TEXT_FIELD_ROLES


def passive_channels(prediction):
    """The predicted lists from a test's `predicted-nvda-speech.json`, and the census of the tree it swept."""
    speech = prediction['predictedSpeech']
    every_load = [s for s in speech if s['cause'] == 'load']
    loads = [s for s in every_load if not blank_load(s['utterances'])] or every_load      # a page that only ever was empty keeps what it said, and is not comparable
    first_typed = next((i for i, s in enumerate(speech) if s['cause'] == 'typed'), None)
    focus = [s for i, s in enumerate(speech) if s['cause'] == 'focus' and (first_typed is None or i < first_typed)]
    ends_on_field = bool(focus) and (first_typed is not None or reached_text_field(prediction, focus[-1]))
    field = focus.pop() if ends_on_field else None      # the click that put the focus in the text field is the last move before the typing (the last of all where nothing was echoed), and is not a stop of the walk
    sweep = chosen_sweep(prediction)
    out = {'title': [re.sub(r',? document$', '', loads[0]['utterances'][0])] if loads else [], 'stops': [s.get('repeatFocus', s['text']) for s in focus],
           'field': [field.get('repeatFocus', field['text'])] if field else [], 'typed': [s['text'] for s in speech if s['cause'] == 'typed']}
    out.update({ch: list(((sweep or {}).get('lists') or {}).get(ch, [])) for ch in LISTS})
    return out, ((sweep or {}).get('census') or None)


def prediction_of(attachments):
    """A walk's prediction from its test's attachments, with `bannerDismissed` where the walk says it dismissed a banner first, and with `fieldReached`, how it says it got to the field it types into."""
    prediction = own_page.with_walk_note(attached(attachments['predicted-nvda-speech.json']), attachments)
    if 'banner-dismissed.json' in attachments: prediction['bannerDismissed'] = attached(attachments['banner-dismissed.json'])['button']
    if 'test-field.json' in attachments: prediction['fieldReached'] = attached(attachments['test-field.json']).get('reached')
    return prediction


def corpus_tests(report):
    """(address, test) of each corpus test of a Playwright JSON report."""
    def walk(suite):
        for inner in suite.get('suites', []): yield from walk(inner)
        for spec in suite.get('specs', []):
            m = re.match(r'keyboard walk of (\S+)$', spec['title'])
            if m: yield from ((m.group(1), test) for test in spec['tests'])
    yield from walk({'suites': report['suites']})


def over_limit_pages(report):
    """{address: the `overLimit` mark} of the corpus tests whose page was over its memory limit (sample-suite/tests/corpus/memory.ts, A11-1057), whatever speech the page left."""
    found = {}
    for address, test in corpus_tests(report):
        att = {a['name']: a for a in (test['results'] or [{}])[-1].get('attachments', [])}
        mark = attached(att['test-memory.json']).get('overLimit') if 'test-memory.json' in att else None
        if mark: found[address] = mark
    return found


def passive_predictions(report):
    """{address: prediction} for the corpus tests of a Playwright JSON report. A walk that dismissed a consent banner first (sample-suite/tests/banner) says so in `bannerDismissed`, the button it pressed."""
    found = {}
    for address, t in corpus_tests(report):
        att = {a['name']: a for a in t['results'][-1]['attachments']}
        if 'predicted-nvda-speech.json' not in att: continue
        prediction = prediction_of(att)
        if 'status' in t['results'][-1]: prediction['finished'] = t['results'][-1]['status'] == 'passed'      # as round.py's `unfinished` reads it; a report that does not say leaves it unsaid, which is finished
        if address in found and ('bannerDismissed' in prediction) != ('bannerDismissed' in found[address]):
            raise ValueError(f'{address} is walked both with its banner dismissed and without: measure the report of one project')
        found[address] = prediction
    return found


# ---- comparing two lists

def alignment(oracle, predicted):
    """(pairs, gaps): `pairs` are (i, j) with oracle[i] == predicted[j], in order, a longest order-preserving matching; `gaps` are the (i1, i2, j1, j2) stretches between consecutive pairs (and before the first, after the last)
    where something is unmatched on either side. Exact, and a function of the two lists: a match is taken as early as a longest matching allows, else the oracle element is stepped past."""
    n, m = len(oracle), len(predicted)
    head = common_head(oracle, predicted)
    tail = common_head(oracle[head:][::-1], predicted[head:][::-1])
    middle = longest_pairs(oracle[head:n - tail], predicted[head:m - tail])
    pairs = [(k, k) for k in range(head)] + [(head + i, head + j) for i, j in middle] + [(n - tail + k, m - tail + k) for k in range(tail)]
    return pairs, gaps_between(pairs, n, m)


def common_head(a, b):
    """How many elements the two lists begin with in common."""
    k = 0
    while k < min(len(a), len(b)) and a[k] == b[k]: k += 1
    return k


def longest_pairs(a, b):
    """A longest order-preserving matching of `a` and `b` by equality, as (i, j) pairs: a suffix table of lengths, then a forward walk with the fixed tie-break."""
    rows, cols = len(a), len(b)
    d = [[0] * (cols + 1) for _ in range(rows + 1)]
    for i in range(rows - 1, -1, -1):
        row, below = d[i], d[i + 1]
        for j in range(cols - 1, -1, -1):
            row[j] = below[j + 1] + 1 if a[i] == b[j] else max(below[j], row[j + 1])
    pairs, i, j = [], 0, 0
    while i < rows and j < cols:
        if a[i] == b[j] and d[i][j] == d[i + 1][j + 1] + 1: pairs.append((i, j)); i += 1; j += 1
        elif d[i + 1][j] >= d[i][j + 1]: i += 1
        else: j += 1
    return pairs


def gaps_between(pairs, n, m):
    """The (i1, i2, j1, j2) stretches of two lists of lengths n and m that no pair covers, where either side has something."""
    gaps, i, j = [], 0, 0
    for pi, pj in pairs + [(n, m)]:
        if pi > i or pj > j: gaps.append((i, pi, j, pj))
        i, j = pi + 1, pj + 1
    return gaps


def matching(oracle, predicted):
    """(indexes of oracle units in the longest order-preserving matching, {index: the predicted unit that stands in its place}). Inside a gap the n-th unmatched oracle unit is paired with the n-th unmatched predicted one."""
    pairs, gaps = alignment(oracle, predicted)
    stands = {}
    for i1, i2, j1, j2 in gaps:
        if j1 == j2: continue       # nothing stands there: an unmatched unit with no predicted one beside it has no entry
        for k in range(i2 - i1): stands[i1 + k] = predicted[j1 + k] if j1 + k < j2 else None
    return {i for i, _ in pairs}, stands


AGREED, ORDER, MISS = 'agreed', 'order', 'miss'


def stop_order(oracle, predicted):
    """For each oracle index of a Tab walk, (AGREED, None), (ORDER, the predicted index it is paired with) or (MISS, None): a stop that is on both sides but out of place is an `order` unit, one per moved stop (A11-755).
    The pairs of the longest matching are in place; an oracle stop it leaves out is paired with the nearest free predicted stop of the same phrase; the stop it was exchanged with, which the matching kept, is out of place as well."""
    partner = dict(alignment(oracle, predicted)[0])
    moved = pair_by_phrase(oracle, predicted, partner)
    moved |= swapped_with(partner, moved)
    moved = {i for i in moved if partner[i] != i}      # a stop that stands where it stood is never moved, whatever the matching left out around it
    return [(ORDER, partner[i]) if i in moved else (AGREED, None) if i in partner else (MISS, None) for i in range(len(oracle))]


def pair_by_phrase(oracle, predicted, partner):
    """Pairs, into `partner`, each oracle stop the matching left out with the nearest free predicted stop of the same phrase (the earlier on a tie); the oracle indexes it paired."""
    free = collections.defaultdict(list)
    taken = set(partner.values())
    for j, text in enumerate(predicted):
        if j not in taken: free[text].append(j)
    paired = set()
    for i, text in enumerate(oracle):
        if i in partner or not free[text]: continue
        j = min(free[text], key=lambda c: (abs(c - i), c))
        free[text].remove(j); partner[i] = j; paired.add(i)
    return paired


def swapped_with(partner, moved):
    """The in-place paired oracle indexes that a moved stop was exchanged with, which the longest matching keeps and so hides: the stop that stood just after the moved one among the in-place stops of the oracle and stands just before it
    among those of the predicted list, or the other way round. A stop that only has moved stops around it is not one."""
    in_place = sorted((i, j) for i, j in partner.items() if i not in moved)      # in order on both sides
    by_oracle, by_predicted = [i for i, _ in in_place], sorted(j for _, j in in_place)
    oracle_of = {j: i for i, j in in_place}
    swapped = set()
    for i in moved:
        o, p = bisect.bisect_left(by_oracle, i), bisect.bisect_left(by_predicted, partner[i])
        next_in_oracle, previous_in_oracle = (by_oracle[o] if o < len(by_oracle) else None), (by_oracle[o - 1] if o else None)
        previous_in_predicted, next_in_predicted = (oracle_of[by_predicted[p - 1]] if p else None), (oracle_of[by_predicted[p]] if p < len(by_predicted) else None)
        if next_in_oracle is not None and next_in_oracle == previous_in_predicted: swapped.add(next_in_oracle)
        if previous_in_oracle is not None and previous_in_oracle == next_in_predicted: swapped.add(previous_in_oracle)
    return swapped


def compare(channel, oracle, predicted):
    if channel == 'title': oracle, predicted = [norm(x) for x in oracle], [norm(x) for x in predicted]
    matched, stands = matching(oracle, predicted)
    rows = [{'channel': channel, 'i': i, 'expected': text, 'predicted': text if i in matched else stands.get(i), 'ok': i in matched, 'shape': list(shape_of(text))} for i, text in enumerate(oracle)]
    if channel == 'stops':
        for row, (state, j) in zip(rows, stop_order(oracle, predicted)):
            if state == ORDER: row.update(ok=False, predicted=predicted[j], order=j)
            elif state == AGREED and not row['ok']: row.update(ok=True, predicted=row['expected'])      # in the same place on both sides, though the matching left it out
    return rows


def level_moved(expected, predicted):
    """Whether two different phrases, each as its parts, are of such an item and say the same with `level N` somewhere else."""
    def split_level(parts): return [p for p in parts if LEVEL.match(p)], [p for p in parts if not LEVEL.match(p)]
    if 'heading' in expected: return False      # a heading's level is its own, and stands where it is
    return bool(LEVEL_ROLES & set(expected)) and split_level(expected) == split_level(predicted)


def classify(row):
    """The cause of a miss where a rule with evidence names one (q3/measure.py's `classify`, which is this ticket's too); anything else is `unexplained`."""
    e, q = row['expected'], row['predicted']
    if 'order' in row: return 'order'
    if 'Unlabelled graphic' in e or 'To get missing image descriptions' in e: return 'prompt'
    if q is None: return 'no counterpart'
    te, tq = [t.strip() for t in e.split(',')], [t.strip() for t in q.split(',')]
    if te != tq and ([t for t in te if t != 'visited'] == [t for t in tq if t != 'visited'] or level_moved(te, tq)): return 'history'
    ce, cq = collections.Counter(te), collections.Counter(tq)
    oe, oq = list((ce - cq).elements()), list((cq - ce).elements())
    if any('(not supported)' in t for t in oe + oq) or ('English' in oe and not oq): return 'language'
    return 'unexplained'


def comparable(fleet_rec, fleet_c, passive_c, passive_census):
    """Whether the page was the same page on both sides: its title, and its heading and link counts."""
    problems = {}
    ft, pt = norm((fleet_c['title'] or [''])[0]), norm((passive_c['title'] or [''])[0])
    if ft and pt and ft[:25] not in pt and pt[:25] not in ft: problems['title'] = (ft[:40], pt[:40])
    fc = fleet_census(fleet_rec)
    if fc and passive_census:
        for k in ('heading', 'link'):
            if fc.get(k) is not None and fc[k] != passive_census.get(k): problems[k] = (fc[k], passive_census.get(k))
    return problems


def tree_source_of(runs):
    """The one tree source every prediction of every run was made from (`treeSource` in `predicted-nvda-speech.json`), or None if there is no prediction. A set of runs that mixes sources is refused:
    a figure for 'the extension' that holds a test the DevTools port read would be neither (A11-229)."""
    sources = {p.get('treeSource') for run in runs for p in run.values()}
    if len(sources) > 1: raise ValueError(f'the passive runs mix tree sources ({", ".join(sorted(str(x) for x in sources))}): a figure is for one source')
    return next(iter(sources), None)


def second_reading(fleet, runs):
    """The same inputs with the second fleet capture as the first and the second passive run as the first."""
    return {k: v[::-1] for k, v in fleet.items()}, runs[::-1]


LOAD_DID_NOT_END = "the page's load did not end"


def compared_status(banner, walks_left_open, walks_pressed_open=(None, None), load_did_not_end=False, order=()):
    """The status of a page whose two readings can be set beside each other: `comparable`, or `other page state`, saying both states, when the banner was open on one side only, or when `load_did_not_end`, a
    fleet capture's page having not finished loading (A11-967). `walks_left_open` is each
    fleet capture's `left_open`: where the first one's is not empty, `setAside` names the channels read after the sweep pressed a disclosure. A capture that says nothing of it (protocol 24) has only what it
    pressed (`walks_pressed_open`, `pressed_open`, A11-620), and `setAside` is then the sweep's lists. `order` is the first capture's `sweep_order`, which says what of either was read before the press. `reason` says each thing that set units aside."""
    status = {'status': 'comparable', 'unstable': [], 'bannerState': banner, 'leftOpen': {'fleet': walks_left_open}}
    fleet, passive, reasons = banner['fleet'][0], banner['passive'][0], []
    if banner_state.differ(fleet, passive):
        status['status'] = banner_state.OTHER_PAGE_STATE
        reasons.append(f"the banner was {fleet['state']} for the fleet and {passive['state']} for the passive browser")
    if load_did_not_end:
        status['status'] = banner_state.OTHER_PAGE_STATE
        reasons.append(LOAD_DID_NOT_END)
    if walks_left_open[0]:
        status['setAside'] = read_after_a_press(READ_AFTER_A_PRESS, order)
        reasons.append(left_open_reason(walks_left_open[0]))
    elif walks_left_open[0] is None and walks_pressed_open[0] and status['status'] == 'comparable':      # a page whose whole reading is set aside for its banner has nothing more to say of its lists
        status['pressedOpen'] = {'fleet': list(walks_pressed_open)}
        status['setAside'] = read_after_a_press(READ_WHILE_OPEN, order)
        reasons.append(pressed_open_reason(walks_pressed_open[0]))
    if reasons: status['reason'] = '; '.join(reasons)
    return status


def asked_of_nvda(channel, record, walk, rows, predicted):
    """The part of Foresay's list that NVDA was asked for too (A11-1299): what Foresay said past that has no key of the capture's to answer it. No `field` or `typed` where the capture typed
    nothing. Of the Tab walk, unless the capture's came round (a second lap, or the browser's own controls), no stop after the last one a row names."""
    if channel in TYPED_AFTER_THE_WALK: return predicted if ((record['capture'].get('interaction') or {}).get('typedFeedback') or {}).get('typed') else []
    if channel != 'stops' or walk.second_lap or walk.outside: return predicted
    named, end = collections.Counter(r['predicted'] for r in rows if r['predicted'] is not None), 0
    for at, phrase in enumerate(predicted):
        if named[phrase]: named[phrase] -= 1; end = at + 1
    return predicted[:end]


def extra_speech(channel, record, walk, rows, predicted):
    """{words, phrases, wordsUnasked, phrasesUnasked} of every phrase of Foresay's that stands against no unit (A11-1299), or None where every one does. The `Unasked` counts are those of them that the capture pressed no key
    for (`asked_of_nvda`), and are among the others, not added to them."""
    every = said_against_none(channel, rows, predicted)
    if not every: return None
    asked = said_against_none(channel, rows, asked_of_nvda(channel, record, walk, rows, predicted)) or {'words': 0, 'phrases': 0}
    return {**every, 'wordsUnasked': every['words'] - asked['words'], 'phrasesUnasked': every['phrases'] - asked['phrases']}


def said_against_none(channel, rows, predicted):
    """{words, phrases} of the predicted phrases that no row of `compare` names, equal to its unit or standing in its place, or None where every one does. A row is a unit of the fleet's, so these have none (A11-1299)."""
    if channel == 'title': predicted = [norm(x) for x in predicted]
    left = collections.Counter(predicted) - collections.Counter(r['predicted'] for r in rows if r['predicted'] is not None)
    return {'words': sum(len([w for w in phrase.split() if w.strip(',')]) * n for phrase, n in left.items()), 'phrases': sum(left.values())} if left else None


class FleetWalk:
    """One capture's Tab walk, split into what is compared and what is not."""

    def __init__(self, stops):
        self.lap, self.second_lap, self.outside = first_lap(stops)
        self.not_reached = []

    def phrases(self): return [phrase for _, phrase in self.lap]

    def reached_by(self, predicted):
        """How many stops of the lap a test that did not finish got to: the predicted stops, or more where the last stop matched in the matching is further on."""
        matched, _ = matching(self.phrases(), predicted)
        return max(len(predicted), max(matched, default=-1) + 1)

    def stop_at(self, cut):
        """Keep the first `cut` stops of the lap, and the rest as not reached."""
        self.lap, self.not_reached = self.lap[:cut], self.lap[cut:]

    def numbered_as_recorded(self, rows):
        """`rows` of `compare` over the lap, with each `i` the stop's index in the record's `focusOrder`."""
        return [{**row, 'i': self.lap[row['i']][0]} for row in rows]

    def left_out(self):
        """{kind: stops} of what is not compared."""
        return {'outside-page': self.outside, 'second-lap': self.second_lap, 'not-reached': self.not_reached}


def left_out_row(address, kind, stable, channel, i, phrase):
    """The row of one unit that is in no figure. It is never agreed."""
    return {'address': address, 'kind': kind, 'stable': stable, 'channel': channel, 'i': i, 'expected': phrase, 'predicted': None, 'ok': False, 'shape': list(shape_of(phrase))}


def rows_left_out(address, walk, stable):
    """The rows listing a walk's stops that are in no figure, one for each, under the kind that says why. They are never agreed."""
    return [left_out_row(address, kind, stable, 'stops', i, phrase) for kind, stops in walk.left_out().items() for i, phrase in stops]


def rows_not_reached(address, channel, units, stable):
    """The rows listing the units of a channel that the walk's test never got to."""
    return [left_out_row(address, 'not-reached', stable, channel, i, phrase) for i, phrase in enumerate(units)]


TYPED_AFTER_THE_WALK = ('field', 'typed')      # the corpus test types only once its walk is done


def never_reached(channels, predicted, finished):
    """The channels of the oracle's units that a test which did not finish never got to: those typed after the walk, where the prediction has none of them."""
    if finished or any(predicted[ch] for ch in TYPED_AFTER_THE_WALK): return []
    return [ch for ch in TYPED_AFTER_THE_WALK if channels[ch]]


def as_far_as_both_went(channel, run1, run2, both_finished):
    """The two passive runs' lists in a channel, the Tab stops only as far as the shorter run went where either did not finish."""
    if channel != 'stops' or both_finished: return run1, run2
    shorter = min(len(run1), len(run2))
    return run1[:shorter], run2[:shorter]


def stop_where_the_test_did(walk, walk2, predicted_stops):
    """Cut the oracle capture's lap, and the second capture's at the same stop, where the prediction of a test that did not finish ended."""
    cut = walk.reached_by(predicted_stops)
    for each in (walk, walk2):
        if each: each.stop_at(cut)


def out_of_figure(walk, unreached_units):
    """{kind: how many} of what the figure leaves out of a page's Tab walk and of its `unreached_units` (`field` and `typed` lists never got to). `not-reached` is there only when it is not 0."""
    counts = {kind: len(stops) for kind, stops in walk.left_out().items() if kind != 'not-reached'}
    not_reached = len(walk.not_reached) + sum(len(units) for units in unreached_units)
    return {**counts, 'not-reached': not_reached} if not_reached else counts


def kind_of(page_state, fleet_differs, unfinished_sweep=False, probe_failed=False):
    """The kind of a unit of the fleet's first capture against the first passive run: `page-state` where the page was in another state on one side, `probe-failed` where an error of ours stopped the channel's probe (A11-1122; before
    `unfinished-sweep`, as a sweep that failed says nothing of its limits), `unfinished-sweep` where the fleet's sweep of its list gave up on
    a limit (A11-712; the whole list, so before a unit of it that `fleet-differs`), `fleet-differs` where the fleet's second capture does not agree on the unit (`aside` comes first, and has no fleet-against-fleet
    rows), else the figure's own."""
    return 'page-state' if page_state else 'probe-failed' if probe_failed else 'unfinished-sweep' if unfinished_sweep else 'fleet-differs' if fleet_differs else 'fleet-vs-passive'


SERVED_DIFFERENTLY = 'served by different code'


def served_status(address, captures, served):
    """What the two sides' identities say of a saved page (A11-941, served_by.py): None for a page at its live address, else {state, captures: [commit], reading: commit}. `captures` are the two fleet records; `served` is
    {captured: {address: {pass: identity}}, reading: {address: identity}, equal: pairs}."""
    if not address.startswith(served_by.SAVED_PAGE): return None
    captured, reading = served.get('captured', {}).get(address, {}), served.get('reading', {}).get(address)
    identities = [captured.get(str(k)) for k, record in enumerate(captures, 1) if record]
    state, commits = served_by.compare_sides(identities, reading, served.get('equal', set()))
    return {'state': state, 'captures': commits, 'reading': (reading or {}).get('commit')}


def rows_not_read(address, first, second, kind):
    """The rows of every unit of the fleet's first capture of a page that was not read (`kind` says why): no unit of it is agreed or missed, and all of them count against coverage. A stop past the first lap or on the browser's
    own toolbar keeps its own kind. `second` is the fleet's second capture, or None."""
    walk = FleetWalk(first['stops'])
    lists = {**first, 'stops': walk.phrases()}
    other = lists if second is None else {**second, 'stops': FleetWalk(second['stops']).phrases()}
    rows = rows_left_out(address, walk, True)
    for ch in CHANNELS:
        units = [left_out_row(address, kind, lists[ch] == other[ch], ch, i, phrase) for i, phrase in enumerate(lists[ch])]
        rows += walk.numbered_as_recorded(units) if ch == 'stops' else units
    return rows


def not_read_counts(first):
    """What the status of a page with no rows says of the fleet's first capture of it (A11-1299): strict agreement counts its units, and among the walks its Tab walk and lists that have any. Counted from the capture's lists,
    not from the rows of `rows_not_read`: a row needs its shape, and that needs NVDA's source, which a page with no rows has never needed."""
    return {'unitsNotRead': sum(len(first[ch]) for ch in CHANNELS), 'walksNotRead': sum(bool(first[ch]) for ch in ('stops', *LISTS))}


def measure(pages, fleet, passive_runs, include_unstable=False, tolerate_census=False, served=None, over_limit=None):
    """rows, per-page status. `fleet[slug] = [f1, f2]` records; `passive_runs = [{address: prediction}, {address: prediction}]`; `served` what each side was served (`served_status`); `over_limit` the pages that were
    over their memory limit in any run (`over_limit_pages`)."""
    rows, status = [], {}
    for address in pages:
        key = slug(address)
        f1, f2 = (fleet.get(key) or [None, None])[:2]
        c1, c2 = fleet_channels(f1), fleet_channels(f2)
        preds = [run.get(address) for run in passive_runs]
        passive = [passive_channels(run) if run else (None, None) for run in preds]
        p1, census1 = passive[0]
        p2 = passive[1][0] if len(passive) > 1 else None
        banner = banner_state.of_page(address, (c1, c2), [channels for channels, _ in passive], [(run or {}).get('bannerDismissed') for run in preds])      # recorded for every reading there is, compared or not
        if c1 is None: status[address] = {'status': 'no fleet reading', 'bannerState': banner}; continue
        if address in (over_limit or {}):
            status[address] = {'status': lost_pages.OVER_MEMORY, 'limitMb': over_limit[address].get('mb'), 'bannerState': banner}
            rows += rows_not_read(address, c1, c2, 'over-memory')
            continue
        unread = lambda: not_read_counts(c1)
        if p1 is None: status[address] = {'status': 'no passive reading', 'bannerState': banner, **unread()}; continue
        if not p1['title']: status[address] = {'status': 'no passive reading', 'why': 'nothing was predicted for the page: it was closed before the extension had read its tree', 'bannerState': banner, **unread()}; continue
        identity = served_status(address, (f1, f2), served or {})
        if identity and identity['state'] == 'different': status[address] = {'status': SERVED_DIFFERENTLY, 'servedBy': identity, 'bannerState': banner, **unread()}; continue
        reasons = list(dict.fromkeys(reason for run in preds if run for reason in own_page.not_a_reading(run)))      # the reading's own signals say so, whatever it would have scored (A11-1064, A11-1153)
        if reasons:
            contradicted = any(own_page.contradicts(run) for run in preds if run)
            status[address] = {'status': lost_pages.CONTRADICTS if contradicted else lost_pages.LOST_PART, 'reasons': reasons, 'bannerState': banner}
            rows += rows_not_read(address, c1, c2, 'contradicts-itself')
            continue
        problems = comparable(f1, c1, p1, census1)
        if problems and tolerate_census and set(problems) <= {'heading', 'link'}: problems = {}      # the counts differ by a few and the title is the page's: compared, and listed
        if problems: status[address] = {'status': 'not comparable', 'problems': {k: list(v) for k, v in problems.items()}, 'bannerState': banner, **unread()}; continue
        unloaded = any(load_state.load_state(record) == load_state.DID_NOT_END for record, channels in ((f1, c1), (f2, c2)) if channels is not None)      # a failed second capture is not read
        status[address] = compared_status(banner, [left_open(f1), left_open(f2)], [pressed_open(f1) or None, pressed_open(f2) or None], unloaded, sweep_order(f1))
        if identity: status[address]['servedBy'] = identity
        other = status[address]['status'] == banner_state.OTHER_PAGE_STATE
        kept = lambda ch: not (other or ch in status[address].get('setAside', ()))      # a list set aside for another reason keeps that kind
        failed, failed_second = failed_channels(f1), failed_channels(f2)
        counted = lambda ch: kept(ch) and ch not in failed
        for key, record in (('failedProbes', f1), ('failedProbesSecond', f2)):
            if probes := failed_probes((record or {}).get('capture')): status[address][key] = probes      # named whether or not the probe fills a channel
        unfinished = {ch: stops for ch, stops in unfinished_sweeps(f1).items() if counted(ch)}
        budgeted, followed = budget_walks(f1, [preds[0]] + ([preds[1]] if p2 is not None else []), counted)
        unfinished.update({ch: stops for ch, stops in budgeted.items() if ch not in followed})      # a `budget` list with no walk of the plan to be compared with is the fleet's partial walk of the page, as a `cap` or `deadline` one is
        moved = moved_walks(f1, sweep_plans.step_plan(f1), [preds[0]] + ([preds[1]] if p2 is not None else []), counted)
        walked = {**followed, **moved}      # the lists compared with the walk made under the fleet's plan
        p1 = {**p1, **{ch: lists[0] for ch, lists in walked.items()}}
        if p2 is not None: p2 = {**p2, **{ch: lists[1] for ch, lists in walked.items()}}
        if unfinished: status[address]['unfinishedSweeps'] = unfinished
        if followed: status[address]['plannedSweeps'] = {ch: budgeted[ch] for ch in followed}
        if moved: status[address]['movedSweeps'] = list(moved)      # their own walk did not stop on `budget`: an earlier one did
        finished = preds[0].get('finished', True)      # the oracle side's run; an input that does not say finished one that did
        both_finished = finished and (len(preds) < 2 or (preds[1] or {}).get('finished', True))
        walk, walk2 = FleetWalk(c1['stops']), FleetWalk(c2['stops']) if c2 is not None else None
        if not finished: stop_where_the_test_did(walk, walk2, p1['stops'])
        c1 = {**c1, 'stops': walk.phrases()}
        if c2 is not None: c2 = {**c2, 'stops': walk2.phrases()}
        p1 = cut_to_first_lap(p1, c1['stops'])
        if p2 is not None: p2 = cut_to_first_lap(p2, c1['stops'])
        unreached = [ch for ch in never_reached(c1, p1, finished) if kept(ch)]
        left_out = out_of_figure(walk, [c1[ch] for ch in unreached])
        if any(left_out.values()): status[address]['outOfFigure'] = left_out
        if not finished: status[address].update({'finished': False, 'notReachedFrom': walk.not_reached[0][0] if walk.not_reached else None})
        status[address]['extra'] = {}      # A11-1299: {list: what Foresay said that stands against none of NVDA's units}
        for ch in CHANNELS:
            aside = not kept(ch)
            sweep_unfinished = ch in unfinished
            probe_failed = ch in failed
            left_alone = sweep_unfinished or probe_failed      # kept out of the figure, with no rows of one run or capture against the other
            second = c2 is not None and ch not in failed_second
            run1, run2 = as_far_as_both_went(ch, p1[ch], p2[ch], both_finished) if p2 is not None else (p1[ch], None)
            stable_fleet = probe_failed or not second or c1[ch] == c2[ch]      # a channel we failed to read is not the page differing
            stable_passive = p2 is None or run1 == run2
            stable = stable_fleet and stable_passive
            if ch == 'stops': rows += rows_left_out(address, walk, stable)
            renumbered = walk.numbered_as_recorded if ch == 'stops' else list
            if not stable: status[address]['unstable'].append({'channel': ch, 'fleet': stable_fleet, 'passive': stable_passive})
            if ch in unreached: rows += rows_not_reached(address, ch, c1[ch], stable); continue
            if not stable and not include_unstable: continue
            against_fleet = renumbered(compare(ch, c1[ch], c2[ch])) if second and not aside and not left_alone else []
            differs = {r['i'] for r in against_fleet if not r['ok']}      # the units the fleet's two captures disagree on, by the same index as the unit's row against the passive run
            against_passive = compare(ch, c1[ch], p1[ch])
            if not (aside or left_alone) and (said := extra_speech(ch, f1, walk, against_passive, p1[ch])): status[address]['extra'][ch] = said
            for r in renumbered(against_passive): rows.append({'address': address, 'kind': kind_of(aside, r['i'] in differs, sweep_unfinished, probe_failed), 'stable': stable, **({'planned': True} if ch in followed else {}), **({'moved': True} if ch in moved else {}), **r})
            if aside or left_alone: continue
            for r in against_fleet: rows.append({'address': address, 'kind': 'fleet-vs-fleet', 'stable': stable, **r})
            if p2 is not None:
                for r in compare(ch, run1, run2): rows.append({'address': address, 'kind': 'passive-vs-passive', 'stable': stable, **r})
    for r in rows: r['class'] = 'agree' if r['ok'] else classify(r)
    return rows, status


# ---- the tables

def tally(rows, key):
    t = collections.OrderedDict()
    for r in rows:
        c = t.setdefault(key(r), [0, 0]); c[0] += r['ok']; c[1] += 1
    return t


def rate(ok, n): return f'{100 * ok / n:.1f}%' if n else 'n/a'


def fleet_differs_lines(rows, ok, n):
    """The two lines after the figure: the figure with the units the fleet's two captures disagree on counted too, and those units by page and channel (A11-621). The figure with them is the one before the rule."""
    differ = [r for r in rows if r['kind'] == 'fleet-differs']
    agreed = ok + sum(r['ok'] for r in differ)
    pages = collections.OrderedDict()
    for r in differ: pages.setdefault(r['address'], collections.Counter())[r['channel']] += 1
    lines = [f"with the {len(differ)} units the fleet's two captures disagree on counted too (fleet-differs, in no figure): {agreed} of {n + len(differ)} units agreed = {rate(agreed, n + len(differ))}"]
    lines += [f"  fleet-differs on {a}: " + ', '.join(f'{ch} {counts[ch]}' for ch in CHANNELS if counts[ch]) for a, counts in pages.items()]
    return '\n'.join(lines)


def pressed_open_units(rows, status):
    """The units kept under `page-state` only because the fleet's probe pressed a control open on a page that is otherwise compared (A11-620): the page stays `comparable`, and only its lists are set aside."""
    def pressed(address): return status.get(address, {}).get('status') == 'comparable' and 'pressedOpen' in status[address] and bool(status[address].get('setAside'))
    return [r for r in rows if r['kind'] == 'page-state' and pressed(r['address'])]


def pressed_open_lines(rows, status, ok, n):
    """The lines after the figure for the units a press set aside (A11-620): the figure with them counted too, and the units by page and channel. Nothing for a reading with none."""
    aside = pressed_open_units(rows, status)
    if not aside: return ''
    agreed = ok + sum(r['ok'] for r in aside)
    pages = collections.OrderedDict()
    for r in aside: pages.setdefault(r['address'], collections.Counter())[r['channel']] += 1
    lines = [f"figure with the {len(aside)} units set aside for controls the fleet's probe pressed open (page-state, in no figure) counted too: {agreed} of {n + len(aside)} units agreed = {rate(agreed, n + len(aside))}"]
    lines += [f"  pressed open on {a}: " + ', '.join(f'{ch} {counts[ch]}' for ch in CHANNELS if counts[ch]) for a, counts in pages.items()]
    return '\n'.join(lines)


def unfinished_sweep_lines(rows, ok, n):
    """The lines after the figure for the units of lists the fleet's sweep did not finish (A11-712): the figure with them counted too, and the units by page and channel with the stops. Nothing for a reading with none."""
    aside = [r for r in rows if r['kind'] == 'unfinished-sweep']
    if not aside: return ''
    agreed = ok + sum(r['ok'] for r in aside)
    pages = collections.OrderedDict()
    for r in aside: pages.setdefault(r['address'], collections.Counter())[r['channel']] += 1
    lines = [f"figure with the {len(aside)} units of lists the fleet's sweep did not finish (unfinished-sweep, in no figure) counted too: {agreed} of {n + len(aside)} units agreed = {rate(agreed, n + len(aside))}"]
    lines += [f"  unfinished sweep on {a}: " + ', '.join(f'{ch} {counts[ch]}' for ch in LISTS if counts[ch]) for a, counts in pages.items()]
    return '\n'.join(lines)


def failed_probe_lines(rows, ok, n):
    """The lines after the figure for the units of channels a probe of ours failed on (A11-1122): the figure with them counted too, and the units by page and channel. Nothing for a reading with none."""
    aside = [r for r in rows if r['kind'] == 'probe-failed']
    if not aside: return ''
    agreed = ok + sum(r['ok'] for r in aside)
    pages = collections.OrderedDict()
    for r in aside: pages.setdefault(r['address'], collections.Counter())[r['channel']] += 1
    lines = [f"figure with the {len(aside)} units of channels a probe of ours failed on (probe-failed, in no figure) counted too: {agreed} of {n + len(aside)} units agreed = {rate(agreed, n + len(aside))}"]
    lines += [f"  probe failed on {a}: " + ', '.join(f'{ch} {counts[ch]}' for ch in CHANNELS if counts[ch]) for a, counts in pages.items()]
    return '\n'.join(lines)


def failures_named(probes): return ', '.join(f"{name} ({v['step']}: {v['message']})" for name, v in probes.items())


def planned_sweep_lines(rows):
    """The line after the figure for the units of lists compared with the walk the fleet made under its step plan (A11-805): they are in the figure, and this says how many and how many agreed. Nothing for a reading with none."""
    planned = [r for r in rows if r['kind'] == 'fleet-vs-passive' and r.get('planned')]
    if not planned: return ''
    agreed = sum(r['ok'] for r in planned)
    return f"of those, {len(planned)} units are of lists the fleet's sweep stopped on its step budget, compared with Foresay's walk made under the same plan (planned): {agreed} agreed = {rate(agreed, len(planned))}"


def commits_text(identity):
    def short(commit): return (commit or 'an unknown commit')[:8]
    return f"the fleet was served by {', '.join(dict.fromkeys(map(short, identity['captures'])))} and the reading by {short(identity['reading'])}"


def served_lines(status):
    """How many compared saved pages have no recorded identity on a side, and how many were compared as a judged-equal pair (served_equal.json). Nothing where there are none."""
    states = collections.Counter(s['servedBy']['state'] for s in status.values() if s['status'] != SERVED_DIFFERENTLY and 'servedBy' in s)
    lines = []
    if states['unrecorded']: lines.append(f"{states['unrecorded']} saved page(s) compared with no record of what served them on a side")
    if states['judged equal']: lines.append(f"{states['judged equal']} saved page(s) compared as served the same by a judged pair (served_equal.json)")
    return lines


def report(rows, status, top=10, stable_only=True):
    rows = [r for r in rows if r.get('stable', True) or not stable_only]
    lines = []
    out = lines.append
    kinds = ('fleet-vs-passive', 'fleet-vs-fleet', 'passive-vs-passive')
    out(f"pages {len(status)}: " + ', '.join(f'{k} {v}' for k, v in collections.Counter(s['status'] for s in status.values()).items()))
    def not_compared(address): return f"{sum(r['kind'] == 'page-state' and r['address'] == address for r in rows)} units not compared"
    for a, s in status.items():
        if s['status'] == banner_state.OTHER_PAGE_STATE: out(f"  {s['status']}: {a}: {s['reason']}: {not_compared(a)}")
        elif s['status'] == SERVED_DIFFERENTLY: out(f"  {s['status']}: {a}: {commits_text(s['servedBy'])}: no unit compared")
        elif s['status'] != 'comparable': out(f"  {s['status']}: {a} {s.get('problems', '')}{'; '.join(s.get('reasons', []))}")
        else:
            if s.get('setAside'): out(f"  {', '.join(s['setAside'])} set aside on {a}: {s['reason']}: {not_compared(a)}")
            if s.get('movedSweeps'): out(f"  walked after an earlier sweep stopped on its step budget, and so compared with the walk made under the same plan, on {a}: {', '.join(s['movedSweeps'])}")
            if s.get('plannedSweeps'): out(f"  sweeps the fleet stopped on its step budget, compared with the walk made under the same plan, on {a}: " + ', '.join(f"{ch} ({v['prev']}/{v['next']})" for ch, v in s['plannedSweeps'].items()))
            if s.get('unfinishedSweeps'): out(f"  sweeps the fleet did not finish on {a}: " + ', '.join(f"{ch} ({v['prev']}/{v['next']})" for ch, v in s['unfinishedSweeps'].items()))
            if s.get('failedProbes'): out(f"  probes of ours that failed on {a}: {failures_named(s['failedProbes'])}")
            if s.get('failedProbesSecond'): out(f"  probes of ours that failed in the second fleet capture of {a}, which is not set beside the first there: {failures_named(s['failedProbesSecond'])}")
            if s['unstable']: out(f"  unstable channels on {a}: {', '.join(u['channel'] for u in s['unstable'])}")
        if s.get('outOfFigure'):
            unreached = s['outOfFigure'].get('not-reached', 0)
            out(f"  stops out of the figure on {a}: {s['outOfFigure']['outside-page']} outside the page (the browser's own UI), {s['outOfFigure']['second-lap']} after the walk's first lap"
                + (f', {unreached} not reached (the test ended before its walk did)' if unreached else ''))
    lines.extend(served_lines(status))
    main = [r for r in rows if r['kind'] == 'fleet-vs-passive']
    ranked = collections.Counter(' + '.join(r['shape']) for r in main).most_common()
    shapes = [s for s, _ in ranked[:top]]
    for title, key, order in (('by channel', lambda r: r['channel'], list(CHANNELS)), (f'by shape (the {top} commonest of the fleet\'s units)', lambda r: ' + '.join(r['shape']) if ' + '.join(r['shape']) in shapes else None, shapes)):
        out(f'\nagreement {title}: the passive predictions against the fleet / the fleet against itself / the passive runs against each other')
        tallies = {k: tally([r for r in rows if r['kind'] == k], key) for k in kinds}
        for label in order:
            cells = []
            for k in kinds:
                ok, n = tallies[k].get(label, [0, 0]); cells.append(f'{ok:>5} / {n:<5} {rate(ok, n):>6}')
            if tallies['fleet-vs-passive'].get(label, [0, 0])[1]: out(f'  {" | ".join(cells)}  {label or "(other shapes)"}')
    ok, n = sum(r['ok'] for r in main), len(main)
    out(f'\nall channels: {ok} of {n} units agreed = {rate(ok, n)}')
    out(fleet_differs_lines(rows, ok, n))
    pressed_lines = pressed_open_lines(rows, status, ok, n)
    if pressed_lines: out(pressed_lines)
    planned_line = planned_sweep_lines(rows)
    if planned_line: out(planned_line)
    unfinished_lines = unfinished_sweep_lines(rows, ok, n)
    if unfinished_lines: out(unfinished_lines)
    failed_lines = failed_probe_lines(rows, ok, n)
    if failed_lines: out(failed_lines)
    top_rows = [r for r in main if ' + '.join(r['shape']) in shapes]
    out(f'the {top} commonest shapes: {sum(r["ok"] for r in top_rows)} of {len(top_rows)} = {rate(sum(r["ok"] for r in top_rows), len(top_rows))}')
    out('\nmisses by cause (all channels): ' + ', '.join(f'{c} {v}' for c, v in collections.Counter(r['class'] for r in main if not r['ok']).most_common()))
    return '\n'.join(lines)


def main(argv):
    ap = argparse.ArgumentParser(); ap.add_argument('--fleet', required=True); ap.add_argument('--passive', nargs='+', required=True); ap.add_argument('--pages', required=True)
    ap.add_argument('--freeze'); ap.add_argument('--out'); ap.add_argument('--top', type=int, default=10)
    ap.add_argument('--served-jobs', help="the round's fleet-job.json, which says what served each capture of a saved page (A11-941)")
    ap.add_argument('--served-reading', help='the served.json of the reading, which says what served it')
    ap.add_argument('--second', action='store_true', help='read the second fleet capture as the oracle and the second passive run as the prediction (the first of each is the other way round): the spread of the figure between two readings of the same pages (A11-229)')
    ap.add_argument('--tolerate-census', action='store_true', help='compare a page whose title is the same but whose heading or link count differs (added after the first figure was taken)')
    ap.add_argument('--include-unstable', action='store_true', help='also compare a channel that is not the same in both fleet captures or in both passive runs (the first of each against the first), and report it as a second figure: added after the first figure was taken')
    a = ap.parse_args(argv)
    with open(a.pages) as f: pages = [p['url'] for p in json.load(f)['sample']]
    fleet = {}
    def load(path):
        if not os.path.exists(path): return None
        with open(path) as f: return json.load(f)
    for address in pages: fleet[slug(address)] = [load(os.path.join(a.fleet, f'{slug(address)}.f{k}.json')) for k in (1, 2)]
    reports = [load(p) for p in a.passive]
    runs = [passive_predictions(report) for report in reports]
    over_limit = {address: mark for report in reports for address, mark in over_limit_pages(report).items()}
    try: source = tree_source_of(runs)
    except ValueError as e: sys.exit(f'measure.py: {e}')
    if a.second:
        if len(runs) < 2: sys.exit('measure.py: --second needs two passive runs')
        fleet, runs = second_reading(fleet, runs)
    served = {'captured': served_by.captured_identities(a.served_jobs), 'reading': served_by.load_if_there(a.served_reading, {}), 'equal': served_by.equal_pairs()}
    rows, status = measure(pages, fleet, runs, a.include_unstable, a.tolerate_census, served, over_limit)
    text = f'tree source: {source or "none (no prediction)"}' + (', second fleet capture against second run' if a.second else '') + '\n' + report(rows, status, a.top)
    if a.include_unstable: text += '\n\n==== the same, with the channels that were not stable counted too (first fleet capture against first passive run) ====\n' + report(rows, status, a.top, stable_only=False)
    print(text)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, 'agreement.txt'), 'w') as f: f.write(text + '\n')
        with open(os.path.join(a.out, 'agreement.json'), 'w') as f: json.dump({'status': status, 'rows': rows}, f, indent=1, ensure_ascii=False)


if __name__ == '__main__': main(sys.argv[1:])
