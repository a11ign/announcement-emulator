"""A11-805: the sweep of a page under the step plan of the fleet's worker 0.23.11 (A11-763): each direction takes the steps the plan gives its type and ends `budget`, and a walk back that ended so goes on as the record says.

The walk's presses are tested against a modelled page, and the sweep of a tree (`sweeper.sweep_snapshot`) with stand-ins for NVDA's side, so that these run wherever the others do."""
import json, os, sys, tempfile, types, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'q3'))
import sweep
import sweeper
from test_scrolled_top_link import converted

FAR = 1e12      # a deadline that does not come


KEYS = {'link': 'k', 'heading': 'h', 'graphic': 'g'}      # the quick-navigation key of each type


class ModelPage:
    """What `Walker` is to the sweep, over a page of `n` elements of one type (links) the caret moves along: Control+End puts it after the last, `shift+k` and `k` move it and say the element they land on or that there is none.
    Control+Home puts it ON the first, as a browser does, which quick navigation then never reaches from there; or before it, on a page that starts with text (`starts_with_text`)."""
    def __init__(self, n, label='link', starts_with_text=False):
        self.n = n; self.label = label; self.top = -1 if starts_with_text else 0; self.at = -1; self.log = []; self.pressed = []

    def perform(self, key):
        self.pressed.append(key)
        if key == 'control+end': self.at, said = self.n, ''
        elif key == 'control+home': self.at, said = self.top, ''
        elif key in (f'shift+{KEYS[self.label]}', KEYS[self.label]):
            back = key.startswith('shift+'); to = self.at + (-1 if back else 1)
            if 0 <= to < self.n: self.at, said = to, f'{self.label.title()} {to}, {self.label}'
            else: said = f"no {'previous' if back else 'next'} {self.label}"
        else: said = ''
        self.log.append(said)
        return said


def walk(n, plan, label='link', **model):
    page = ModelPage(n, label, **model); out = []; key = KEYS[label]
    prev, nxt, extra = sweep.walk_sweep(page, label, f'shift+{key}', key, out, set(), None, FAR, plan)
    return out, prev, nxt, extra, page


def plan(cap, forward='fromHere', label='link'): return {'caps': {label: cap}, 'forward': {label: forward}}


def with_head(cap, label='link'): return {**plan(cap, 'fromTop', label), 'head': {label: True}}


def rows(*spans, label='link'): return [f'{label.title()} {i}, {label}' for span in spans for i in span]


class TheStepsOfAWalk(unittest.TestCase):
    def test_a_cap_below_the_workers_ceiling_ends_budget_and_the_ceiling_ends_cap(self):
        self.assertEqual(sweep.step_limit(plan(30), 'link'), (30, 'budget'))
        self.assertEqual(sweep.step_limit(plan(149), 'link'), (149, 'budget'))
        self.assertEqual(sweep.step_limit(plan(150), 'link'), (150, 'cap'))
        self.assertEqual(sweep.step_limit(plan(400), 'link'), (150, 'cap'))

    def test_with_no_plan_or_none_for_the_type_the_models_own_limit_is_kept(self):
        for given in (None, {}, {'caps': {}}, plan(30, label='heading'), {'caps': {'link': '30'}}, {'caps': {'link': None}}, {'caps': {'link': -1}}): self.assertEqual(sweep.step_limit(given, 'link'), (sweep.MAX_SWEEP_STEPS, 'cap'), given)

    def test_the_forward_walk_is_the_records_where_the_walk_back_ended_budget_and_the_model_walks_it(self):
        self.assertEqual(sweep.planned_forward(plan(3, 'fromTop'), 'link', 'budget'), 'fromTop')
        self.assertEqual(sweep.planned_forward(plan(3, 'fromHere'), 'link', 'budget'), 'fromHere')

    def test_no_other_stop_and_no_other_walk_is_planned(self):
        for stop in ('exhausted', 'cap', 'deadline', 'silent', None): self.assertIsNone(sweep.planned_forward(plan(3, 'fromTop'), 'link', stop), stop)
        for went in ('tail', 'fromBottom', '', None, 3): self.assertIsNone(sweep.planned_forward(plan(3, went), 'link', 'budget'), went)
        self.assertIsNone(sweep.planned_forward(None, 'link', 'budget')); self.assertIsNone(sweep.planned_forward(plan(3, 'fromTop', 'heading'), 'link', 'budget'))


class AWalkUnderAPlan(unittest.TestCase):
    def test_from_here_gives_the_steps_from_the_end_and_then_walks_back_down_over_what_it_has(self):
        out, prev, nxt, extra, _ = walk(100, plan(30, 'fromHere'))
        self.assertEqual(out, rows(range(99, 69, -1)))
        self.assertEqual((prev['stop'], prev['steps'], nxt['stop'], extra['forward'], extra['prevCount']), ('budget', 30, 'exhausted', 'fromHere', 30))

    def test_from_top_gives_the_end_and_then_the_first_steps_of_the_page(self):
        out, prev, nxt, extra, page = walk(100, plan(30, 'fromTop'))
        self.assertEqual(out, rows(range(99, 69, -1), range(1, 31)))
        self.assertEqual((prev['stop'], nxt['stop'], nxt['steps'], extra['forward']), ('budget', 'budget', 30, 'fromTop'))
        self.assertEqual(page.pressed[31:34], ['escape', 'control+home', 'k'])

    def test_the_record_decides_where_it_goes_on_and_the_same_page_goes_on_both_ways(self):
        here, top = walk(100, plan(30, 'fromHere'))[0], walk(100, plan(30, 'fromTop'))[0]
        self.assertNotEqual(here, top); self.assertEqual(top[:30], here)

    def test_a_cap_of_the_ceiling_ends_cap_and_goes_on_from_the_top_as_the_model_always_did(self):
        out, prev, nxt, extra, _ = walk(400, plan(150, 'fromHere'))
        self.assertEqual((prev['stop'], prev['steps'], extra['forward']), ('cap', 150, 'fromTop'))
        self.assertEqual(len(out), 300)

    def test_a_page_shorter_than_the_cap_ends_exhausted_and_checks_only_the_tail(self):
        out, prev, nxt, extra, page = walk(10, plan(30, 'fromHere'))
        self.assertEqual((prev['stop'], extra['forward'], nxt['stop']), ('exhausted', 'tail', 'exhausted'))
        self.assertEqual(out, rows(range(9, -1, -1)))
        self.assertEqual(page.pressed[-3:], ['control+end', 'shift+k', 'k'])

    def test_with_no_plan_it_walks_as_it_did(self):
        out, prev, nxt, extra, _ = walk(300, None)
        self.assertEqual((prev['stop'], prev['steps'], extra['forward']), ('cap', sweep.MAX_SWEEP_STEPS, 'fromTop'))
        self.assertEqual(walk(100, None)[:4], walk(100, {})[:4])

    def test_a_container_and_a_sweep_that_activates_what_it_reads_go_on_from_here_whatever_the_record_says(self):
        for label, on_item in (('list', None), ('landmark', None), ('link', lambda phrase: None)):
            page = ModelPage(100); out = []
            _, _, extra = sweep.walk_sweep(page, label, 'shift+k', 'k', out, set(), on_item, FAR, plan(30, 'fromTop', label))
            self.assertEqual(extra['forward'], 'fromHere', label)

    def test_the_walk_of_a_type_the_plan_does_not_cap_is_the_models_own(self):
        out, prev, *_ = walk(300, plan(30, 'fromTop', 'heading'))
        self.assertEqual((prev['stop'], prev['steps']), ('cap', sweep.MAX_SWEEP_STEPS))

    def test_a_cap_of_none_takes_no_step_and_ends_budget(self):
        out, prev, nxt, extra, _ = walk(100, plan(0, 'fromHere'))
        self.assertEqual((out, prev['stop'], prev['steps']), ([], 'budget', 0))

    def test_the_structure_sweep_hands_the_plan_to_each_walk(self):
        seen = []
        with mock.patch.object(sweep, 'collect_by_type', lambda *a, **k: ([], {'type': a[3], 'plan': k.get('plan')})):
            _, marks = sweep.structure_sweep(types.SimpleNamespace(perform=lambda key: None), FAR, leaf_walks=True, plan={'caps': {'link': 3}})
        self.assertEqual({m['plan']['caps']['link'] for m in marks}, {3}); self.assertEqual(len(marks), 7)
        with mock.patch.object(sweep, 'collect_by_type', lambda *a, **k: ([], {'type': a[3], 'plan': k.get('plan')})):
            self.assertEqual({m['plan'] for m in sweep.structure_sweep(types.SimpleNamespace(perform=lambda key: None), FAR, leaf_walks=True)[1]}, {None})


def stand_in(calls, error=None):
    """NVDA's side of a sweep: a reading that ends at the bottom, and a structure sweep that says what plan it was made under (None for the page's own)."""
    def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
        calls.append(plan)
        if plan is not None and error: raise error
        return ({'links': ['whole, link'] if plan is None else ['planned, link']}, [{'type': 'link', 'prevStop': 'budget' if plan else 'cap', 'nextStop': 'exhausted', 'forward': 'fromHere'}])
    walker = types.SimpleNamespace(perform=lambda key: None, actions=3, errors=[])
    sweep_module = types.SimpleNamespace(Walker=lambda doc, driver: walker, anchor_to_top=lambda w: None, read_through=lambda w, deadline: ([], 'repeatBottom'), structure_sweep=structure_sweep)
    reads = []
    def live_page(session): reads.append(1); return types.SimpleNamespace(b=types.SimpleNamespace(), census=dict)
    return types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=live_page), sweep=sweep_module), reads


class TheFirstElementFromTheTop(unittest.TestCase):
    """A11-869: since worker protocol 41 a walk from the top reads the element the caret lands on, and the record says it did (`head`)."""
    def test_a_heading_a_link_and_a_graphic_that_start_the_page_are_listed_once_and_within_the_cap(self):
        for label, key in (('heading', 'h'), ('link', 'k'), ('graphic', 'g')):
            out, _, nxt, extra, page = walk(100, with_head(30, label), label)
            self.assertEqual(out, rows(range(99, 69, -1), range(0, 30), label=label), label)
            self.assertEqual((extra['head'], nxt['steps'], nxt['stop']), ('read', 30, 'budget'), label)
            self.assertEqual(page.pressed[31:], ['escape', 'control+home', key, f'shift+{key}', *[key] * 29], label)

    def test_a_page_that_starts_with_text_lists_its_first_link_once_and_says_not_first(self):
        out, _, nxt, extra, page = walk(100, with_head(30), starts_with_text=True)
        self.assertEqual(out, rows(range(99, 69, -1), range(0, 30)))
        self.assertEqual((extra['head'], nxt['steps']), ('notFirst', 30))
        self.assertEqual(page.pressed[31:38], ['escape', 'control+home', 'k', 'shift+k', 'escape', 'control+home', 'k'])

    def test_a_first_element_the_walk_back_already_listed_is_not_repeated(self):
        out, _, _, extra, _ = walk(30, with_head(30))
        self.assertEqual((out, extra['head']), (rows(range(29, -1, -1)), 'read'))

    def test_a_step_off_that_hears_nothing_is_unknown_and_goes_back_to_the_top(self):
        _, _, _, extra, page = walk(1, with_head(0))
        self.assertEqual(extra['head'], 'unknown')
        self.assertEqual(page.pressed[1:], ['escape', 'control+home', 'k', 'escape', 'control+home'])

    def test_after_the_deadline_it_does_not_go_back_to_the_top(self):
        page = ModelPage(5)
        self.assertEqual(sweep.read_first_element(page, 'shift+k', 'k', [], set(), 0), 'unknown')
        self.assertEqual(page.pressed, [])

    def test_a_plan_with_no_head_for_the_type_is_the_older_walk_key_for_key(self):
        for older in (plan(30, 'fromTop'), {**plan(30, 'fromTop'), 'head': {'heading': True}}):
            out, _, _, extra, page = walk(100, older)
            self.assertEqual(out, rows(range(99, 69, -1), range(1, 31)))
            self.assertEqual(page.pressed[31:], ['escape', 'control+home', *['k'] * 30]); self.assertNotIn('head', extra)

    def test_with_no_plan_the_first_element_of_a_page_longer_than_the_models_limit_is_listed(self):
        out, _, _, extra, _ = walk(300, None)
        self.assertIn('Link 0, link', out); self.assertEqual(extra['head'], 'read')


class TheSweepOfATree(unittest.TestCase):
    URL = 'http://192.0.2.1:18600/'
    PLAN = {'caps': {'link': 3}, 'forward': {'link': 'fromHere'}}

    def plans_file(self, plans):
        directory = tempfile.TemporaryDirectory(); self.addCleanup(directory.cleanup)
        path = os.path.join(directory.name, 'plans.json')
        with open(path, 'w') as f: f.write(plans if isinstance(plans, str) else json.dumps(plans))
        return path

    def swept(self, environment, url=URL, error=None):
        calls = []; modules, reads = stand_in(calls, error)
        with mock.patch.dict(os.environ, environment, clear=False):
            found = sweeper.sweep_snapshot(dict(converted('tree.json.gz'), sel=None, t=0, url=url), modules)
        return found, calls, reads

    def test_with_no_plan_file_it_is_swept_as_it_was_and_has_no_planned_key(self):
        with mock.patch.dict(os.environ): os.environ.pop(sweeper.PLANS_FILE, None); found, calls, reads = self.swept({})
        self.assertNotIn('planned', found); self.assertEqual((calls, len(reads)), ([None], 2))      # the fixture's `repeatBottom` reads the tree again with its link to the top

    def test_a_page_the_file_names_is_swept_again_under_its_plan_from_a_reading_of_its_own(self):
        _, plain_calls, plain_reads = self.swept({})
        found, calls, reads = self.swept({sweeper.PLANS_FILE: self.plans_file({self.URL: self.PLAN})})
        self.assertEqual(calls, [None, self.PLAN]); self.assertEqual(len(reads), len(plain_reads) + 1)      # one reading more, of the tree the page's own sweep was made from (with the link to the top shown, as that was)
        self.assertEqual(found['planned'], {'plan': self.PLAN, 'readThrough': {'stop': 'repeatBottom', 'steps': 0}, 'lists': {'links': ['planned, link']}, 'walks': {'link': {'forward': 'fromHere', 'prevStop': 'budget', 'nextStop': 'exhausted'}}, 'errors': []})

    def test_the_plan_a_walk_is_made_under_is_the_one_the_record_gives_with_and_without_head(self):
        for given in (self.PLAN, {**self.PLAN, 'head': {'link': True}}):
            found, calls, _ = self.swept({sweeper.PLANS_FILE: self.plans_file({self.URL: given})})
            self.assertEqual((found['planned']['plan'], calls[-1]), (given, given))

    def test_a_walks_mark_keeps_what_it_says_of_the_first_element(self):
        self.assertEqual(sweeper.walk_mark({'forward': 'fromTop', 'head': 'notFirst', 'found': 3}), {'forward': 'fromTop', 'head': 'notFirst'})

    def test_the_pages_own_lists_do_not_change_where_there_is_a_plan(self):
        plain, *_ = self.swept({}); planned, *_ = self.swept({sweeper.PLANS_FILE: self.plans_file({self.URL: self.PLAN})})
        self.assertEqual({k: v for k, v in planned.items() if k not in ('planned', 'ms')}, {k: v for k, v in plain.items() if k != 'ms'})

    def test_the_address_is_found_with_or_without_its_fragment(self):
        path = self.plans_file({self.URL: self.PLAN})
        self.assertIn('planned', self.swept({sweeper.PLANS_FILE: path}, url=self.URL + '#main')[0])

    def test_a_page_the_file_does_not_name_a_file_that_is_not_there_and_one_that_is_not_json_are_swept_as_before(self):
        for given in (self.plans_file({'http://other/': self.PLAN}), self.plans_file('not json'), self.plans_file([1]), self.plans_file({self.URL: 'caps'}), self.plans_file({self.URL: {'forward': {}}}), self.plans_file({self.URL: {'caps': {}, 'forward': [1]}}), self.plans_file({self.URL: {'caps': {}, 'head': 3}}), '/no/such/file'):
            self.assertNotIn('planned', self.swept({sweeper.PLANS_FILE: given})[0], given)

    def test_a_sweep_under_the_plan_that_fails_leaves_the_pages_own_and_says_so(self):
        found, calls, _ = self.swept({sweeper.PLANS_FILE: self.plans_file({self.URL: self.PLAN})}, error=RuntimeError('boom'))
        self.assertEqual(found['planned'], {'plan': self.PLAN, 'error': 'RuntimeError: boom'}); self.assertEqual(found['lists'], {'links': ['whole, link']})


if __name__ == '__main__': unittest.main()
