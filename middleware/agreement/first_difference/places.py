"""The seven places a miss is walked through, and what is made of them. No NVDA, no files.

A place is `equal` only where both sides gave a value and the values are the same: a side with no value makes it `not recorded`, never `equal`. The earliest difference seen is named and is not called the cause."""
import dataclasses

EQUAL, DIFFERENT, UNRECORDED = 'equal', 'different', 'not recorded'
KEY, BROWSER, GIVEN, BUFFER, FOCUS, WORDS, SCORER = 'key', "browser's tree", 'what NVDA was given', 'buffer', 'focus and what was said before', 'words', 'scorer'
ORDER = (KEY, BROWSER, GIVEN, BUFFER, FOCUS, WORDS, SCORER)
INPUTS = (BROWSER, GIVEN, BUFFER, FOCUS)      # a difference here can explain the words; the words and the score are what is explained
CONFIRMED, PROBABLE, UNRESOLVED, TOO_LITTLE = 'confirmed', 'probable', 'unresolved', 'too little evidence'
SAME, NAMED, REFUSED, INCOMPLETE = 0, 1, 2, 3      # the exit statuses
STATUS = {None: SAME, CONFIRMED: NAMED, PROBABLE: NAMED, UNRESOLVED: INCOMPLETE, TOO_LITTLE: INCOMPLETE}


@dataclasses.dataclass
class Finding:
    """One value that the two sides give differently."""
    name: str                   # the property or event
    box: object                 # its value on each side; None is a value: the side was read and has none
    ours: object
    box_from: str               # the file and row each came from
    ours_from: str
    element: str = ''           # what element it is of, as role and tag
    target: object = None       # the box element's control ID, for the put-back
    changes: bool = None        # whether putting our value back makes the words the other side's; None where it was not tried
    says: str = None            # what was then said


@dataclasses.dataclass
class Place:
    name: str
    findings: list = dataclasses.field(default_factory=list)
    missing: list = dataclasses.field(default_factory=list)      # what was not recorded, each in words
    compared: int = 0                                           # how many values both sides gave

    @property
    def status(self):
        if self.findings: return DIFFERENT
        return EQUAL if self.compared and not self.missing else UNRECORDED

    def compare(self, name, box, ours, box_from, ours_from, **more):
        """One value read on both sides."""
        self.compared += 1
        if box != ours: self.findings.append(Finding(name, box, ours, box_from, ours_from, **more))

    def lacks(self, what):
        if what not in self.missing: self.missing.append(what)


def observation(place, port):
    """The one observation that would settle a place that was not recorded."""
    if place.name == BROWSER: return f"the box's own IAccessible2 answer of the element (its text, states and attributes) at that key, on page {port}"
    if place.name in (KEY, GIVEN, BUFFER, FOCUS): return f'a capture of page {port} with `ownTreeRecording` on'
    return f'a capture of page {port} in which the reader says the unit'


@dataclasses.dataclass
class Judgement:
    answer: str                 # one of the four, or None where every place is equal
    earliest: Place = None      # the first place that differs
    named: Finding = None       # the difference named there
    unrecorded: list = dataclasses.field(default_factory=list)      # the places before it that were not recorded (with none seen: all of them)
    observation: str = None
    also: list = dataclasses.field(default_factory=list)            # what else could explain the words, in words
    ruled_out: int = 0                                              # differences whose value, put back, did not make the words

    @property
    def status(self): return STATUS[self.answer]


def _standing(place):
    """The differences of a place that no put-back has ruled out."""
    return [f for f in place.findings if f.changes is not False]


def judge(places, port):
    """The answer of one miss, from its places in `ORDER`. A difference whose value, put back, did not make the words is still seen at its place, and is not the one named."""
    earliest = next((p for p in places if _standing(p)), None) or next((p for p in places if p.status == DIFFERENT), None)
    ruled_out = sum(f.changes is False for p in places for f in p.findings)
    before = places[:places.index(earliest)] if earliest else places
    unrecorded = [p for p in before if p.status == UNRECORDED]
    seen = observation(unrecorded[0], port) if unrecorded else None
    if earliest is None: return Judgement(TOO_LITTLE if unrecorded else None, unrecorded=unrecorded, observation=seen)
    standing = _standing(earliest)
    named = next((f for f in standing if f.changes), (standing or earliest.findings)[0])
    others = [(p, f) for p in places if p.name in INPUTS for f in _standing(p) if f is not named]
    also = [f'{p.name}: {f.name} of {f.element or "the unit"}' + (' (putting it back changes the words too)' if f.changes else '') for p, f in others]
    also += [f'{p.name}: not recorded' for p in unrecorded]
    if named.changes: answer = CONFIRMED
    elif unrecorded or ruled_out or (earliest.name in INPUTS and others): answer = UNRESOLVED
    else: answer = PROBABLE
    return Judgement(answer, earliest, named, unrecorded, seen, also, ruled_out)
