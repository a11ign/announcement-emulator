"""Q3, the emulator's side: the fleet worker's structural sweep, driven through the emulator instead of through Guidepup and a real NVDA.

The procedure is a re-implementation of the worker's (screenreader-worker `src/capture-probes.mjs`: `sweepEveryStructuralType`, `collectByType`,
`sweepInDirection`, and `src/capture-pure.mjs`: `sweepStepFromSpeech`, `dedupeKey`), read at the release the fleet runs. It is not an import of
them (ADR 0045). What the comparison measures is the NVDA speech; the loop that asks for it must be the same loop, or a difference could be
the loop's.

One thing to hold on to: the worker does not record what NVDA said. It records what Guidepup logged for the key, and Guidepup (0.31.0,
`NVDAClient.js`) logs, for each action, ONLY THE FIRST `speak` message NVDA's Remote Access sent after the key (capture mode "initial", the
default; `CAPTURE_OPTIONS` is undefined in `capture-setup.mjs`); a message is the strings of one speech sequence, trimmed and with runs of
whitespace collapsed, joined with ", ". `phrase_of` does that over the sequences the emulator's speech spy saw.
"""
import re, time

MAX_SWEEP_STEPS = 250            # capture-probes.mjs
MAX_CONSECUTIVE_REPEATS = 25     # capture-pure.mjs
MIN_CONTROL_NAME_LEN = 3         # capture-pure.mjs: shorter is a stray key echo, not a control name
DEDUPE_KEY_LEN = 80
MAX_CONTAINER_DEPTH = 4
CONTAINER_PREFIX = re.compile(r"^(?:\w[\w\s'-]*[,\s]\s*)?(?:landmark|region|banner|navigation|main|complementary|content info|form|section|article),\s*", re.I)
EMBEDDED_CONTENT_ROLE = re.compile(r"(?:^|,\s*)(?:frame|embedded object)\s*(?:,|$)", re.I)      # probeKindFor: never operate a control inside embedded content
NO_MORE = re.compile(r"\bno (next|previous|more)\b", re.I)
JS_SPACE = r"[\s﻿]"        # what JavaScript's \s and String.trim() treat as white space beyond Python's


def js_trim(s): return re.sub(r"^%s+|%s+$" % (JS_SPACE, JS_SPACE), "", s)


def phrase_of(sequences):
    """Guidepup's logged phrase for one action: the first speak message, its strings trimmed and whitespace-run-collapsed, joined by ', '.
    Non-string items (speech commands) are skipped; an action with no speech logs ''."""
    if not sequences: return ""
    parts = [re.sub(r"%s{2,}" % JS_SPACE, " ", js_trim(x)) for x in sequences[0] if isinstance(x, str)]
    return ", ".join(parts)


def dedupe_key(phrase):
    key = str(phrase)
    for _ in range(MAX_CONTAINER_DEPTH):
        stripped = CONTAINER_PREFIX.sub("", key, count=1)
        if stripped == key: break
        key = stripped
    return key[:DEDUPE_KEY_LEN]


def sweep_step(entries, seen, prev, repeats=0):
    """sweepStepFromSpeech: did the last jump MOVE, and what was announced? Returns (stop, phrase, seen, repeats)."""
    if len(entries) < seen: return "channelReset", None, len(entries), repeats
    spoken = [js_trim(str(p)) for p in entries[seen:]]; spoken = [p for p in spoken if p]
    advanced = len(entries)
    if not spoken: return "silent", None, advanced, repeats
    phrase = spoken[-1]
    if NO_MORE.search(phrase): return "exhausted", None, advanced, repeats
    if phrase == prev:
        consecutive = repeats + 1
        return ("repeat", None, advanced, consecutive) if consecutive >= MAX_CONSECUTIVE_REPEATS else (None, phrase, advanced, consecutive)
    return None, phrase, advanced, 0


class Walker:
    """The worker's `nvda` object over an emulated session: one `perform` is one key and one entry in the phrase log."""
    def __init__(self, doc, driver):
        self.d = doc; self.driver = driver; self.log = []; self.errors = []; self.actions = 0

    def perform(self, key):
        i = len(self.driver.SPY.sequences)
        self.actions += 1
        try: self.d.quick_press(key)
        except BaseException as e:
            import traceback
            self.errors.append(f"{key}: {type(e).__name__}: {e}")
            if len(self.errors) <= 3: traceback.print_exc(limit=-4)
            self.log.append("")
            raise ActionError(self.errors[-1])
        self.log.append(phrase_of(self.driver.SPY.sequences[i:]))
        return self.log[-1]


class ActionError(Exception): pass


def sweep_in_direction(w, key, out, seen_keys, on_item, deadline, limit=MAX_SWEEP_STEPS, end_stop="cap", steps_taken=0, on_heard=None):
    """sweepInDirection. Returns {stop, steps, stopPhrase}. `limit` steps are taken at most, `steps_taken` of them already, and a direction that takes them all ends as `end_stop` (`step_limit`). `on_heard` is told of each element heard, one listed already too, with the number of rows listed by then; where it answers True the direction ends `met`."""
    prev, repeats, recoveries, seen = "", 0, 0, len(w.log)
    for i in range(steps_taken, limit):
        if time.time() > deadline: return {"stop": "deadline", "steps": i, "stopPhrase": prev}
        try:
            w.perform(key)
            stop, phrase, seen, repeats = sweep_step(w.log, seen, prev, repeats)
        except ActionError as e:
            return {"stop": "error", "steps": i, "stopPhrase": prev, "error": str(e)}
        if stop == "silent":      # the emulator is synchronous: speech that has not arrived by now will not (Guidepup's late-speech retries have nothing to wait for)
            return {"stop": "silent", "steps": i, "stopPhrase": prev}
        if stop: return {"stop": stop, "steps": i, "stopPhrase": prev}
        prev = phrase
        if len(phrase) < MIN_CONTROL_NAME_LEN:      # a key echo: focus mode. The worker's remedies: Escape, then moveToContainingBrowseModeDocument
            recoveries += 1
            if recoveries > 2: return {"stop": "focusModeStuck", "steps": i, "stopPhrase": phrase}
            if recoveries == 1:
                try: w.perform("escape")
                except ActionError: pass
            prev = ""
            continue
        k = dedupe_key(phrase)
        if k not in seen_keys:
            seen_keys.add(k); out.append(phrase)
            if on_item: on_item(phrase)
        if on_heard and on_heard(phrase, len(out)): return {"stop": "met", "steps": i + 1}
    return {"stop": end_stop, "steps": limit}


def collect_by_type(w, prev_key, next_key, label, deadline, on_item=None, leaf_walk=False, plan=None):
    """One type's two walks. The old walk (`leaf_walk` off, which the q3 tools read captures of older protocols with): back from wherever the caret is, then forward over the whole page.
    With `leaf_walk` the walk of protocol 30 and after (`walk_sweep`), which a step `plan` (A11-805) bounds as the fleet's was."""
    out, seen_keys = [], set()
    if leaf_walk: p, n, extra = walk_sweep(w, label, prev_key, next_key, out, seen_keys, on_item, deadline, plan)
    else:
        p = sweep_in_direction(w, prev_key, out, seen_keys, on_item, deadline); extra = {"prevCount": len(out)}
        n = sweep_in_direction(w, next_key, out, seen_keys, on_item, deadline)
    return out, {"type": label, "found": len(out), "prevStop": p["stop"], "nextStop": n["stop"], "prevStopPhrase": p.get("stopPhrase"),
                 "nextStopPhrase": n.get("stopPhrase"), "prevSteps": p["steps"], "nextSteps": n["steps"], **extra,
                 **({"error": p.get("error") or n.get("error")} if p.get("error") or n.get("error") else {})}


# ---- the leaf sweeps of the fleet's protocol 30 and after (screenreader-worker `src/sweep-walk-plan.ts`, `src/capture-probes.ts` `walkSweep`, `sweepExtraTypes`): a re-implementation, not an import (ADR 0045)
LEAF_SWEEP_TYPES = ("heading", "formField", "graphic", "link")      # sweep-walk-plan.ts: elements that cannot contain one another of their own type


# ---- the step plan of the fleet's worker 0.23.11 (A11-763, A11-805): a sweep's length is fixed in steps before it starts, and a sweep that takes them all ends `budget`
WORKER_MAX_SWEEP_STEPS = 150      # screenreader-worker `capture-probes.ts` `MAX_SWEEP_STEPS`: the ceiling of a plan's cap, which ends `cap`; a lower cap ends `budget`
PLANNED_FORWARD_WALKS = ("fromHere", "fromTop")      # what a record's `forward` says after a `budget` stop that this model walks; any other value is not a walk it knows


def step_limit(plan, label):
    """`stepLimit`: (the most steps one direction takes, the stop it ends with when it takes them all). With no plan, or none for this type, the model's own limit and `cap`; under one, the plan's cap held to the worker's ceiling,
    and `budget` where that is below it."""
    cap = ((plan or {}).get("caps") or {}).get(label)
    if not isinstance(cap, int) or isinstance(cap, bool) or cap < 0: return MAX_SWEEP_STEPS, "cap"
    limit = min(cap, WORKER_MAX_SWEEP_STEPS)
    return limit, "budget" if limit < WORKER_MAX_SWEEP_STEPS else "cap"


def planned_forward(plan, label, prev_stop):
    """The forward walk the fleet's record names for this type, where the walk back ended `budget` and the record says one this model walks; else None. Only the walk's condition is read from the record, never what it found."""
    if prev_stop != "budget": return None
    said = ((plan or {}).get("forward") or {}).get(label)
    return said if said in PLANNED_FORWARD_WALKS else None


def forward_walk_after(type, prev_stop, anchored_at_end, found=0, census=None):
    """forwardWalkAfter: `tail` when the backward walk from the end reached the top (only the element under the caret is unread), `fromTop` when it hit its cap (the first elements are unread), else the walk from where the caret is.
    `tail` steps back before it goes on, so it needs a second element: where the walk back recorded nothing (`found`) and the page's `census` counts one, the only one may be under the caret (a link that ends the page, A11-819), and the walk is `fromTop`."""
    if not anchored_at_end or type not in LEAF_SWEEP_TYPES: return "fromHere"
    if prev_stop == "exhausted": return "fromTop" if not found and census else "tail"
    if prev_stop == "cap": return "fromTop"
    return "fromHere"


def census_count(w, label):
    """censusCountOf: the page's count of this type, from the walker's document; None for form fields, which the worker counts none for, and for a walker with no document."""
    document = getattr(w, "d", None)
    return document.census().get(label) if document is not None else None


def should_recover_silence(prev_stop, prev_steps, found):
    """shouldRecoverSilence: a sweep whose first step heard nothing, and found nothing, was probably never able to ask."""
    return prev_stop == "silent" and (prev_steps or 0) == 0 and found == 0


def press_quietly(w, key):
    """`nvda.press` of the worker: a key that failed is not evidence of anything, and is not thrown."""
    try: w.perform(key)
    except ActionError: pass


# ---- where the walk from the top meets the walk back (screenreader-worker `src/sweep-meeting.ts`, A11-804): a re-implementation, not an import (ADR 0045)
LONG_RUN_STEPS, LONG_RUN_NAMES = 10, 8      # a run this long, with this many different names, proves the meeting on its own
SHORT_RUN_STEPS, SHORT_RUN_NAMES = 4, 4      # a shorter one only where the page's census count of the type agrees
CENSUS_TOLERANCE = 1


def same_element(a, b):
    """The announcements are equal, or one ends with ", " and the other: NVDA puts container words in front of an announcement, and which ones differs with the direction."""
    x, y = a.strip(), b.strip()
    return x == y or x.endswith(f", {y}") or y.endswith(f", {x}")


def distinct_names(names):
    kept = []
    for name in names:
        if not any(same_element(other, name) for other in kept): kept.append(name)
    return len(kept)


def walks_met(backward, forward, census):
    """findMeeting: the place in `forward` where a run that follows `backward` upwards, one for one, proves that the walk from the top has reached the walk back, or None."""
    top = len(backward) - 1
    if top < 0: return None
    for start, phrase in enumerate(forward):
        if not same_element(phrase, backward[top]): continue
        run = 0
        while run <= top and start + run < len(forward) and same_element(forward[start + run], backward[top - run]): run += 1
        names = distinct_names(forward[start:start + run])
        if run >= LONG_RUN_STEPS and names >= LONG_RUN_NAMES: return start
        if run >= SHORT_RUN_STEPS and names >= SHORT_RUN_NAMES and census is not None and abs(start + len(backward) - census) <= CENSUS_TOLERANCE: return start
    return None


class Meeting:
    """watchMeeting: one forward walk from the top. `hear` is told of each element heard and answers True once the walks have met; `settle` then takes out of the list the rows the run listed, which the walk back holds."""
    def __init__(self, backward, census, listed):
        self.backward, self.census, self.forward, self.listed_before, self.listed, self.start = backward, census, [], [], listed, None

    def hear(self, phrase, listed):
        """`listed` is how many rows the list holds once this element has been heard."""
        self.listed_before.append(self.listed); self.listed = listed
        self.forward.append(phrase)
        self.start = walks_met(self.backward, self.forward, self.census)
        return self.start is not None

    def settle(self, out):
        if self.start is not None: del out[self.listed_before[self.start]:]


def walk_sweep(w, label, prev_key, next_key, out, seen_keys, on_item, deadline, plan=None):
    """walkSweep. A leaf sweep presses Control+End, walks backwards once, and follows with the walk `forward_walk_after` chooses: `tail` (Control+End, one unrecorded step back, then forward: one to three steps), `fromTop`
    (Escape, Control+Home, the first element where `reads_first_element`, then forward) or `fromHere`. A backward walk whose first step is silent, with nothing found, is retried once after Escape and the end anchor. A sweep that activates what it reads (`on_item`) keeps the
    forward walk from where the caret is, as rows can appear below it mid-walk. Returns (prev, next, extra): the two walks' ends, and the diagnostics the capture's sweep mark carries beside them.
    Under a step `plan` (A11-805) each direction takes the plan's steps for this type and no more, and a walk back that ended `budget` goes on as the plan's `forward` for the type says (`planned_forward`): the record decides, not the date."""
    anchored = label in LEAF_SWEEP_TYPES
    limit, end_stop = step_limit(plan, label)
    heard_backward, meeting = [], None
    hear_backward = lambda phrase, rows: heard_backward.append(phrase)
    if anchored: press_quietly(w, "control+end")
    prev = sweep_in_direction(w, prev_key, out, seen_keys, on_item, deadline, limit, end_stop, on_heard=hear_backward)
    recovery = None
    if anchored and should_recover_silence(prev["stop"], prev["steps"], len(out)):
        press_quietly(w, "escape"); press_quietly(w, "control+end")
        heard_backward.clear()
        prev = sweep_in_direction(w, prev_key, out, seen_keys, on_item, deadline, limit, end_stop, on_heard=hear_backward)
        recovery = {"tried": True, "recovered": prev["stop"] != "silent" or len(out) > 0}
    forward = forward_walk_after(label, prev["stop"], anchored and not on_item, len(out), None if out else census_count(w, label))
    if anchored and not on_item: forward = planned_forward(plan, label, prev["stop"]) or forward      # a container, and a sweep that activates what it reads, keep `fromHere` whatever the record says
    prev_count, head = len(out), None
    if forward == "tail": press_quietly(w, "control+end"); press_quietly(w, prev_key)
    elif forward == "fromTop":
        anchor_to_top(w)
        if label in (plan or {}).get("meet", {}): meeting = Meeting(heard_backward, plan["meet"][label], len(out))      # before the step back: a forward step's number is its place on the page
        if reads_first_element(plan, label): head = read_first_element(w, prev_key, next_key, out, seen_keys, deadline, meeting and meeting.hear)
    nxt = sweep_in_direction(w, next_key, out, seen_keys, on_item, deadline, limit, end_stop, steps_taken=1 if head == "read" else 0, on_heard=meeting and meeting.hear)      # the first element used one of the walk's steps
    if meeting: meeting.settle(out)
    return prev, nxt, {"forward": forward, "anchored": anchored, "prevCount": prev_count, **({"head": head} if head else {}), **({"silentRecovery": recovery} if recovery else {})}


def reads_first_element(plan, label):
    """Whether the walk from the top reads the element it starts on (A11-810): under a step plan, only where the fleet's record says its walk of this type did (`head`), so a record made before is followed as it walked; with no plan, as the worker does now."""
    return plan is None or label in plan.get("head", {})


def one_step(w, key, out, seen_keys, deadline, on_heard=None):
    """oneStep: one quick-navigation step. (whether it heard an element, how it ended): a step of one ends `budget` whether it heard an element or only NVDA echoing the key."""
    heard = []
    def hear(phrase, rows):
        heard.append(phrase)
        return on_heard and on_heard(phrase, rows)
    end = sweep_in_direction(w, key, out, seen_keys, None, deadline, 1, "budget", on_heard=hear)
    return bool(heard), end["stop"]


def read_first_element(w, prev_key, next_key, out, seen_keys, deadline, on_heard=None):
    """startAtTop and readFirstElement, the caret at the top: quick navigation never reaches the element the caret is on, so one step forward, which records nothing, and one back, which records that element where it is
    of this type. Where none was read the step off may have left the caret on the first of the type, so back to the top, unless the walk has no time left to take. Returns `read`, `notFirst` or `unknown`."""
    heard, stop = one_step(w, next_key, [], set(), deadline)
    head = "unknown"
    if heard:
        heard, stop = one_step(w, prev_key, out, seen_keys, deadline, on_heard)
        if heard: return "read"
        if stop == "exhausted": head = "notFirst"
    if stop != "deadline": anchor_to_top(w)
    return head


def anchor_to_top(w):
    """anchorToTop: Escape, then Control+Home (`nvda.press`, so each is an action with an entry in the log)."""
    for key in ("escape", "control+home"):
        try: w.perform(key)
        except ActionError: pass


def disclosure_probe(w, phrase):
    """probeKindFor with probeForms off: only a control announced `collapsed` is operated, and never one inside a frame. Enter on it
    (`nvda.act()`), ask NVDA to re-announce the focus (`reportCurrentFocus`, NVDA+Tab), then Escape back to browse mode (`operateControl`'s
    `finally`). Each is an action with its own entry in the phrase log, and those entries sit AFTER the sweep's `seen`: the next step's
    `slice(seen)` starts with them, which is how the worker behaves and so how this does."""
    if EMBEDDED_CONTENT_ROLE.search(phrase) or not re.search(r"\bcollapsed\b", phrase, re.I): return None
    place, announced = caret_place(w), speech_context(w)
    for key in ("enter", "nvda+tab", "escape"):
        try: w.perform(key)
        except ActionError: pass
    put_caret_back(w, place)
    put_speech_context_back(w, announced)
    return True


def speech_context(w):
    """What NVDA has announced of the containers the caret is in (`speakTextInfoState`, which its document keeps): the next move is announced as a change from it (A11-770)."""
    return getattr(w.d.b, "_speakTextInfoState", None)


def put_speech_context_back(w, announced):
    """The announced containers as they were before the probe. In the fleet's browser the probe focuses the control the caret is on and the next move goes on from it, so a sibling in the same landmark or list is spoken without
    its containers again. Here the refused Enter makes NVDA speak the tree's own focus, a control in other containers, and the next move re-announced the landmark and the list of every control after a collapsed one (18103's
    form fields: the first of a navigation's buttons with its landmark and list, then the others bare, in the fleet; each with them here)."""
    if announced is not None: w.d.b._speakTextInfoState = announced


def caret_place(w):
    """Where the caret is: its offset and the text of its line (A11-765). One line is read: a page of thousands of lines has this asked at each of its collapsed controls."""
    offset = w.d.caret()[0]
    return offset, w.driver.line_at(w.d.b, offset)[2]


def put_caret_back(w, place):
    """The caret where it was before the probe. In the fleet's browser the probe focuses the control the caret is on and Escape leaves it there, so the backward walk goes on from it. Here nothing reaches a browser (a sweep
    is made from a tree alone: the key is refused), and NVDA's fall-through for the refused Enter takes the caret to the tree's own focus, a control far from the one probed, which ended 18439's backward walk after six of
    its 33 fields. The offset is kept where the line there is the same; where the buffer was rebuilt, the line is looked for."""
    offset, text = place
    if not text: return      # a caret past the text, or on an empty line, has no line to look for: `place_caret('')` would take the first line
    same_line = w.driver.line_at(w.d.b, offset)[2] == text
    if w.d.caret()[0] == offset and same_line: return
    if same_line: w.driver.set_caret(w.d.b, offset)
    else:
        try: w.d.place_caret(text)
        except RuntimeError: pass


MAX_SILENT_STEPS, MAX_REPEATED_PHRASES, MAX_WRAP_REPEATS, SUBSTANTIAL_PHRASE_LEN = 8, 3, 4, 20      # capture-pure.mjs


def phrase_action(phrase, heard, t):
    """phraseAction: keep the line, skip it, or the reason the read-through ends. `t` is mutated."""
    if not phrase:
        t["silentRun"] += 1
        return "silent" if (t["silentAtStart"] and heard <= 1 and t["silentRun"] >= MAX_SILENT_STEPS) else "skip"
    t["silentRun"] = 0
    if phrase == t["previous"]:
        t["repeated"] += 1
        return "repeatBottom" if t["repeated"] >= MAX_REPEATED_PHRASES else "skip"
    t["repeated"] = 0; t["previous"] = phrase
    substantial = len(phrase) > SUBSTANTIAL_PHRASE_LEN
    if substantial and phrase in t["seen"]:
        t["wrapRun"] += 1
        return "wrap" if t["wrapRun"] >= MAX_WRAP_REPEATS else "skip"
    t["wrapRun"] = 0
    if substantial: t["seen"].add(phrase)
    return "keep"


def read_through(w, steps=600, deadline=None, before=None):
    """readPageInOrder with the line strategy (`nvda.next()`: Down arrow, then the logged phrase of that action), ended by the worker's own rules
    (phraseAction): the page bottom (a line three times running), a wrap (four already-heard lines running), silence, or the step cap. The caret
    is left where the read ended, which is where the sweeps start, and on a page whose read-through is cut short that is not the bottom.
    `before(step)` is called ahead of each line's key. Returns (lines, stopReason)."""
    t = {"seen": set(), "previous": None, "repeated": 0, "wrapRun": 0, "silentRun": 0, "silentAtStart": False}
    lines, reason = [], "maxSteps"
    for step in range(steps):
        if before: before(step)
        if deadline and time.time() > deadline: reason = "deadline"; break
        try: phrase = w.perform("downArrow").strip()
        except ActionError: reason = "stepError"; break
        act = phrase_action(phrase, len(lines), t)
        if act == "keep": lines.append(phrase)
        elif act != "skip": reason = act; break
    return lines, reason


def scroll_where_nvda_left_the_page(w):
    """On the fleet NVDA scrolls the browser as its caret moves (IA2 scrollTo), so when the read-through ends the page sits where the caret last took it, and the sweeps read
    it there: an element a page shows only once it is scrolled (ICO's back-to-top link, caselaw's document bar) is in the tree they read. The emulator does not scroll for each
    key (LivePage.scroll_browser is off); it delivers the last request once, here. Returns whether the page moved."""
    return w.d.deliver_pending_scroll()


# The order of the walks. NVDA names a language where it changes from the last one it said, so the list walked first after a part in another language is the one that names the change back (A11-995)
WORKER_ORDER = ("headings", "landmarks", "links", "formFields", "lists", "frames", "graphics")      # the fleet's (screenreader-worker `sweepEveryStructuralType`)
OLD_ORDER = ("headings", "landmarks", "formFields", "graphics", "links", "lists", "frames")      # what the q3 tools read the captures of older protocols with


def structure_sweep(w, deadline, leaf_walks=False, plan=None, before=None, after_anchor=None):
    """sweepEveryStructuralType + sweepExtraTypes (probeTables is off on real pages, so tableCells is not swept). `leaf_walks`: the heading, form field, graphic and link sweeps walk as the fleet's do from protocol 30 (`walk_sweep`);
    and in the fleet's order (`WORKER_ORDER`), and the form field sweep presses no `collapsed` control, as the fleet's has not since A11-808, so that a finished walk back ends in the tail check; off, every sweep goes back from where the caret is and then forward, in `OLD_ORDER`, which the q3 tools read the captures of older protocols with. `plan` is the fleet's step plan of the page, `{caps, forward}` by sweep type, which only the leaf walks follow. `before(type)` is called ahead of each kind's walk, and ahead of the anchor keys of a kind that has them; `after_anchor(type)` between those keys and that kind's walk."""
    sweeps = {"headings": ("heading", "shift+h", "h", None, False),
              "landmarks": ("landmark", "shift+d", "d", None, False),
              "formFields": ("formField", "shift+f", "f", None if leaf_walks else lambda ph: disclosure_probe(w, ph), False),
              "graphics": ("graphic", "shift+g", "g", None, False),
              "links": ("link", "shift+k", "k", None, False),
              "lists": ("list", "shift+l", "l", None, True),
              "frames": ("frame", "shift+m", "m", None, True)}
    structure, marks = {}, []
    for ch in (WORKER_ORDER if leaf_walks else OLD_ORDER):
        label, pk, nk, hook, anchor = sweeps[ch]
        if before: before(label)
        if anchor:
            anchor_to_top(w)
            if after_anchor: after_anchor(label)
        structure[ch], mark = collect_by_type(w, pk, nk, label, deadline, hook, leaf_walk=leaf_walks, plan=plan)
        marks.append(mark)
    structure["tableCells"] = []
    return structure, marks


def load_lazy_content(d, max_steps=120):
    """Scroll the page to its end in steps, and back, then read the tree again. On the fleet NVDA scrolls the browser as the caret moves (IA2 scrollTo), and a page's
    lazily loaded frames and images load as they come into view; the emulator does not scroll for each key (LivePage.scroll_browser is off, a key would cost a second),
    so without this a page that loads its examples on scroll is read before they exist."""
    for _ in range(max_steps):
        at_end = d.s.eval("window.scrollBy(0, Math.max(300, innerHeight - 100)); innerHeight + scrollY >= document.documentElement.scrollHeight - 2")
        time.sleep(0.35)
        if at_end: break
    time.sleep(2.0)
    d.s.eval("window.scrollTo(0, 0)"); time.sleep(0.5)
    d.refresh()
