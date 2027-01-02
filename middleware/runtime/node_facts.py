"""What a node's role, style and attributes say of it: its role, its default action's words, which roles make sets and tables, colours and sizes, and where its name and description are from (axtree.py)."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'roles.json'))).items()}      # Chromium's Role enum: number -> chrome.automation's name


def role_of(ax):
    """chrome.automation's name for the role of a DevTools AX node: its `chromeRole` number in roles.json, else `unknown`. The number alone says it, whatever the protocol calls the node: the Role enum is the same in every
    build emu/tables.json records, and roles.json is held to it (`emu/gen_tables.py`, A11-1056)."""
    return ROLES.get((ax.get('chromeRole') or {}).get('value'), 'unknown')


# The default action verb Chromium gives a node (AXObject::Action, ax_object.cc): a text field activates, a checkable control checks (or unchecks), and the roles below have their own verb. Anything else is `click` when
# the node itself is what a click acts on (a listener the page put on it, or a native control of the kinds in CLICK_INPUTS), and `clickAncestor` when it is something above it. NVDA says "clickable" for `click` only.
ACTION_VERB = {'button': 'press', 'disclosureTriangle': 'press', 'disclosureTriangleGrouped': 'press', 'link': 'jump', 'listBoxOption': 'select', 'menuItem': 'select', 'menuListOption': 'select',
               'comboBoxMenuButton': 'open', 'comboBoxSelect': 'open', 'popUpButton': 'open', 'textField': 'activate', 'searchBox': 'activate', 'textFieldWithComboBox': 'activate'}
RANGE_ROLES = {'slider', 'spinButton', 'progressIndicator', 'meter', 'scrollBar', 'splitter'}
CHECKABLE = {'checkBox', 'menuItemCheckBox', 'menuItemRadio', 'radioButton', 'switch', 'toggleButton'}
CLICK_INPUTS = {'color', 'date', 'datetime-local', 'month', 'week', 'time'}      # <input> types that Chromium gives a verb of their own kind: the default, `click`
# Which roles are ordered sets and which are their items, and which a set looks through to find them (ui/accessibility/ax_role_properties.cc IsSetLike, IsItemLike; AXNode::IsIgnoredContainerForOrderedSet, SetRoleMatchesItemRole in ax_node.cc).
SET_LIKE = {'comboBoxSelect', 'descriptionList', 'docBibliography', 'feed', 'group', 'list', 'listBox', 'listGrid', 'menu', 'menuBar', 'menuListPopup', 'popUpButton', 'radioGroup', 'tabList', 'tree', 'treeGrid'}
# the roles whose nodes carry the role attribute's words. NVDA hides any node that takes the focus and has the word `presentation` there (gecko_ia2.cpp:709-712), whatever its role, and Chromium leaves such an element the
# role of its own tag, so that is every role but the live regions', which the attribute itself gives (an <output> is a `status` by its tag, and is the one element this leaves out). The stand-in sends the words of a role it
# makes no `xml-roles` for only where they have that word (emu/standin.py `ia2_attrs`)
XML_ROLE_NODES = (frozenset(ROLES.values()) | {'unknown'}) - {'alert', 'log', 'marquee', 'status', 'timer'}
ITEM_LIKE = {'article', 'comment', 'disclosureTriangle', 'disclosureTriangleGrouped', 'listItem', 'menuItem', 'menuItemRadio', 'tab', 'menuItemCheckBox', 'treeItem', 'listBoxOption', 'menuListOption', 'radioButton', 'term'}
SET_TRANSPARENT = {'cell', 'details', 'labelText', 'layoutTableCell', 'layoutTableRow', 'listItem', 'genericContainer', 'gridCell', 'row', 'scrollView', 'unknown'}
ITEMS_OF = {'feed': {'article'}, 'list': {'listItem'}, 'group': {'comment', 'listItem', 'menuItem', 'menuItemRadio', 'menuItemCheckBox', 'listBoxOption', 'treeItem'}, 'menu': {'menuItem', 'menuItemRadio', 'menuItemCheckBox'},
            'menuBar': {'menuItem', 'menuItemRadio', 'menuItemCheckBox'}, 'tabList': {'tab'}, 'tree': {'treeItem'}, 'treeItem': {'treeItem'}, 'listBox': {'listBoxOption'},
            'menuListPopup': {'menuListOption', 'menuItem', 'menuItemRadio', 'menuItemCheckBox'}, 'radioGroup': {'radioButton'}, 'descriptionList': {'term'}, 'comboBoxSelect': {'menuListPopup'}}


def item_matches(set_role, item_role):
    return item_role in ('disclosureTriangle', 'disclosureTriangleGrouped') or item_role in ITEMS_OF.get(set_role, ())


CELL_ROLES = {'cell', 'gridCell', 'columnHeader', 'rowHeader'}
ROW_GROUP_TAGS = {'thead', 'tbody', 'tfoot'}
MAX_COLSPAN = 1000
# What a node holds for what NVDA's buffer did with it (rules.md `rendered-alone`): axtree.py writes the one, predictor/read_again.py reads it and writes the other, which emu/standin.py reads.
REMADE = 'remadeSinceLoad'      # a `::before` or `::after` whose image Chromium made anew between the load and the read
GRAPHIC_ROLES = ('canvas', 'docCover', 'graphicsSymbol', 'image', 'svgRoot')      # the roles the platform gives NVDA as a graphic
RENDERED_ALONE = 'renderedAlone'      # where a render of NVDA's began: nothing above the node told it to leave out an unlabelled graphic
NAMED_WHILE_EMPTY = 'namedWhileEmpty'      # NVDA wrote the node's name before its content: it rendered the node again and reused all that has text in it (rules.md `named-while-empty`)
RENDERED_WITHOUT_TEXT = 'renderedWithoutText'      # NVDA rendered the node again and wrote no text in it: what it holds was reused (rules.md `blank-after-reused`)
TABLE_ROLES = {'table', 'grid', 'treeGrid'}
SELECTING_CONTAINERS = ('comboBoxGrouping', 'comboBoxMenuButton', 'grid', 'listBox', 'listGrid', 'menu', 'menuBar', 'menuListPopup', 'radioGroup', 'tabList', 'toolbar', 'tree', 'treeGrid')      # `ui::IsContainerWithSelectableChildren`
TEXT_FIELDS = ('textField', 'searchBox', 'textFieldWithComboBox', 'spinButton')


COLOURS = {}      # the colours and sizes a page uses are few and each is asked about for every node


def argb(css):
    if css not in COLOURS:
        m = re.match(r'rgba?\(\s*(\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?', css or '')
        if not m: COLOURS[css] = None
        else:
            r, g, b = (int(x) for x in m.groups()[:3]); a = 255 if m.group(4) is None else round(float(m.group(4)) * 255)
            COLOURS[css] = (a << 24) | (r << 16) | (g << 8) | b
    return COLOURS[css]


SIZES = {}


def px(css):
    if css not in SIZES:
        m = re.match(r'([\d.]+)px', css or ''); SIZES[css] = float(m.group(1)) if m else None
    return SIZES[css]


def description_from(attributes):
    """What an element's description is from, as chrome.automation's `descriptionFrom` says it, by the element's attributes."""
    return 'relatedElement' if attributes.get('aria-describedby') else 'title' if attributes.get('title') else 'ariaDescription'


def name_from(sources):
    """Which of the name's sources gave it: the first that has a value and was not superseded."""
    for src in sources or []:
        if src.get('superseded') or not src.get('value', {}).get('value'): continue
        if src['type'] == 'contents': return 'contents'
        if src['type'] == 'attribute': return {'title': 'title', 'value': 'value'}.get(src.get('attribute'), 'attribute')
        if src['type'] == 'relatedElement': return 'caption' if src.get('nativeSource') == 'tablecaption' else 'relatedElement'
        if src['type'] == 'placeholder': return 'placeholder'
        return 'attribute'
    # `alt=""` is a name the author gave as empty, which NVDA tells from none at all (gecko_ia2.cpp:1263): the source has a value, an empty one, where an element with no `alt` has a source with none (A11-1083)
    if any(src.get('attribute') == 'alt' and 'value' in src for src in sources or []): return 'attributeExplicitlyEmpty'
    return 'none'


def edge_words(name):
    """The name the browser gives a control it makes for a video or an audio, in the words of the fleet's Edge: its mute button is `un-mute` where Chromium's is `unmute`. Measured on Edge 156 (A11-1157) over a page of the controls a
    browser names itself (file, date and time fields, submit and reset, details, and what a video and an audio have): no other name differs."""
    return 'un-mute' if name == 'unmute' else name


LABEL_SOURCES = ('label', 'labelfor', 'labelwrapped')      # the protocol's `nativeSource` of a name taken from an element's <label>


def title_under_empty_label(sources):
    """The title of a field whose <label> has no words, as the protocol lists it: `superseded`, after the label that emptied the name (A11-781). chrome.automation, the tree a screen reader is given, names the field by that title
    (`Search for:`, `nameFrom: title`). A name from `aria-labelledby` or `aria-label`, a label with words and a placeholder are none of this: they are left as the protocol gave them (a placeholder alone names nothing there)."""
    sources = sources or []
    for i, src in enumerate(sources):
        if src.get('nativeSource') in LABEL_SOURCES and src.get('type') == 'relatedElement' and 'value' in src and not src['value'].get('value'):
            if any(before.get('value', {}).get('value') for before in sources[:i]): return None
            return next((later['value']['value'] for later in sources[i + 1:] if later.get('type') == 'attribute' and later.get('attribute') == 'title' and later.get('value', {}).get('value')), None)
    return None
