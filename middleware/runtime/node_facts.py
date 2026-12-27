"""What a node's role, style and attributes say of it: its role, its default action's words, which roles make sets and tables, colours and sizes, and where its name and description are from (axtree.py)."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'roles.json'))).items()}      # Chromium's Role enum: number -> chrome.automation's name
# Roles that Chromium 156 numbers beyond roles.json (made from 155's ax_enums.mojom), as the companion extension names them for the same elements in Playwright 1.64.1's Chromium (156.0.8078.4): a native <select> and a grid cell.
# A number is taken for the role only where the protocol's own name for the node is the one it had there, so that a build that numbers something else 209 or 212 is not misread.
# 210: the <summary> of a <details name=...> (an exclusive accordion), which Chromium 159 and 160 number beyond roles.json too and which the protocol names `DisclosureTriangleGrouped` (A11-740).
ADDED_ROLES = {(209, 'combobox'): 'comboBoxSelect', (210, 'DisclosureTriangleGrouped'): 'disclosureTriangleGrouped', (212, 'gridcell'): 'gridCell'}


def role_of(ax):
    """chrome.automation's name for the role of a DevTools AX node: its `chromeRole` number in roles.json, else one of ADDED_ROLES, else `unknown`."""
    number = (ax.get('chromeRole') or {}).get('value')
    return ROLES.get(number) or ADDED_ROLES.get((number, (ax.get('role') or {}).get('value')), 'unknown')


# The default action verb Chromium gives a node (AXObject::Action, ax_object.cc): a text field activates, a checkable control checks (or unchecks), and the roles below have their own verb. Anything else is `click` when
# the node itself is what a click acts on (a listener the page put on it, or a native control of the kinds in CLICK_INPUTS), and `clickAncestor` when it is something above it. NVDA says "clickable" for `click` only.
ACTION_VERB = {'button': 'press', 'disclosureTriangle': 'press', 'disclosureTriangleGrouped': 'press', 'link': 'jump', 'listBoxOption': 'select', 'menuItem': 'select', 'menuListOption': 'select',
               'comboBoxMenuButton': 'open', 'comboBoxSelect': 'open', 'popUpButton': 'open', 'textField': 'activate', 'searchBox': 'activate', 'textFieldWithComboBox': 'activate'}
RANGE_ROLES = {'slider', 'spinButton', 'progressIndicator', 'meter', 'scrollBar', 'splitter'}
CHECKABLE = {'checkBox', 'menuItemCheckBox', 'menuItemRadio', 'radioButton', 'switch', 'toggleButton'}
CLICK_INPUTS = {'color', 'date', 'datetime-local', 'month', 'week', 'time'}      # <input> types that Chromium gives a verb of their own kind: the default, `click`
# Which roles are ordered sets and which are their items, and which a set looks through to find them (ui/accessibility/ax_role_properties.cc IsSetLike, IsItemLike; AXNode::IsIgnoredContainerForOrderedSet, SetRoleMatchesItemRole in ax_node.cc).
SET_LIKE = {'comboBoxSelect', 'descriptionList', 'docBibliography', 'feed', 'group', 'list', 'listBox', 'listGrid', 'menu', 'menuBar', 'menuListPopup', 'popUpButton', 'radioGroup', 'tabList', 'tree', 'treeGrid'}
# the roles whose nodes carry the role attribute's words: those whose `xml-roles` the stand-in makes (emu/standin.py `XML_ROLES`), and those of the elements that can take the focus, which NVDA hides where the words
# have `presentation` (emu/standin.py `PRESENTATION_ROLE`; a focusable <div> is a `genericContainer`)
XML_ROLE_NODES = {'article', 'figure', 'region', 'switch', 'main', 'navigation', 'header', 'footer', 'banner', 'treeGrid', 'gridCell', 'complementary', 'contentInfo', 'form', 'search', 'tabPanel', 'dialog', 'alertDialog',
                  'link', 'button', 'toggleButton', 'popUpButton', 'disclosureTriangle', 'disclosureTriangleGrouped', 'checkBox', 'radioButton', 'textField', 'searchBox', 'textFieldWithComboBox', 'comboBoxSelect', 'listBox', 'spinButton',
                  'slider', 'date', 'dateTime', 'inputTime', 'colorWell', 'listBoxOption', 'menuItem', 'menuItemCheckBox', 'menuItemRadio', 'tab', 'treeItem', 'genericContainer', 'paragraph', 'heading', 'image', 'list', 'listItem'}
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
    return 'none'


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
