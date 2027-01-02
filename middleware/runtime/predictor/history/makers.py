"""Which of NVDA's functions, at which line, made each part of a phrase, and of which element (A11-1137).

NVDA builds its speech as lists of strings, and hands them up from function to function. Each such list is looked at after every line of the functions that build speech: a string that was not there, and that no
function called from here handed up, was made by the line that just ran. A string that a function returns, and that no list has, is told by that function's return. Strings are told apart by identity, not by
their words: two parts can say the same. Only `sys` is used: the bundle's Python is pruned."""
import sys

LISTS = ('textList', 'out', 'nameAndRole', 'tableSeq', 'sequence', 'seq', 'mergedStateLabels', 'texts')      # beside every local whose name ends `Sequence`: how NVDA's speech functions name what they build
NOT_BUILDERS = ('speak', 'processText', '_setLastSpeechString', 'isBlank', 'cancelSpeech')
LINE_WATCHED = ('speech.speech', 'controlTypes.processAndLabelStates')
RETURN_WATCHED = ('speech.speech', 'controlTypes', 'browseMode', 'virtualBuffers', 'NVDAObjects', 'textInfos')
PROPERTIES = 'getPropertiesSpeech'      # NVDA's function that turns values into words: what it is given is what NVDA read


def is_speech_list(name, value): return type(value) is list and (name in LISTS or name.endswith('Sequence'))


CODE = type((lambda: None).__code__)


def code_objects(module):
    """The code of every function of a module, those of its classes and those nested in them."""
    def functions(holder, seen):
        for value in list(vars(holder).values()):
            for function in (value, getattr(value, 'fget', None), getattr(value, '__func__', None), getattr(value, '__wrapped__', None)):
                code = getattr(function, '__code__', None)
                if type(code) is CODE and code.co_filename == module.__file__: yield code
            if isinstance(value, type) and value.__module__ == module.__name__ and value not in seen:
                seen.add(value); yield from functions(value, seen)
    waiting, found = list(functions(module, set())), set()
    while waiting:
        code = waiting.pop()
        if code in found: continue
        found.add(code)
        waiting.extend(const for const in code.co_consts if type(const) is CODE)
    return found


def watched(prefixes):
    for name, module in list(sys.modules.items()):
        if getattr(module, '__file__', None) and any(name == prefix or name.startswith(prefix + '.') for prefix in prefixes): yield from code_objects(module)


def file_of(code):
    """A file as NVDA's source and this repository name it."""
    path = code.co_filename.replace('\\', '/')
    for root in ('/source/', '/middleware/', '/emu/', '/q3/'):
        if root in path: return (root.lstrip('/') if root != '/source/' else '') + path.rsplit(root, 1)[1]
    return path


def place(code, line): return {'file': file_of(code), 'function': code.co_qualname, 'line': line}


def asker(frame):
    """The script or event of NVDA's that the phrase is the answer of: the outermost one on the stack, else the outermost function of NVDA's."""
    script = outer = None
    while frame is not None:
        code = frame.f_code
        if '/source/' in code.co_filename:
            outer = code
            if code.co_name.startswith(('script_', 'event_')): script = code
        frame = frame.f_back
    found = script or outer
    return f'{file_of(found)} {found.co_qualname}' if found else None


def node_at(frame, world):
    """The node of the platform tree that the speech being built on this stack is of: the control field's, or the object's that was asked."""
    while frame is not None:
        local = frame.f_locals
        attrs, stack, obj = local.get('attrs'), local.get('newControlFieldStack'), local.get('obj', local.get('self'))
        field = attrs if isinstance(attrs, dict) and 'controlIdentifier_ID' in attrs else (stack[-1] if stack and 'controlIdentifier_ID' in stack[-1] else None)
        if field is not None: return world.by_id.get(int(field['controlIdentifier_ID'])) if world else None
        facade = getattr(obj, '__dict__', {}).get('IAccessibleObject')
        if facade is not None: return facade.pn
        frame = frame.f_back
    return None


class Frame:
    """A function that is building speech: the line it last ran, what the functions it called handed up to it, and what it made itself, by a string's id."""
    __slots__ = ('line', 'handed', 'made')
    def __init__(self, line): self.line = line; self.handed = {}; self.made = {}


class Makers:
    def __init__(self, world, given):
        """`world` answers the platform tree in use; `given` is told of each call of `getPropertiesSpeech`."""
        self.world, self.given = world, given
        self.clear()

    def clear(self):
        self.frames = {}; self.lists = {}; self.latest = {}; self.returned = {}      # `lists`: by id, the list and a record for each of its strings; `latest`: by a string's id, the last record of it

    def record(self, string, code, line, frame):
        return {'string': string, **place(code, line), 'node': node_at(frame, self.world())}

    def scan(self, frame, state):
        code = frame.f_code
        for name, value in list(frame.f_locals.items()):
            if not is_speech_list(name, value): continue
            held = self.lists.get(id(value))
            before = {}
            for record in held[1] if held else ():
                before.setdefault(id(record['string']), []).append(record)
            records = []
            for string in value:
                if not isinstance(string, str): continue
                known = before.get(id(string)) or state.handed.get(id(string))      # the same list again, else what a callee handed up, else another list of this function
                record = known.pop(0) if known else state.made.get(id(string)) or self.record(string, code, state.line, frame)
                state.made.setdefault(id(string), record)
                records.append(record); self.latest[id(string)] = record
            self.lists[id(value)] = (value, records)

    def on_line(self, frame, line):
        state = self.frames.get(frame)
        if state is None: self.frames[frame] = Frame(line); return
        self.scan(frame, state)
        state.line = line

    def on_leave(self, frame, answered, ends):
        """A builder returns or yields `answered`: its list is looked at once more, and its strings are handed to the builder that asked for it, through whatever is between them."""
        state = self.frames.get(frame)
        if state is None: return
        self.scan(frame, state)
        if ends: del self.frames[frame]
        records = self.lists.get(id(answered), (None, None))[1] if type(answered) is list else None
        if records is None and type(answered) is list:
            records = [self.latest.get(id(s)) or self.record(s, frame.f_code, state.line, frame) for s in answered if isinstance(s, str)]
            self.lists[id(answered)] = (answered, records)
            for record in records: self.latest[id(record['string'])] = record
        asked_by = frame.f_back
        while asked_by is not None and asked_by not in self.frames: asked_by = asked_by.f_back
        if asked_by is None or not records: return
        parent = self.frames[asked_by]
        for record in records: parent.handed.setdefault(id(record['string']), []).append(record)

    def on_return(self, frame, answered):
        """A function that builds no list answers a string: it is that string's maker where no list's line is."""
        if isinstance(answered, str) and answered and id(answered) not in self.returned:
            self.returned[id(answered)] = self.record(answered, frame.f_code, frame.f_lineno, frame)

    def parts(self, sequence, frame):
        """A record for each string of a sequence that is about to be spoken: that of the list that holds these very strings, else the last one told of each string, else the call that speaks it."""
        strings = [s for s in sequence if isinstance(s, str) and s]
        wanted = [id(s) for s in strings]
        for _, records in reversed(list(self.lists.values())):
            if [id(r['string']) for r in records if r['string']] == wanted: return [r for r in records if r['string']]
        return [self.latest.get(id(s)) or self.returned.get(id(s)) or self.record(s, frame.f_code, frame.f_lineno, frame) for s in strings]


class Monitor:
    """`sys.monitoring` armed on NVDA's functions alone. A callback that raises ends the watching, and never reaches the code it watches. The tool is not given back then: a callback that is already on its way
    would find it gone."""
    def __init__(self, makers, values, page, on_end):
        """`on_end` is called where the watching ends early."""
        self.makers, self.values, self.page, self.on_end = makers, values, page, on_end
        self.tool = next((i for i in (3, 4, 2, 5) if sys.monitoring.get_tool(i) is None), None)
        self.changing = {}      # by frame, what a function of ours was given
        self.ended = False

    def arm(self):
        monitoring, events = sys.monitoring, sys.monitoring.events
        monitoring.use_tool_id(self.tool, 'foresay-history')
        builders = {code for code in watched(LINE_WATCHED) if code.co_name not in NOT_BUILDERS}
        returners = set(watched(RETURN_WATCHED)) - builders
        for event, callback in ((events.LINE, self.line), (events.PY_RETURN, self.returns), (events.PY_YIELD, self.yields), (events.PY_START, self.starts)):
            monitoring.register_callback(self.tool, event, self.guarded(callback))
        self.builders, self.properties = builders, next(code for code in builders if code.co_name == PROPERTIES)
        for code in builders: monitoring.set_local_events(self.tool, code, events.LINE | events.PY_RETURN | events.PY_YIELD | (events.PY_START if code is self.properties else 0))
        for code in returners: monitoring.set_local_events(self.tool, code, events.PY_RETURN)
        for code in self.values.functions: monitoring.set_local_events(self.tool, code, events.PY_START | events.PY_RETURN)

    def guarded(self, callback):
        def guard(*args):
            if self.ended: return
            try: callback(*args)
            except Exception as e:
                self.ended = True
                self.on_end()
                print(f'history: the watching of NVDA ended: {type(e).__name__}: {e}', file=sys.stderr, flush=True)
        return guard

    def line(self, code, line): self.makers.on_line(sys._getframe(2), line)

    def starts(self, code, offset):
        frame = sys._getframe(2)
        if code is self.properties: self.makers.given(frame.f_locals.get('propertyValues', {}), node_at(frame, self.makers.world()))
        else: self.changing[frame] = self.values.changing(frame.f_locals)

    def returns(self, code, offset, answered):
        frame = sys._getframe(2)
        if code in self.values.functions: self.values.changed(code, self.changing.pop(frame, {}), answered, frame.f_locals, self.page())
        elif code in self.builders: self.makers.on_leave(frame, answered, ends=True)
        else: self.makers.on_return(frame, answered)

    def yields(self, code, offset, answered): self.makers.on_leave(sys._getframe(2), answered, ends=False)
