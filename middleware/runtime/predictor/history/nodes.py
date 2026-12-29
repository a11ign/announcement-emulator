"""The elements of the history (A11-1137): where a node is, what the browser said of it, how old that is, and what of ours changed it."""
import importlib
from .output import HistoryError
from .rules import CHANGES, CALCULATED, FROM_THE_REPORT, rule_of

PAGES_KEPT = 8      # a live run has no end, so only the trees of the pages last read are remembered
STRUCTURAL = ('ix', 'depth', 'indexInParent', 'children')
READ = ('role', 'name', 'value', 'description', 'checked', 'selected', 'restriction', 'invalidState', 'placeholder', 'hierarchicalLevel', 'posInSet', 'setSize', 'roleDescription', 'liveStatus',
        'hasPopup', 'ariaCurrentState', 'keyShortcuts', 'accessKey', 'authorRole', 'htmlTag', 'url', 'nameFrom', 'descriptionFrom', 'defaultActionVerb', 'ariaHidden')      # what standin.PN reads of a node, beside its states


def values_of(node):
    """A node's own properties, its states one by one; not its place in the tree."""
    flat = {key: value for key, value in node.items() if key not in STRUCTURAL and key != 'state' and not key.endswith('Ix')}
    flat.update({f'state.{key}': value for key, value in node.get('state', {}).items()})
    return flat


def nodes_in(found):
    """The nodes a function of ours was given or answers: a tree's, one alone, or those of a tuple."""
    if isinstance(found, tuple): return [node for each in found for node in nodes_in(each)]
    if not isinstance(found, dict): return []
    if 'nodes' in found: return found['nodes']
    return [found] if 'uid' in found and 'role' in found else []


def path_of(pn):
    """`main[1] > heading[2] > link[1]`: each step the role and its place among its parent's children of that role; the document is left out."""
    steps = []
    while pn.parent is not None:
        same = [kid.ix for kid in pn.parent.kids if kid.role == pn.role]
        steps.append(f'{pn.role}[{same.index(pn.ix) + 1}]')
        pn = pn.parent
    return ' > '.join(reversed(steps))


def element_of(pn):
    if pn is None: return None
    return {'uid': pn.uid, 'backendId': pn.raw.get('backendId'), 'role': pn.role, 'path': path_of(pn)}


def constants_of(name, number):
    """The names of the constants that a number worked out by standin.PN stands for: a role's one, or a state's bits."""
    import standin
    if name == 'ia2Role': return next((key for key, value in sorted(standin.CONST.items()) if value == number and 'STATE' not in key), number)
    prefix = 'STATE_SYSTEM_' if name == 'msaaState' else 'IA2_STATE_'
    return sorted(key for key, bit in standin.CONST.items() if key.startswith(prefix) and number & bit)


class Values:
    """What is known of the values NVDA reads: what each tree brought (`arrived`), and which function of ours made a value that no tree brought (`changing`, `changed`)."""
    def __init__(self):
        self.seen = {}      # page: {uid: {property: {'value', 'since', 'before'}}}, of its newest tree, the page read last at the end
        self.made = {}      # page: {(uid, property, repr(value)): (function, rule, the value it was given)}, since its newest tree
        self.functions = {}      # code: (name, {property: rule})
        for module, table in CHANGES.items():
            found = importlib.import_module(module)
            for name, rules in table.items():
                function = getattr(found, name, None)
                if function is None: raise HistoryError(f'{module}.{name} is not there, so the history cannot say what it changed')
                self.functions[function.__code__] = (f'{module}.{name}', rules)

    def arrived(self, snap):
        page = snap.get('page')
        known, now_held = self.seen.pop(page, {}), {}
        self.seen[page] = now_held
        self.made.pop(page, None)
        for old in list(self.seen)[:-PAGES_KEPT]:
            del self.seen[old]; self.made.pop(old, None)
        for node in snap['nodes']:
            now = values_of(node)
            held = now_held[node['uid']] = known.get(node['uid'], {})
            for prop in {*now, *held}:      # a state that is gone is a value too: `collapsed` as the node expands
                value = now.get(prop)
                if prop not in held: held[prop] = {'value': value, 'since': snap['t'], 'before': None}
                elif held[prop]['value'] != value: held[prop] = {'value': value, 'since': snap['t'], 'before': held[prop]['value']}

    def changing(self, local):
        """What a function of ours is given, copied: it may change it in place."""
        return {node['uid']: values_of(node) for name in ('snap', 'node', 'told') for node in nodes_in(local.get(name)) if 'uid' in node}

    def changed(self, code, given, answered, local, page):
        name, rules = self.functions[code]
        page = local['snap'].get('page', page) if isinstance(local.get('snap'), dict) else page      # a tree says whose it is before the document reads it
        for node in [*nodes_in(answered), *nodes_in(local.get('snap'))]:
            before = given.get(node.get('uid'))
            if before is None: continue
            now = values_of(node)
            for prop in {*before, *now}:
                if before.get(prop) != now.get(prop): self.made.setdefault(page, {})[node['uid'], prop, repr(now.get(prop))] = (name, rule_of(rules, prop), before.get(prop))

    def read(self, pn, page, read_at, event_at):
        """Each property of the node that NVDA was given, its value, where it came from and how old it is."""
        given = values_of(pn.raw)
        wanted = [prop for prop in given if prop in READ or prop.startswith('state.')]
        wanted += [prop for uid, prop, _ in self.made.get(page, {}) if uid == pn.uid and prop not in given and (prop in READ or prop.startswith('state.'))]
        wanted += [prop for prop, held in self.seen.get(page, {}).get(pn.uid, {}).items() if held['before'] is not None and held['value'] is None and (prop in READ or prop.startswith('state.'))]
        rows = [self.told(page, pn.uid, prop, given.get(prop), read_at, event_at) for prop in sorted(set(wanted))]
        return rows + [self.calculated(pn, name, method, rule) for name, (method, rule) in CALCULATED.items()]

    def told(self, page, uid, prop, value, read_at, event_at):
        def age(t): return None if t is None or event_at is None else event_at - t
        row = {'property': prop, 'value': value, 'from': 'tree', 'readAt': read_at, 'age': age(read_at)}
        seen = self.seen.get(page, {}).get(uid, {}).get(prop)
        if seen: row.update(since=seen['since'], sinceAge=age(seen['since']), before=seen['before'])
        ours = self.made.get(page, {})
        made = ours.get((uid, prop, repr(value)))
        if made and (not seen or seen['value'] != value):
            function, rule, was = made
            passed = [value]
            while (earlier := ours.get((uid, prop, repr(was)))) and earlier[2] not in passed:      # changed there and back: the walk ends where it was before
                passed.append(was); was = earlier[2]
            reported = function.rsplit('.', 1)[-1] in FROM_THE_REPORT
            row.update({'from': 'report' if reported else 'ours', 'by': function, 'rule': rule, 'arrived': seen['value'] if seen else was})
            if reported: row.update(readAt=event_at, age=0)
        return row

    def calculated(self, pn, name, method, rule):
        return {'property': name, 'value': constants_of(name, getattr(pn, method)()), 'from': 'ours', 'by': f'emu/standin.py PN.{method}', 'rule': rule}
