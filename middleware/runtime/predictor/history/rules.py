"""Our own code between Chromium and NVDA (A11-1137): the functions that change what NVDA is given, and the row of middleware/docs/rules.md each follows, or None where there is none.
test_a11_1137_history.py holds that every function here exists and every id is a row."""

# module (of middleware/runtime, else of emu), function, then the row by property; `*` is every property the row does not name
CHANGES = {
    'predictor.control_note': {'as_noted': {'name': 'name', 'description': 'name', 'value': 'field-value', 'placeholder': 'field-value', '*': 'stop-states'}, 'as_worded': {'*': 'name'}},
    'predictor.as_at_focus': {'focused_on': {'state.offscreen': 'off-screen', '*': None}, 'with_number_selected': {'*': None}, 'with_tab_selected': {'*': None},
                              'with_node_told': {'*': 'name'}, 'not_yet_shut': {'*': 'stop-states'}, 'set_as_at_focus': {'*': None}},
    'predictor.names': {'redrawn': {'*': 'name'}},
    'predictor.read_again': {'keep_read_actions': {'*': 'clickable'}, 'keep_read_words': {'*': 'name'}, 'keep_rendered_alone': {'*': 'rendered-alone'}, 'with_expansion_as_before': {'*': 'stop-states'}, 'as_buffered': {'*': 'name'}},
}
CALCULATED = {      # what standin.PN works out of the node for NVDA, by the name it has in a row
    'msaaState': ('msaa_state', 'stop-states'),
    'ia2State': ('ia2_state', 'stop-states'),
    'ia2Role': ('ia2_role', 'role'),
}
FROM_THE_REPORT = ('as_noted', 'as_worded')      # these take what the page reported at NVDA's moment, and not what a tree held


def rule_of(rules, prop): return rules.get(prop, rules['*'])
