"""The script the page runs (`LISTENER`, put in by frame_listening.py) and the question it is asked about itself (`PAGE_FACTS_JS`, cdp.py)."""

LISTENER = r"""(() => {
  if (window.__aeKeys) return; window.__aeKeys = true;
  const words = x => (x || '').replace(/\s+/g, ' ').trim();
  const visible = el => !el.checkVisibility || el.checkVisibility({visibilityProperty: true});
  // The element's text with the `alt` of its pictures, in order, but not of what is `aria-hidden`. A link of pictures (a logo) has no other name to guess it by. Sent with a `focusin` only, and apart from `names`:
  // a dialog or an error is reported again when its names change, and a picture that comes into one is no news. `localName` is in lower case in HTML and XHTML alike.
  const pictureText = el => [...el.childNodes].map(n => n.nodeType === 3 ? n.data : n.nodeType !== 1 || n.getAttribute('aria-hidden') === 'true' ? '' : n.localName === 'img' ? n.alt : pictureText(n)).join(' ');
  const pictured = el => el.querySelector('img') ? words(pictureText(el)).slice(0, 200) : '';
  const nameSources = el => {      // what the element's accessible name may be made of, each with its source
    const out = [['label', el.getAttribute('aria-label')], ['title', el.getAttribute('title')], ['alt', el.getAttribute('alt')], ['placeholder', el.getAttribute('placeholder')],
      ['value', el.value && /^(button|submit|reset)$/.test(el.type) ? el.value : null], ['text', words(el.textContent).slice(0, 200)]];
    for (const [i, l] of [...(el.labels || [])].entries()) out.push(['for' + i, words(l.textContent)]);
    for (const [i, id] of words(el.getAttribute('aria-labelledby')).split(' ').entries()) { const tree = el.getRootNode(), r = id && (tree.getElementById ? tree : document).getElementById(id); if (r) out.push(['by' + i, words(r.textContent)]); }      // an id is its own tree's (an element a page has removed has none)
    return out.filter(([, text]) => words(text));
  };
  const names = el => nameSources(el).map(([, text]) => words(text));      // the runtime matches one of them to the tree's node
  const where = () => { let a = document.activeElement; while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement; return a ? {tag: a.tagName, type: a.type || null, editable: !!(a.isContentEditable || /^(INPUT|TEXTAREA)$/.test(a.tagName)), ...(a === document.body ? {title: document.title} : {})} : null; };      // `title`: the document has the focus, and NVDA+Tab reads its name live (predictor/matching.py)
  // Set by `__aeStop`, where a runtime that attached to a page that was open leaves it: nothing is told from then on, and what is still set to run does nothing
  let stopped = false;
  const timers = new Set();      // the one-shot timers still to run, for `__aeStop`
  const pend = (set, then, ms) => { const id = set(() => { timers.delete(id); then(); }, ms); timers.add(id); };
  const newId = () => Math.random().toString(36).slice(2);
  let documentId = newId();      // one for each document: the guard above lets the script in once; a document opened anew (`document.open`, as `setContent` does) is another, and has its own (see `arm`)
  const send = o => { if (stopped) return; try { window.__ae(JSON.stringify({t: Date.now(), url: location.href, ...(window === window.top ? {doc: documentId} : {}), ...o})); } catch (x) {} };      // `doc`: which document of the page an event is of, as the tree's (a frame's own is not the page tree's)
  // An agreement run notes the page's one-shot timers for the reading to wait for (sample-suite `tests/corpus/focus-timers.ts`). This script's own are set past that noting; a user's run has none.
  const timerNotes = () => window[Symbol.for('a11yFocusTimers')];
  const unnoted = fallback => timerNotes()?.unnoted ?? fallback;
  // A note that something changed, for the runtime to read the tree again after (the tree comes through this port: axtree.py). One note at a time, a moment after the change.
  let ticking = false, again = null;
  // A `load` note that waits is not written over: the predictor takes it for the moment NVDA builds its buffer (snapshots.py `before_the_load_handlers`; A11-1283). It is the one that waits, after `readystatechange`'s.
  const tick = why => { if (ticking) { if (again !== 'load' && (why !== 'scripted-key' || !again)) again = why; return; } ticking = true; send({e: 'tick', why}); pend(unnoted(setTimeout), () => { ticking = false; if (again) { const w = again; again = null; tick(w); } }, 20); };
  // A `keyup` that a script dispatched is no key of the test's (predict.py `KEY_READS`): the tree is read for it all the same, under a reason of its own, which never takes the place of another that waits.
  const ticks = ['input', 'change', 'keyup', 'load', 'hashchange', 'popstate', 'pageshow', 'readystatechange', 'scroll'].map(type => [type, e => tick(type === 'keyup' && !e.isTrusted ? 'scripted-key' : type)]);      // one handler each, made once: `arm` can add them again and none is doubled
  tick('installed');
  const onScroll = () => { last.scroll = Date.now(); };
  // Chromium makes the image of a `::before` or `::after` anew when the pseudo-element is restyled, and NVDA then renders what holds it alone (rules.md `rendered-alone`). NVDA builds its buffer at the load, and the
  // runtime's first tree of the loaded page may come after a restyle that no comparison of two trees shows: so what each generated pseudo-element is at the load is noted, in the open shadow trees and the frames of this
  // origin too. `__aeTakeRemadeCount` counts those that have their image anew since, for the first whole read after the load alone, which drops the note: a later restyle is seen between two trees.
  // `__aeTakeRemadeElements` gives them: [element, 'before' or 'after', ...]. An element can be of a frame that has gone, and a page can have put its own in place of what is asked of it: such a one is left out.
  const DRAWS_IMAGE = /(^|[\s(])(url|image-set|-webkit-image-set|cross-fade|-webkit-cross-fade|[a-z-]*gradient)\(/;
  const generated = (el, kind) => { const style = el.ownerDocument.defaultView.getComputedStyle(el, '::' + kind); return ['none', 'normal'].includes(style.content) || style.display === 'none' ? null : style; };
  const imageStyle = style => DRAWS_IMAGE.test(style.content.replace(/"(\\.|[^"\\])*"/g, '""')) ? [...style].map(name => style.getPropertyValue(name)).join(';') : '';
  const elementsOf = (root, out) => {
    for (const el of root.querySelectorAll('*')) {
      out.push(el);
      if (el.shadowRoot) elementsOf(el.shadowRoot, out);
      try { if (el.contentDocument) elementsOf(el.contentDocument, out); } catch (x) {}      // a frame of another origin is read as a page of its own
    }
    return out;
  };
  let atLoad = [], remade = [];
  const ofEach = (all, ask) => all.flatMap(one => { try { return ask(one); } catch (x) { return []; } });
  const noteGenerated = () => {
    atLoad = ofEach(elementsOf(document, []), el => ofEach(['before', 'after'], kind => { const style = generated(el, kind); return style ? [[el, kind, imageStyle(style)]] : []; }));
  };
  window.__aeTakeRemadeCount = () => {
    if (!atLoad.length) return 0;
    remade = ofEach(atLoad, ([el, kind, was]) => {
      const style = el.isConnected && generated(el, kind), now = style ? imageStyle(style) : '';
      return now && now !== was ? [el, kind] : [];
    });
    atLoad = [];
    return remade.length / 2;
  };
  window.__aeTakeRemadeElements = () => { const held = remade; remade = []; return held; };
  // Where the test asked to follow NVDA's focus (`followNvdaFocus`), a plain Tab is held here, inside its own keydown: the page is paused, the runtime says which element NVDA's override goes to (tab_hold.py), and it
  // is focused before the key's handling ends, so the focus events have been heard by then and no time is waited. The runtime knows its pause by this function's name. With no runtime to pause it, it says nothing.
  const follows = window.__aeFollowsNvda === true;
  const topWindow = () => { let w = window; try { while (w !== w.parent && w.parent.document) w = w.parent; } catch (x) {} return w; };
  function __aeHeldTab() { const top = topWindow(); top.__aeTarget = null; debugger; const target = top.__aeTarget; top.__aeTarget = null; return target; }
  // Focuses the element and says whether it was seen to take the focus: its own `focus` event, or the focus read back where it had it already.
  const takesTheFocus = target => {
    let heard = false;
    const hear = () => { heard = true; };
    target.addEventListener('focus', hear, true);
    target.focus();
    target.removeEventListener('focus', hear, true);
    return heard || target.getRootNode().activeElement === target;
  };
  const onKeydown = e => {
    if (!e.isTrusted) return;
    endFocusNote('next-key');
    take('next-key', e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey && !!(where() || {}).editable);      // the state this stop ended in, read before the page hears the key
    begun = null; passedOn = false;      // a focus that a key finds with no `focusin` (one blurred at once) is not passed on to what the key reaches
    last.key = Date.now(); if (e.key === 'Tab') { last.tab = last.key; last.backward = e.shiftKey; }      // the trigger's guess for a dialog (`triggerAt`)
    const held = follows && e.key === 'Tab' && !e.ctrlKey && !e.altKey && !e.metaKey;
    send({e: 'keydown', key: e.key, code: e.code, ctrl: e.ctrlKey, alt: e.altKey, meta: e.metaKey, shift: e.shiftKey, at: where(), ...(held ? {held: true} : {})});
    if (!held) return;
    const target = __aeHeldTab();
    send({e: 'let-go'});      // the pause can outlast the time a focus move has to be its key's: that time starts here
    const seen = !!target && takesTheFocus(target);      // the move is told only where it was seen (tab_hold.py): an element of a frame of another origin is not handed to this window
    if (seen) { e.preventDefault(); e.stopImmediatePropagation(); }      // NVDA does not send the page a Tab it overrides; one that moved nothing is the browser's
    send({e: 'moved', seen});
  };
  // The single characters CSS draws of its own in the element as it takes the focus (`::before` and `::after` of what is shown and not `aria-hidden`, in its first 100 elements), from U+2100 up (predict.py
  // `DRAWN_FROM`), in the order the tree has them, such as the arrow of an icon font. A style of its own can change them (`:focus`), NVDA reads the ones shown then, and no tree need be read while the element has the focus (predict.py `redrawn`).
  const drawn = el => {
    try {      // a focus that is not told of is worse than one told of without this
      let out = '', seen = 0;
      const mark = (each, which) => { const style = getComputedStyle(each, which), one = style.display !== 'none' && style.visibility === 'visible' && /^"(.)"$/u.exec(style.content); if (one && one[1].codePointAt(0) >= 0x2100) out += one[1]; };
      const visit = each => {
        if (++seen > 100 || each.getAttribute('aria-hidden') === 'true') return;
        if (each !== el && getComputedStyle(each).display !== 'contents' && !each.checkVisibility()) return;      // `checkVisibility` says no of an element with no box, whose content is shown all the same
        mark(each, '::before'); for (const child of each.children) visit(child); mark(each, '::after');
      };
      visit(el); return out;
    } catch (x) { return null; }      // not known, which is not the same as nothing drawn: the runtime counts it (`drawnUnread`)
  };
  // The element that took the focus is kept, numbered, until the runtime has asked the browser which DOM node it is (cdp.py `_resolve`): the focus may have moved on by then, and the names above are only a guess at the tree's.
  // Inside a shadow tree, an event says only the tree's host to a listener outside it: the element is the first of the event's path. A move between two elements of one tree is not told outside it at all, so each
  // tree the focus is seen in or on the host of is listened on as well, and an event that two listeners hear is told once. A closed tree's path starts at its host, which is then what is told.
  const focused = window.__aeFocused = new Map(); let focusSeq = 0;
  const heard = new WeakSet(), listened = new WeakSet();      // every event told, and not the last alone: a page's own handler may move the focus on before the next listener hears this one
  const hostOf = node => { const tree = node.getRootNode(); return tree.nodeType === 11 ? tree.host : null; };      // of a shadow tree only: a document's `host` may be a form or a picture of that name
  const listenedTrees = [], framesHeard = [];      // for `__aeStop`: held weakly, as a page may drop them long before it
  const listen = tree => { if (tree && tree.nodeType === 11 && !listened.has(tree)) { listened.add(tree); listenedTrees.push(new WeakRef(tree)); tree.addEventListener('focus', onFocusBegun, true); tree.addEventListener('focusin', onFocus, true); } };
  const listenAround = el => { for (let n = el; hostOf(n); n = hostOf(n)) listen(n.getRootNode()); };      // every shadow tree `el` is in
  const inDialog = el => { for (let n = el; n; n = hostOf(n)) if (n.closest('dialog, [role="dialog"], [role="alertdialog"]')) return true; return false; };
  // Whether the element is shown as it takes the focus: the tree is read some time later, when a menu may have closed and the browser calls the stop hidden (predict.py `shown_on_focus`). `null` where the check threw.
  const shown = el => {
    try {
      if (!visible(el)) return false;
      for (let n = el; n; n = hostOf(n)) if (n.closest('[aria-hidden="true"]')) return false;      // out of a shadow tree too, as `inDialog` goes      // out of a shadow tree too, as `inDialog` goes
      return true;
    } catch (x) { return null; }
  };
  // How many elements of the focused element's own kind (same tag and `role`) are shown as it takes the focus, after the page's own `focus` handlers, and again with the reading, where its kind has a position in a set. The tree is read some time
  // later, when a page that loads more as the focus scrolls it may hold a larger set (predict.py `set_as_at_focus`, A11-991).
  const IN_SET_TAGS = ['article', 'li', 'option', 'dt'], IN_SET_ROLES = ['article', 'comment', 'listitem', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'tab', 'term', 'treeitem'];
  const ofKind = el => {
    const tag = el.localName, role = el.getAttribute('role');
    if (!IN_SET_TAGS.includes(tag) && !IN_SET_ROLES.includes(role)) return {};
    try { return {ofKind: [...el.getRootNode().querySelectorAll(CSS.escape(tag))].filter(n => n.getAttribute('role') === role && shown(n)).length}; } catch (x) { return {}; }      // the move is told whatever the count does
  };
  // A control's own properties, as they are at this moment: NVDA reads them live, and the tree is read later, after the page or the test may have changed them (predictor/control_note.py, A11-1110). Made at the two
  // moments NVDA reads: at the focus (the `focusin`'s, and again `at-focus`, below) and with the reading. Only what the element has; a string over CUT is left out, and so is one that would take the note over MOST bytes, for the tree to answer. A password is
  // sent as that many bullets and never as its characters.
  const CUT = 200, MOST = 2048;
  const TYPED_INTO = /^(text|search|email|url|tel|password|number)$/;
  const TOGGLED = /^(true|false|mixed)$/, MEDIA = /^(video|audio)$/;
  const bytes = new TextEncoder();
  const attribute = (el, name) => (el.getAttribute('aria-' + name) || '').toLowerCase();
  // Blink hands `aria-disabled` down the flat tree (through slots and out of shadow trees), and the nearest element that says either way decides
  const isDisabled = el => {
    if (el.matches(':disabled')) return true;
    for (let n = el; n; n = flatParent(n)) { const said = attribute(n, 'disabled'); if (said === 'true' || said === 'false') return said === 'true'; }
    return false;
  };
  // The states the element says it is in. A native checkbox or radio is what it is, whatever `aria-checked` says of it (`AXObject::DetermineCheckedState`)
  const statesOf = (el, ticked) => {
    const states = {}, flag = (name, said) => { if (TOGGLED.test(said)) states[name] = said === 'mixed' ? said : said === 'true'; };
    if (ticked) states.checked = el.type === 'checkbox' && el.indeterminate ? 'mixed' : el.checked; else flag('checked', attribute(el, 'checked'));
    flag('pressed', attribute(el, 'pressed'));
    if (attribute(el, 'selected') !== 'mixed') flag('selected', attribute(el, 'selected'));
    if (el.localName === 'option') states.selected = el.selected;
    flag('expanded', attribute(el, 'expanded'));
    if (el.localName === 'summary' && el.parentElement && el.parentElement.localName === 'details') states.expanded = el.parentElement.open;
    if (!MEDIA.test(el.localName)) states.disabled = isDisabled(el);      // a video that failed to load is told as unavailable by another rule (media_notice.py)
    if (ticked || el.localName === 'select') states.required = !!el.required || attribute(el, 'required') === 'true';
    return states;
  };
  // What a field that is typed into holds, and the marks it has with that
  const noteField = (el, control, hold, host) => {
    const input = el.localName === 'input', said = attribute(el, 'invalid'), required = !!el.required || attribute(el, 'required') === 'true';
    // As Blink has it (`AXNodeObject::GetInvalidState`, `IsValidFormControl`): what `aria-invalid` says, else the control's own check, which is not held against an empty required field
    const failed = () => !!el.validity && (el.validity.customError || (el.willValidate && !el.validity.valid && !(required && el.value === '')));
    Object.assign(control, {required, readOnly: !!el.readOnly || attribute(el, 'readonly') === 'true', invalid: said ? said !== 'false' : failed()});
    hold('placeholder', el.getAttribute('placeholder') || '');
    // a number field with what is no number has no `value`, and one said in words is not its digits
    if (!(input && (el.validity.badInput || el.hasAttribute('aria-valuetext')))) hold('value', host ? el.innerText : input && el.type === 'password' ? '\u2022'.repeat(el.value.length) : el.value);
    if (typeof el.selectionStart === 'number' && 'value' in control) control.sel = [el.selectionStart, el.selectionEnd];
  };
  // An `aria-valuenow` that is no number, or lies outside the range, is not what Blink holds: the tree's is told then
  const rangeNumber = el => {
    const read = name => { const said = attribute(el, name); return said.trim() === '' ? NaN : Number(said); };
    const now = read('valuenow'), bounded = /^(slider|scrollbar|meter|progressbar|separator)$/.test(el.getAttribute('role'));
    const least = Number.isNaN(read('valuemin')) ? (bounded ? 0 : -Infinity) : read('valuemin'), most = Number.isNaN(read('valuemax')) ? (bounded ? 100 : Infinity) : read('valuemax');
    return Number.isFinite(now) && now >= least && now <= most ? el.getAttribute('aria-valuenow') : null;
  };
  // The words of a select's option as the screen shows them, which are the select's value in Blink (`ax_node_object.cc:5009/5031`, `InnerElement().GetInnerTextWithoutUpdate()`): `text-transform` is in them.
  // Null, so that the tree's is told, for a change of the letters other than their case, and for a select that is shown by a button of the page's own
  const asShown = (el, text) => {
    const {textTransform, appearance} = getComputedStyle(el), lang = (el.closest('[lang]') || el).lang;
    if (appearance === 'base-select') return null;
    if (textTransform === 'none') return text;
    const locale = /^[a-z]{2,3}(-|$)/i.test(lang) ? lang.slice(0, 3).split('-')[0] : 'en', upper = x => x.toLocaleUpperCase(locale);
    if (textTransform === 'uppercase') return upper(text);
    if (textTransform === 'lowercase') return text.toLocaleLowerCase(locale);
    if (textTransform !== 'capitalize') return null;
    return Array.from(new Intl.Segmenter(locale, {granularity: 'word'}).segment(text), ({segment}) => segment.replace(/^./u, upper)).join('');
  };
  // What a range or a select holds. A range's words (`aria-valuetext`) come before its number; a native range's number is its own, whatever `aria-valuenow` says, as a meter's and a progress bar's are
  const noteValues = (el, field, hold) => {
    const native = field || /^(meter|progress)$/.test(el.localName), spoken = el.getAttribute('aria-valuetext');
    const number = el.localName === 'input' && el.type === 'range' ? el.value : native ? null : rangeNumber(el);
    if (spoken || number !== null) hold('range', spoken || number);
    const option = el.localName === 'select' && !el.multiple && el.selectedOptions[0];
    const shown = option && (option.getAttribute('aria-label') || asShown(el, option.label));
    if (shown) hold('chosen', words(shown));
  };
  const describedBy = el => {
    const tree = el.getRootNode(), find = tree.getElementById ? tree : document;
    return words(words(el.getAttribute('aria-describedby')).split(' ').map(id => { const r = id && find.getElementById(id); return r ? r.textContent : ''; }).join(' '));
  };
  const controlNote = el => {
    try {
      const input = el.localName === 'input', textarea = el.localName === 'textarea';
      // An input and a textarea are never an editing host (`AXNodeObject::IsEditableRoot`, ax_node_object.cc:5217): what they hold is their `value`, and an input has no text inside it
      const host = !input && !textarea && el.isContentEditable && !(el.parentElement && el.parentElement.isContentEditable);
      const field = textarea || (input && TYPED_INTO.test(el.type)) || host, ticked = input && (el.type === 'checkbox' || el.type === 'radio');
      const control = statesOf(el, ticked);      // the flags first: they are all small, so the strings are what MOST leaves out
      // Kept only where the note still fits
      const holdIn = into => (name, text) => {
        if (text.length > CUT) return;
        into[name] = text;
        if (bytes.encode(JSON.stringify(control)).length > MOST) delete into[name];
      };
      const hold = holdIn(control);
      if (field) noteField(el, control, hold, host);
      noteValues(el, field, hold);
      if (el.hasAttribute('aria-describedby')) hold('description', describedBy(el));
      // What the element's name may be made of, each under its source, so that the same one can be found again at the other moment
      control.names = {};
      for (const [from, text] of nameSources(el)) holdIn(control.names)(from, words(text));
      return {control};
    } catch (x) { return {}; }      // the move is told whatever the note does
  };
  const byTab = () => last.tab === last.key && Date.now() - last.tab <= TRIGGER_WINDOW;
  const byForwardTab = () => byTab() && !last.backward;
  const beyondWindow = at => at.right <= 0 || at.bottom <= 0 || at.left >= innerWidth || at.top >= innerHeight;
  const standsOutside = el => {
    const at = el.getBoundingClientRect();
    return at.width > 0 && at.height > 0 && beyondWindow(at);
  };
  const scrollsSmoothly = el => { for (let n = el; n; n = n.assignedSlot || n.parentElement || hostOf(n)) if (getComputedStyle(n).scrollBehavior === 'smooth') return true; return false; };
  // NVDA moves some Tabs itself, to the element after the one the browser focuses (predictor/tabs.py `tab_override`), which has no `focusin` of its own until a next Tab that may never come. So after a forward Tab the
  // reading also holds the next element the Tab key reaches in document order (A11-1030), with its names, where it stands wholly outside the window, no scroll can bring it in and no style for the focus can move it: no
  // reading can show a style the element does not have yet. A sheet or a selector that cannot be read throws, and then nothing is read: not known is never "outside".
  // NVDA's focus of the element (`browseMode.py:2121` `_tabOverride`) scrolls the boxes that hold it, and no scroll takes it further than into the box that scrolls, which `ax_tree.cc:1058-1100` clips it to and then
  // to the window (A11-1129). So where boxes between scroll, the outermost of them is asked both questions in the element's place.
  const TABBABLE = 'a[href], area[href], button, input, select, textarea, summary, iframe, audio[controls], video[controls], [tabindex], [contenteditable]';
  const nextTabbable = el => [...document.querySelectorAll(TABBABLE)].find(n => el.compareDocumentPosition(n) === Node.DOCUMENT_POSITION_FOLLOWING && n.tabIndex >= 0 && !n.disabled && !n.closest('[inert]') && visible(n) && n.getClientRects().length);
  const MOVES = /^(--.*|all|position|display|top|right|bottom|left|inset.*|transform|translate|scale|rotate|clip|clip-path|width|height|inline-size|block-size|margin.*|animation-name)$/;
  const UNCLIPS = /^overflow(-x|-y|-block|-inline)?$/;      // which moves nothing, and shows more of what a box holds only where the box cuts it off now
  const clipping = n => { const style = getComputedStyle(n); return style.overflowX !== 'visible' || style.overflowY !== 'visible'; };
  const FOCUS = /(?<!\\):focus(-visible|-within)?(?![\w-])/g;      // not a class name that holds the word, as `.focus\:top-0` does
  // The selector as it would match were its pseudo-classes of the focus true. `:not(:focus)` hides what the focus then shows, so it is true of the element before it has it.
  const onceFocused = selector => selector.replace(/(?<!\\):not\(\s*:focus(-visible|-within)?\s*\)/g, ':is(*)').replace(FOCUS, ':is(*)');
  // Whether a rule among `rules`, or among those they hold (`@media`, `@supports`, `@layer`, `@import`, nested rules), is for the focus, moves or sizes a box, and matches one of `boxes`.
  const focusStyleCanMove = (rules, boxes, outer) => [...rules].some(rule => {
    const own = rule.selectorText, selector = own === undefined ? outer : outer === null ? own : own.replaceAll('&', `:is(${outer})`);
    if (selector !== null && rule.style && selector.search(FOCUS) >= 0) {
      const set = [...rule.style], moves = set.some(name => MOVES.test(name));
      if (moves || set.some(name => UNCLIPS.test(name))) {
        const matched = onceFocused(selector);
        if (boxes.some(box => box.matches(matched) && (moves || clipping(box)))) return true;
      }
    }
    if (rule.styleSheet) return focusStyleCanMove(rule.styleSheet.cssRules, boxes, outer);
    return !!rule.cssRules && focusStyleCanMove(rule.cssRules, boxes, selector);
  });
  // Whether no scroll can bring `el`, the first of `boxes` (it and the elements round it), on screen: it is in a box fixed to the window, or it ends before the document begins, and no box between scrolls. One
  // below the fold, or further down a list, is only not scrolled to yet. In a right-to-left document a scroll does go left of the start.
  const scrolls = n => { const style = getComputedStyle(n); return (style.overflowX !== 'visible' && n.scrollWidth > n.clientWidth) || (style.overflowY !== 'visible' && n.scrollHeight > n.clientHeight); };
  const outOfReach = (el, boxes) => {
    const fixed = boxes.findIndex(n => getComputedStyle(n).position === 'fixed' && n.offsetParent === null);      // one a transformed box holds goes with the page
    const between = boxes.slice(1, fixed < 0 ? boxes.length : fixed + 1).filter(n => n !== document.body && n !== document.documentElement);
    if (between.some(scrolls)) return false;
    const at = el.getBoundingClientRect();
    return fixed >= 0 || at.bottom + scrollY <= 0 || (at.right + scrollX <= 0 && getComputedStyle(document.documentElement).direction === 'ltr');
  };
  // Whether the fixed boxes inside `n` are placed in it, and scroll with it, as page_dom.py `holds_fixed` says of one.
  const holdsFixed = n => {
    const style = getComputedStyle(n), tag = n.localName.toLowerCase(), display = style.display;
    if (display === 'contents') return false;
    if (tag === 'foreignobject' || tag === 'input' || tag === 'textarea' || tag === 'marquee') return true;
    const hinted = (style.willChange || '').split(', ').map(name => name.replace(/^-webkit-(?=(filter|transform|transform-style|perspective)$)/, ''));
    const isSet = names => names.some(name => (style.getPropertyValue(name) || 'none') !== 'none'), willChange = names => names.some(name => hinted.includes(name));
    const filters = ['filter', 'backdrop-filter'], transforms = ['transform', 'translate', 'rotate', 'scale', 'perspective', 'offset-path'];
    if (tag !== 'html' && (isSet(filters) || willChange(filters))) return true;
    if (/^(inline|inline list-item|ruby|ruby-text)$/.test(display) && tag !== 'fieldset') return false;
    if (isSet(transforms) || willChange([...transforms, 'transform-style', 'offset-position']) || style.getPropertyValue('transform-style') === 'preserve-3d'
        || !/^(normal|auto)?$/.test(style.getPropertyValue('offset-position'))) return true;
    return !/^table-(row|row-group|header-group|footer-group)$/.test(display)
      && (/paint|layout|strict|content/.test(style.contain) || (style.getPropertyValue('content-visibility') || 'visible') !== 'visible' || willChange(['contain']));
  };
  // Where in `boxes` (an element and those round it) the outermost box that scrolls the element is, else 0, the element. An absolute box gets past every static one above it, and a fixed one past every one that does
  // not hold fixed boxes: such a box holds none of it.
  const outermostScroller = boxes => {
    let found = 0, escaping = null;
    boxes.forEach((n, i) => {
      const {position} = getComputedStyle(n);
      if (holdsFixed(n) || (escaping === 'absolute' && position !== 'static')) escaping = null;
      if (escaping) return;
      if (i && n !== document.body && n !== document.documentElement && scrolls(n)) found = i;
      if (position === 'absolute' || position === 'fixed') escaping = position;
    });
    return found;
  };
  const theNext = el => {
    try {
      const next = nextTabbable(el);
      if (!next || scrollsSmoothly(next)) return null;
      const boxes = [next];
      while (boxes[boxes.length - 1].parentElement) boxes.push(boxes[boxes.length - 1].parentElement);
      const asked = outermostScroller(boxes);
      if (!standsOutside(boxes[asked]) || !outOfReach(boxes[asked], boxes.slice(asked))) return null;      // the sheets are read only for one that is outside
      if ([...document.styleSheets, ...document.adoptedStyleSheets].some(sheet => focusStyleCanMove(sheet.cssRules, boxes, null))) return null;
      return {names: names(next), elements: boxesFor(next).elements};
    } catch (x) { return null; }
  };
  // The reading (predictor/off_screen.py): NVDA says `off screen` for NVDA+Tab alone, and the fleet presses that once the scroll has been still for 100 ms. So the page reads the boxes Chromium's walk needs at that
  // same point, and reports them; it decides nothing. "Still" is the fleet's own rule, copied from screenreader-worker `src/clean-capture.ts` `SCROLL_SETTLE_EXPRESSION` (ADR 0045: not imported): the scroll and the
  // focused element's box sampled once a frame, neither changed for STILL_MS, with LIMIT_MS as the last guard and a timer behind it for a window that paints no frames. The test's next key ends the wait first, and
  // the reading is then taken before the page hears the key. `ended` says which of the three it was: `still`, `next-key` or `limit`.
  // A page can be still before it has begun to move (A11-1128), so a still page is also waited for while a one-shot timer set since the last key is to run within the limit, or ran under STILL_MS ago (`timer`,
  // where an agreement run notes them), and while a finite animation or transition of the element or of what is around it runs or waits out its delay (`animation`). `waitedFor` says which held a still page.
  const STILL_MS = 100, LIMIT_MS = 1000;      // its SCROLL_STABLE_MS and SCROLL_MAX_MS
  const frameWait = window.requestAnimationFrame && window.requestAnimationFrame.bind(window), later = window.setTimeout.bind(window), clock = performance.now.bind(performance);
  const READ_STYLES = ['display', 'visibility', 'position', 'overflow-x', 'overflow-y', 'transform', 'translate', 'rotate', 'scale', 'perspective', 'filter', 'backdrop-filter', 'contain', 'will-change', 'float', 'content-visibility', 'transform-style', 'offset-path', 'offset-position', 'font-size'];      // as page_raw.py STYLES names them
  const MOST_HELD = 500;      // the most nodes read of what an element holds
  const flatParent = n => n.assignedSlot || n.parentElement || hostOf(n);
  const flatChildren = n => n.shadowRoot ? [...n.shadowRoot.childNodes] : n.localName === 'slot' && n.assignedNodes().length ? n.assignedNodes() : [...n.childNodes];
  // One element or text as the walk asks of it: its box where it is on its document's page, as DOMSnapshot says it, or none where it has no layout box.
  const boxOf = n => {
    const view = n.ownerDocument.defaultView;
    let measured = n;
    if (n.nodeType === 3) { measured = n.ownerDocument.createRange(); measured.selectNodeContents(n); }
    if (!measured.getClientRects().length) return null;
    const at = measured.getBoundingClientRect();
    return [at.x + view.scrollX, at.y + view.scrollY, at.width, at.height];
  };
  const readOf = n => {
    if (n.nodeType === 3) return {tag: '#text', box: boxOf(n)};
    const style = n.ownerDocument.defaultView.getComputedStyle(n), attrs = {};
    // What says whether Chromium's accessibility tree holds the element (predictor/off_screen.py `is_ignored`): the values read of four attributes, and of the rest that there is one.
    // Asked through the prototype: a form's `attributes` or `getAttribute` may be a control of that name.
    const proto = n.ownerDocument.defaultView.Element.prototype, valueOf = name => proto.getAttribute.call(n, name);
    for (const name of proto.getAttributeNames.call(n)) {
      if (['role', 'popover', 'aria-hidden', 'contenteditable'].includes(name)) attrs[name] = valueOf(name);
      else if (name.startsWith('aria-') || ['tabindex', 'onclick', 'onmousedown', 'onmouseup', 'href', 'id', 'name', 'title', 'alt'].includes(name)) attrs[name] = valueOf(name) ? 'set' : '';
    }
    // An input button's words are a child of it in Chromium's tree that nothing here measures: its kind, and whether it is given words (`off_screen.writes_its_value`).
    if (n.localName === 'input' && /^(button|submit|reset)$/.test(n.type)) {
      attrs.type = n.type;
      if (proto.hasAttribute.call(n, 'value')) attrs.value = valueOf('value') ? 'set' : '';
    }
    const above = n.parentNode, beside = above ? above.childElementCount : 1;      // a shadow root counts what it holds too
    const read = {tag: n.localName.toLowerCase(), attrs, style: Object.fromEntries(READ_STYLES.map(name => [name, style.getPropertyValue(name)])), box: boxOf(n), siblings: typeof beside === 'number' ? beside : 2};
    // Only asked of a box that may clip or place what it holds and is no scroll container.
    if (/clip/.test(read.style['overflow-x'] + read.style['overflow-y']) || ['transform', 'translate', 'rotate', 'scale'].some(name => read.style[name] !== 'none')) read.inlineOnly = holdsOnlyInline(n);
    return read;
  };
  // For each thing laid out in the element, whether it is a block in the flow (`page_dom.Dom.laid_out`, the same asked of a snapshot).
  const laidOut = (el, blocks) => {
    const inFlowBlock = style => style.position !== 'absolute' && style.position !== 'fixed' && style.float === 'none' && !/^(inline|ruby)/.test(style.display);
    for (const pseudo of ['::before', '::after']) {      // a clearfix is a block of its own
      const style = el.ownerDocument.defaultView.getComputedStyle(el, pseudo);
      if (style.content !== 'none' && style.content !== 'normal' && style.display !== 'none') blocks.push(inFlowBlock(style));
    }
    for (const child of flatChildren(el)) {
      if (child.nodeType === 3 && child.data.trim()) blocks.push(false);
      if (child.nodeType !== 1) continue;
      const style = child.ownerDocument.defaultView.getComputedStyle(child);
      if (style.display === 'contents') laidOut(child, blocks);
      else if (style.display !== 'none') blocks.push(inFlowBlock(style));
    }
    return blocks;
  };
  const holdsOnlyInline = el => { const blocks = laidOut(el, []); return blocks.length > 0 && !blocks.includes(true); };
  // Inside a box scaled to nothing every box drawn is a point, and Chromium still clips the boxes as they are laid out (predictor/off_screen.py `clipped_unscaled`). The layout's own measures say those without
  // touching the page: each offset from the one above, the translations on the way and the scrolls.
  const matrixOf = style => { const inside = /^matrix(3d)?\((.*)\)$/.exec(style.transform); if (!inside) return [1, 0, 0, 1, 0, 0]; const m = inside[2].split(',').map(Number); return inside[1] ? [m[0], m[1], m[4], m[5], m[12], m[13]] : m; };
  const toNothing = n => { const style = getComputedStyle(n), [a, b, c, d] = matrixOf(style); return (style.scale !== 'none' && style.scale.split(' ').some(v => parseFloat(v) === 0)) || (a === 0 && b === 0) || (c === 0 && d === 0); };
  // What `transform`, `translate`, `rotate` and `scale` do to `n`'s box, as a matrix about the box's own corner: null where one is said in a way not worked out here. None applies to an inline box, nor where
  // there is no box.
  const times = ([a, b, c, d, x, y], [e, f, g, h, i, j]) => [a * e + c * f, b * e + d * f, a * g + c * h, b * g + d * h, a * i + c * j + x, b * i + d * j + y];
  const lengthOf = (said, side) => {      // as the computed style writes it: a length, a part of the box's side, or a sum of the two
    if (said === undefined) return 0;
    const one = /^(-?[\d.]+(?:e-?\d+)?)(px|%)$/.exec(said);
    if (one) return one[2] === '%' ? one[1] * side / 100 : Number(one[1]);
    const sum = /^calc\((-?[\d.]+)% ([+-]) ([\d.]+)px\)$/.exec(said);
    return sum ? sum[1] * side / 100 + (sum[2] === '-' ? -sum[3] : Number(sum[3])) : NaN;
  };
  const movedBy = n => {
    const style = getComputedStyle(n), still = [1, 0, 0, 1, 0, 0];
    if (style.display === 'contents' || (style.display === 'inline' && !/^(img|video|canvas|iframe|input|select|textarea|svg|object|embed)$/.test(n.localName))) return still;
    if (style.transform === 'none' && style.translate === 'none' && style.rotate === 'none' && style.scale === 'none') return still;
    const by = style.translate === 'none' ? [] : style.translate.match(/calc\([^)]*\)|\S+/g), turn = style.rotate === 'none' ? 0 : Number((/^(-?[\d.]+)deg$/.exec(style.rotate) || [])[1]) * Math.PI / 180;
    const [across, down = across] = style.scale === 'none' ? [1] : style.scale.split(' ').map(Number);
    const moves = [1, 0, 0, 1, lengthOf(by[0], n.offsetWidth), lengthOf(by[1], n.offsetHeight)], turns = [Math.cos(turn), Math.sin(turn), -Math.sin(turn), Math.cos(turn), 0, 0];
    const [ox, oy] = style.transformOrigin.split(' ').map(parseFloat);
    const matrix = [[1, 0, 0, 1, ox, oy], moves, turns, [across, 0, 0, down, 0, 0], matrixOf(style), [1, 0, 0, 1, -ox, -oy]].reduce(times);
    return matrix.every(Number.isFinite) ? matrix : null;
  };
  // The box that holds what a matrix makes of (left, top, width, height).
  const mapped = ([a, b, c, d, x, y], [left, top, width, height]) => {
    const across = [left, left + width], down = [top, top + height], xs = across.flatMap(i => down.map(j => a * i + c * j + x)), ys = across.flatMap(i => down.map(j => b * i + d * j + y));
    return [Math.min(...xs), Math.min(...ys), Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)];
  };
  // Where the layout puts `n` from the corner of `root`, which holds it, before any transform: null where the offsets do not say it.
  const offsetFrom = (n, root) => {
    let x = 0, y = 0;
    for (let at = n; at !== root; at = at.offsetParent) {
      if (!at || !at.offsetParent) return null;
      x += at.offsetLeft + at.offsetParent.clientLeft; y += at.offsetTop + at.offsetParent.clientTop;
    }
    return [x, y];
  };
  const boxed = n => typeof n.offsetWidth === 'number' && getComputedStyle(n).display !== 'contents';
  // (left, top, width, height) of `n` from the corner of `root`, which holds it, with every transform below `root` and none of `root`'s: null where the layout does not say it. A scroll between them moves `n`
  // only where the scrolled box is one `n` is placed from: an absolute or fixed box gets past every static box above it. Chromium clips in a box's own space, which a box turned off the square is not kept in.
  const unscaled = (n, root, own) => {
    if (!boxed(n) || (own && getComputedStyle(n).display === 'inline' && n.getClientRects().length > 1)) return null;      // the stop's own inline box over more than one line is not the offsets' box; one above it clips nothing
    let at = n, place = offsetFrom(n, root), box = [0, 0, n.offsetWidth, n.offsetHeight], escaping = false;
    while (at !== root) {
      const matrix = movedBy(at), style = getComputedStyle(at);
      if (!matrix || !place) return null;
      const tilted = Math.abs(matrix[0] * matrix[1]) > 1e-9 || Math.abs(matrix[2] * matrix[3]) > 1e-9;
      if (tilted && at !== n && style.overflow !== 'visible') return null;
      box = mapped(matrix, box);
      if (style.position === 'absolute' || style.position === 'fixed') escaping = true;
      let up = flatParent(at);
      while (up && up !== root && !boxed(up)) up = flatParent(up);
      if (!up) return null;
      const above = offsetFrom(up, root);
      if (!above) return null;
      if (up !== root && getComputedStyle(up).position !== 'static') escaping = false;
      const [left, top] = up === root || !escaping ? [up.scrollLeft, up.scrollTop] : [0, 0];
      box = [box[0] + place[0] - above[0] - left, box[1] + place[1] - above[1] - top, box[2], box[3]];
      at = up; place = above;
    }
    return box;
  };
  // Every box from the target out to the outermost one scaled to nothing, or none of them: a clip worked out with a box missing would be another box's.
  const readUnscaled = (el, elements) => {
    let root = null, node = el;
    for (let at = 0; at !== null; at = elements[at].up, node = node && flatParent(node)) if (node && toNothing(node)) root = {node, at};      // the outermost
    if (!root) return;
    const found = [];
    node = el;
    for (let at = 0; ; at = elements[at].up, node = flatParent(node)) {
      const box = node === root.node ? [0, 0, node.offsetWidth, node.offsetHeight] : unscaled(node, root.node, node === el);
      if (!box) return;
      found.push([at, box]);
      if (at === root.at) break;
    }
    for (const [at, box] of found) elements[at].unscaled = box;
  };
  // A `::before` or `::after` of the stop: a child Chromium's tree holds where it has a box (`AXObjectCacheImpl::IsRelevantPseudoElement`: no empty alternative text, and inline, or in an inline element, or holding more than
  // white space), and keeps though it is ignored (`AXObject::ComputeIsIgnoredButIncludedInTree`), so an empty box is where this child is (`ax_tree.cc:1006-1022`). No script measures a pseudo-element's box: its size is
  // what its style says, and it is put at the element's corner. Only whether it has both sides counts, so null where it has not.
  const REPLACED = /^(img|video|audio|iframe|canvas|select|input|textarea|progress|embed)$/;      // their style may say a pseudo-element's content, and none is drawn
  const drawsNoPseudo = el => el.namespaceURI !== 'http://www.w3.org/1999/xhtml' || REPLACED.test(el.localName) || (el.localName === 'object' && !el.firstElementChild && !el.textContent.trim());
  const pseudoOf = (el, pseudo, [x, y]) => {
    if (drawsNoPseudo(el)) return null;
    const view = el.ownerDocument.defaultView, style = view.getComputedStyle(el, pseudo), {content, display} = style;
    if (content === 'none' || content === 'normal' || display === 'none' || display === 'contents' || / \/ ""$/.test(content)) return null;
    const said = content.replace(/ \/ "(?:[^"\\]|\\.)*"$/, ''), blank = /^(?:"\s*" ?)*$/.test(said);
    if (blank && !display.startsWith('inline') && !view.getComputedStyle(el).display.startsWith('inline')) return null;      // the "micro clearfix"
    // An inline box has no used width or height: its sides are what is round it and its words, or across it one line of its font, which it is as high as with nothing in it.
    const inline = display === 'inline', font = parseFloat(style.fontSize), px = name => parseFloat(style.getPropertyValue(name)) || 0;
    const sideOf = (length, from, to, held) => {
      const around = [from, to].reduce((sum, edge) => sum + px(`padding-${edge}`) + px(`border-${edge}-width`), 0);
      if (inline) return around + held;
      return style.boxSizing === 'border-box' ? Math.max(px(length), around) : px(length) + around;
    };
    const width = sideOf('width', 'left', 'right', blank || /^url\(/.test(said) ? 0 : font);
    const height = sideOf('height', 'top', 'bottom', width > 0 ? font : 0);
    if (!(width > 0 && height > 0)) return null;
    return {tag: pseudo, attrs: {}, style: Object.fromEntries(READ_STYLES.map(name => [name, style.getPropertyValue(name)])), box: [x, y, width, height]};
  };
  // `el` first, then every element above it, out of each frame of the page's own site through the frame element; and what `el` holds, where its own box has an empty side (`ax_tree.cc:1006-1022`) or is inline, with its pseudo-elements where the side is empty.
  // `frame` is `other` where the last document reached is in a frame whose holder cannot be read.
  const boxesFor = el => {
    const elements = [], add = (n, up) => { const read = {...readOf(n), up: null, children: []}; const view = n.ownerDocument.defaultView; if (view === view.top) read.main = true;      // of the top document, as `page_dom.Dom.is_pinned` asks
       elements.push(read); if (up !== null) elements[up].children.push(elements.length - 1); return elements.length - 1; };
    let cut = false;      // whether something held was left unread
    const hold = (n, at) => { if (n.nodeType !== 1) return; for (const child of flatChildren(n)) { if (child.nodeType !== 1 && child.nodeType !== 3) continue; if (elements.length > MOST_HELD) { cut = true; continue; } const i = add(child, at); elements[i].up = at; hold(child, i); } };
    add(el, null);
    const {box: own, style} = elements[0];      // an inline element's box holds those of what is in it (predictor/off_screen.py, `page_dom.Dom.screen_box`)
    const empty = !!own && !(own[2] > 0 && own[3] > 0);
    if (!own || empty || style.display === 'inline') hold(el, 0);
    for (const pseudo of empty ? ['::before', '::after'] : []) {
      const read = pseudoOf(el, pseudo, own);
      if (read) elements[0].children.push(elements.push({...read, up: 0, children: []}) - 1);
    }
    let level = elements.map((_, i) => i), at = 0, node = el, frame = null;
    for (;;) {
      for (let n = flatParent(node); n; n = flatParent(n)) { const i = add(n, null); elements[at].up = i; level.push(i); at = i; }
      const view = node.ownerDocument.defaultView;
      if (view === view.top) break;
      const holder = view.frameElement;      // null across sites
      if (!holder) { frame = 'other'; break; }
      const owner = add(holder, null);
      for (const i of level) elements[i].frame = [owner, view.scrollX, view.scrollY];
      level = [owner]; at = owner; node = holder;
    }
    readUnscaled(el, elements);
    return {elements, frame, cut};
  };
  const viewportOf = () => {
    let view = window;
    while (view !== view.top && view.frameElement) view = view.parent;
    const page = view.document, root = page.compatMode === 'CSS1Compat' ? page.documentElement : page.body || page.documentElement;
    return {pageX: view.scrollX, pageY: view.scrollY, clientWidth: root.clientWidth, clientHeight: root.clientHeight, windowWidth: view.innerWidth, windowHeight: view.innerHeight};      // the window with its scroll bars, which Chromium's root box holds
  };
  let waiting = null;      // the reading that waits for the page to be still
  const holdsFocus = el => el.getRootNode().activeElement === el;
  const placeOf = el => { const at = el.getBoundingClientRect(), view = viewportOf(); return [scrollX, scrollY, view.pageX, view.pageY, at.x, at.y, at.width, at.height].join(); };
  const readingOf = (w, ended) => {
    const began = clock(), note = controlNote(w.el), read = boxesFor(w.el), next = w.forward ? theNext(w.el) : null, now = clock();
    return {e: 'reading', stop: w.stop, ended, ...(w.stillSince === undefined ? {} : {stillFor: Math.round(now - w.stillSince)}), ...(w.waitedFor.size ? {waitedFor: [...w.waitedFor]} : {}), ...note, ...ofKind(w.el), ...read, viewport: viewportOf(), next, waitedMs: Math.round(now - w.since), costMs: Math.round((w.cost + now - began) * 100) / 100};
  };
  // `typedNext`: the key that ended the wait types into a field. The reading says so itself, as the runtime may tell the stop on it before the key's own message has come in (A11-1110: 18505)
  const take = (ended, typedNext) => {
    const w = waiting;
    if (!w) return;
    if (focusing?.stop === w.stop && !holdsFocus(w.el)) endFocusNote('moved');
    waiting = null;
    try {
      // Where the focus has moved on without a key, a focus that left before the page was still was no stop; one that left a still page which was waited for is told as that page showed it.
      const said = holdsFocus(w.el) ? readingOf(w, ended) : w.whenStill;
      if (said) send({...said, ...(typedNext ? {typedNext} : {})});
    } catch (x) {}      // not known: the trees are left to say it
  };
  // Sends what a still page showed of a stop the focus has left while it was waited for, ahead of anything told of where the focus went
  const tellLeft = () => { if (waiting?.whenStill && !holdsFocus(waiting.el)) take(); };
  // Paused and endless ones never end, so they are not waited for; neither is one of a scroll's timeline, whose end is no number of milliseconds.
  const willEnd = animation => animation.playState === 'running' && animation.playbackRate !== 0 && Number.isFinite(animation.effect?.getComputedTiming().endTime);
  const animating = el => {
    for (let n = el; n; n = flatParent(n) || n.ownerDocument.defaultView.frameElement) {
      // through the prototype: a form's `getAnimations` may be a control of that name
      if (n.ownerDocument.defaultView.Element.prototype.getAnimations.call(n).some(willEnd)) return true;
    }
    return false;
  };
  // What holds the reading of a page that is still, or null
  const awaited = (w, now) => {
    const timers = timerNotes()?.ask(w.since + LIMIT_MS);
    if (timers && (timers.pending || now - timers.ranAt < STILL_MS)) return 'timer';
    return animating(w.el) ? 'animation' : null;
  };
  const sample = w => {
    tellLeft();
    if (waiting !== w) return;
    const began = clock(), place = placeOf(w.el), now = clock();
    // A11-1234: where more than STILL_MS passed since the last look, the page was not watched in that time (its thread was held), so it was not seen to be still: its overdue timers run before it can be. Not after
    // two such looks in a row, nor once half of LIMIT_MS has been watched: a window whose frames are always that far apart, or every other time, would have each reading at LIMIT_MS.
    const stalled = began - w.looked > STILL_MS;
    if (place !== w.place || (stalled && !w.stalled && w.looked - w.since < LIMIT_MS / 2)) { w.place = place; w.changed = now; }
    w.stalled = stalled;
    const still = now - w.changed >= STILL_MS, heldBy = still ? awaited(w, now) : null;
    if (heldBy) w.waitedFor.add(heldBy);
    w.cost += clock() - began;
    const settled = still && !heldBy && focusing?.stop !== w.stop;      // a frame can be 100 ms from the next on a busy host
    if (settled && !w.isAsked) return take('still');
    if (settled) w.stillSince ??= clock();      // the runtime tells the focus announcement as of now, and NVDA+Tab as of the question
    if (settled || heldBy) w.whenStill ||= readingOf(w, 'still');      // also what is told of a stop the focus leaves before it is asked about
    w.looked = clock();      // after the reading above: its own time is not a time the page was held
    frameWait(() => sample(w));
  };
  window.__aeReading = () => waiting !== null;      // whether a reading is still to come: an agreement run's walk presses no Tab before it has ended (sample-suite `tests/corpus/walk.ts`)
  const read = (el, stop) => {
    try {
      const now = clock(), w = waiting = {el, stop, since: now, changed: now, place: placeOf(el), cost: 0, forward: byForwardTab(), waitedFor: new Set(), looked: now, stalled: false, isAsked: false};
      pend(unnoted(later), () => { if (waiting === w && !w.isAsked) take('limit'); }, LIMIT_MS);      // a timer, so that a window which paints no frames has its reading
      if (frameWait) frameWait(() => sample(w));
    } catch (x) { waiting = null; }      // the move is told whatever the reading does
  };
  // A11-1234: in a paced agreement run, NVDA+Tab is asked of the stop `ms` from now, where the box asked it (sample-suite `tests/corpus/reading.ts`). The reading then ends at that moment, not once the page is still,
  // and LIMIT_MS does not end it first: the box asks later than that of a page whose lines keep changing. A key or a move of the focus still ends it ahead of that.
  window.__aeAskReading = ms => {
    const w = waiting;
    if (!w || !holdsFocus(w.el)) return;
    w.isAsked = true;
    send({e: 'reading-due', stop: w.stop, ms});      // the runtime holds the move for it past the time it would answer without
    pend(unnoted(later), () => {
      if (waiting !== w) return;
      endFocusNote('asked');      // the note of the focus is told ahead of the reading, as before a key
      take('asked');
    }, ms);
  };
  // The control's note at NVDA's moment for the focus announcement (A11-1157, rules.md `stop-states`). The `focusin` note is taken before the page's handlers have all run. Chromium tells its accessibility cache of the focus
  // after `focus`, `focusin` and `DOMFocusIn` (`document.cc` `SetFocusedElement`) and serializes it with the next frame, and NVDA reads the states live once it has that: so the note is taken again at the end of a
  // frame, which a `ResizeObserver` new to the root element says (after the frame's `requestAnimationFrame` callbacks). The second frame's, so that a task the focus posted has run, and where an agreement run notes the
  // page's timers, not before one due within BOUND_MS of the focus's handlers has run. A key or a move of the focus ends the wait, ahead of what is told of it; LIMIT_MS is the last guard. `ended` says which: `settled`,
  // `next-key`, `asked`, `acted`, `moved` or `limit`. The reading waits for it, so the two are told in this order.
  const BOUND_MS = 50;      // the longest delay of a timer set at the focus whose work the fleet's NVDA still says: `expanded` at 50 ms, `collapsed` at 100 (fixtures/a11-1184/opened-nvda.json)
  const Resized = window.ResizeObserver;
  let focusing = null;      // the stop whose note is still to be taken
  const noteNow = w => { const note = controlNote(w.el); return note.control ? {t: Date.now(), ...note} : null; };
  const endFocusNote = ended => {
    const w = focusing;
    if (!w) return;
    focusing = null; w.observer?.disconnect();
    // where the focus has moved on, what the last frame that ended with it showed, if one did
    const held = holdsFocus(w.el), said = held ? noteNow(w) : w.last;
    if (said) send({e: 'at-focus', stop: w.stop, ended: held ? ended : 'moved', ...said});
  };
  // Set from the frame's own callbacks: a box observed from inside a `ResizeObserver` one, as where the page moves the focus there, is an error on its window.
  const atFrameEnd = (w, then) => frameWait(() => {
    if (focusing !== w) return;
    w.observer = new Resized(() => { w.observer.disconnect(); if (focusing === w) then(); });
    w.observer.observe(document.documentElement);
  });
  const frameEnded = w => {
    if (!holdsFocus(w.el)) return endFocusNote('moved');
    w.frames += 1;
    if (w.frames > 1 && !timerNotes()?.ask(w.since + BOUND_MS).pending) return endFocusNote('settled');
    w.last = noteNow(w);
    pend(unnoted(later), () => { if (focusing === w) atFrameEnd(w, () => frameEnded(w)); }, 0);
  };
  const noteAtFocus = (el, stop) => {
    try {
      const w = focusing = {el, stop, since: clock(), frames: 0, last: null};
      pend(unnoted(later), () => { w.since = clock(); }, 0);      // once the handlers of the focus have run: what BOUND_MS is counted from, or a timer of that delay set by one is due just past it
      pend(unnoted(later), () => { if (focusing === w) endFocusNote('limit'); }, LIMIT_MS);
      atFrameEnd(w, () => frameEnded(w));
    } catch (x) { focusing = null; }      // the move is told whatever the note does
  };
  // What the test does to the element by the mouse or by `fill`, which press no key: the note is taken before the page hears it, as before a key. `mouseup` comes before a click's own work, `beforeinput` before the text.
  const onAct = e => { if (e.isTrusted) endFocusNote('acted'); };
  // A page that moves the focus on from a `focus` handler leaves the element it moved it from with no `focusin` (`Document::SetFocusedElement`): only its `focus` says the focus was there (A11-1113).
  let begun = null, passedOn = false;
  const onFocusBegun = e => {
    const el = e.composedPath()[0];
    if (!e.isTrusted || !el || el.nodeType !== 1 || el === begun) return;
    passedOn = !!begun; begun = el;
    listenAround(el);      // a move within a shadow tree is told on that tree alone, and no `focusin` may have had it listened on
  };
  const onFocus = e => {
    if (heard.has(e)) return; heard.add(e);
    const el = e.composedPath()[0];
    if (!e.isTrusted || !el || el.nodeType !== 1) return;
    endFocusNote('moved');
    tellLeft();
    last.focusin = Date.now(); if (markEntered(el)) queueMicrotask(observe);      // a dialog the focus went into says so (`focusMovedIn`)
    listen(el.shadowRoot);      // a host that takes the focus itself: a move from it into its tree is not told outside
    listenAround(el);
    focused.set(++focusSeq, el); if (focused.size > 1024) focused.delete(focused.keys().next().value);
    const stop = `${documentId}:${focusSeq}`;      // what the reading is paired with
    const passed = passedOn; begun = null; passedOn = false;
    send({e: 'focusin', seq: focusSeq, stop, tag: el.tagName.toLowerCase(), id: el.id || null, role: el.getAttribute('role'), names: names(el), pictured: pictured(el), drawn: drawn(el), shown: shown(el), inDialog: inDialog(el), ...ofKind(el), ...controlNote(el), ...(passed ? {passedOn: true} : {})});
    noteAtFocus(el, stop);
    read(el, stop);
  };
  // A frame that holds nothing to focus (an embedded video, an advertisement) takes the focus itself: no element of it gets a `focusin`, the page that holds it hears a `focusout` and nothing else, and NVDA says the frame's
  // document. The frame's own window hears the focus: told as a move to its document when, a moment later, no element of the frame has it. A frame that holds a control hears the window first, with the body still the active
  // element (measured), and then the control's own `focusin`, which tells it.
  const onFrameFocus = e => {
    if (!e.isTrusted || e.target !== window) return;
    pend(unnoted(setTimeout), () => {
      const at = document.activeElement;
      if (!document.hasFocus() || (at && at !== document.body && at !== document.documentElement)) return;
      focused.set(++focusSeq, document); if (focused.size > 1024) focused.delete(focused.keys().next().value);
      send({e: 'focusin', seq: focusSeq, tag: 'html', id: null, role: null, names: [words(document.title)].filter(Boolean), pictured: '', drawn: '', inDialog: false, frame: true});
    }, 0);
  };

  // Each observer of the document, as a function that sets it on the document the window has now (`__aeRenew`).
  const watching = [], observers = [];
  const watch = (observer, options) => { const set = () => observer.observe(document, options); watching.push(set); observers.push(observer); set(); };

  // Live regions. The tree is read some tens of milliseconds after the page changes, and a test that ends on the change closes the page first; the page's own change does not wait.
  // These are the rules of nvdaHelper/remote/ia2LiveRegions.cpp (NVDA 2026.3.2, winEventProcHook, :147-189 and :233-255) on the DOM that Chromium's events are made from.
  const IMPLIED = {alert: 'assertive', status: 'polite', log: 'polite'};
  const liveOf = el => {      // container-live: the nearest ancestor-or-self that sets it; "off" ends the search
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const attr = n.getAttribute('aria-live');
      if (attr) return attr === 'off' ? null : {el: n, politeness: attr === 'rude' ? 'assertive' : attr};
      const implied = IMPLIED[n.getAttribute('role')];
      if (implied) return {el: n, politeness: implied};
    }
    return null;
  };
  const relevant = el => { const r = (el.closest('[aria-relevant]') || {getAttribute: () => null}).getAttribute('aria-relevant'); return !r || r === 'all' ? {additions: true, text: true} : {additions: r.includes('additions'), text: r.includes('text')}; };
  watch(new MutationObserver(records => {
    const said = new Map();      // region element -> {politeness, parts}
    for (const m of records) {
      const target = m.type === 'characterData' ? m.target.parentElement : m.target;
      const region = target && liveOf(target);
      if (!region || !visible(region.el) || region.el.isContentEditable || target.closest('[aria-busy="true"]')) continue;
      const allow = relevant(region.el);
      let text = '';
      if (m.type === 'characterData' && allow.text) text = m.target.data;
      else if (m.type === 'childList' && allow.additions) text = [...m.addedNodes].map(n => n.nodeType === 3 ? n.data : n.nodeType === 1 && visible(n) ? n.textContent : '').join(' ');
      if (!words(text)) continue;
      const entry = said.get(region.el) || {politeness: region.politeness, parts: [], atomic: target.closest('[aria-atomic="true"]')};      // an atomic region says all it holds (:233-235)
      entry.parts.push(words(text)); said.set(region.el, entry);
    }
    for (const entry of said.values()) send({e: 'live', politeness: entry.politeness, text: entry.atomic ? words(entry.atomic.textContent) : entry.parts.join(' ')});
  }), {childList: true, subtree: true, characterData: true});

  // The alerts that are shown, so that one that appears is told with its words at once: NVDA's alert handler answers from the tree (predict.py `alert_the_new`), and a test that ends on the change closes
  // the page before the tree is read. What the page already had when this ran is not told here (the first tree answers for it), and text put into a shown alert is the live-region rules'.
  const shownText = el => words([...el.childNodes].map(n => n.nodeType === 3 ? n.data : n.nodeType === 1 && visible(n) && n.getAttribute('aria-hidden') !== 'true' ? shownText(n) : '').join(' '));
  const shownAlerts = () => new Set([...document.querySelectorAll('[role="alert"]')].filter(el => visible(el) && !el.closest('[aria-hidden="true"]')));
  let alerts = shownAlerts();
  const tellAlerts = () => {
    const now = shownAlerts();
    for (const el of now) if (!alerts.has(el) && shownText(el)) send({e: 'alert', text: shownText(el)});
    alerts = now;
  };

  // The page's dialogs by the fleet's own rule (screenreader-worker dialog-watch.ts), for the `DialogEvent`s of dialog_events.py: the same elements, the same name, role and modal flag, and the same 250 ms guess at the trigger. The top
  // document's are told as `shared`; those of a frame are told as `frameDialogs`, for the worker's watch does not see into a frame, and an event from a scope it cannot see would be called page drift.
  const TRIGGER_WINDOW = 250, NEVER = -1e9, last = {focusin: NEVER, tab: NEVER, key: NEVER, scroll: NEVER};
  const sharedPresent = new Map(), dialogIds = new WeakMap(); let dialogSeq = 0, closedSince = [];
  const sharedName = el => {
    let name = (el.getAttribute('aria-label') || '').trim();
    if (!name) name = (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).map(ref => { const t = document.getElementById(ref); return t ? (t.textContent || '').trim() : ''; }).filter(Boolean).join(' ');
    return (name || (el.getAttribute('id') || '').trim() || el.tagName.toLowerCase()).slice(0, 80);
  };
  // Only an element that says it is a dialog and that it is modal: `aria-modal` on any other element is no dialog, and a dialog that is not modal is no event (the ticket's decision of 2026-12-20).
  const sharedFound = () => [...document.querySelectorAll("[role='dialog'][aria-modal='true'], [role='alertdialog'][aria-modal='true']")].filter(el => el.isConnected && !el.closest("[aria-hidden='true']") && (typeof el.checkVisibility !== 'function' || el.checkVisibility()));
  const triggerAt = now => now - last.focusin <= TRIGGER_WINDOW && now - last.tab <= TRIGGER_WINDOW ? 'focus' : now - last.key <= TRIGGER_WINDOW ? 'key' : now - last.scroll <= TRIGGER_WINDOW ? 'scroll' : 'timer';
  const sharedRole = el => el.getAttribute('role') === 'alertdialog' ? 'alertdialog' : 'dialog';
  const sharedSync = () => {
    const now = Date.now(), current = new Set(sharedFound());
    for (const el of current) {
      if (sharedPresent.has(el)) continue;
      if (!dialogIds.has(el)) dialogIds.set(el, dialogSeq++);
      sharedPresent.set(el, {id: dialogIds.get(el), role: sharedRole(el), name: sharedName(el), modal: true, focusInside: !!document.activeElement && el.contains(document.activeElement), trigger: document.readyState !== 'complete' ? 'load' : triggerAt(now)});
    }
    for (const [el, info] of [...sharedPresent]) if (!current.has(el)) { sharedPresent.delete(el); closedSince.push({id: info.id, trigger: triggerAt(now)}); }
    return [...sharedPresent.values()].map(info => ({...info}));
  };
  // The focus went into a dialog that is open: told when it changes the report (`focusInside` stays once it is true, as the worker's `focusMovedIn` does)
  const markEntered = el => { let changed = false; for (const [dialog, info] of sharedPresent) if (!info.focusInside && dialog.contains(el)) { info.focusInside = true; changed = true; } return changed; };

  // A frame from another site that has taken the focus and covers the viewport (a signup offer's overlay, allbirds' case): its document cannot be read from here (`contentDocument` is null), so the page tells of it as a dialog in a frame,
  // named by the frame's title. It is taken to be modal: it covers the page and holds the focus. A frame of the page's own site tells of its dialogs itself.
  const frameOverlay = () => {
    const f = document.activeElement;
    if (!f || f.tagName !== 'IFRAME' || f.contentDocument || !visible(f)) return null;
    const r = f.getBoundingClientRect();
    if (r.width < innerWidth * 0.9 || r.height < innerHeight * 0.9) return null;
    return {role: 'dialog', name: (f.getAttribute('title') || '').trim().slice(0, 80) || sharedName(f), modal: true};
  };
  // A frame takes the focus with no `focusin` in this document: the window hears a blur. A frame that takes it as it is made has the document it begins with (about:blank, which this page can read) and is another one once it has
  // loaded: the frame's own `load` is heard too (a `load` of an element is not seen from the window, measured).
  const watchedFrames = new WeakSet();
  const onHeardFrameLoad = () => pend(unnoted(setTimeout), () => observe(), 0);
  const onBlur = () => pend(unnoted(setTimeout), () => {
    if (stopped) return;
    const f = document.activeElement;
    if (f && f.tagName === 'IFRAME' && !watchedFrames.has(f)) { watchedFrames.add(f); f.addEventListener('load', onHeardFrameLoad); framesHeard.push(new WeakRef(f)); }
    observe();
  }, 0);

  // Dialogs that are open, and fields with an error message. The flags are made from what appeared; they are reported when the set changes.
  let digest = '';
  const observe = () => {
    if (stopped) return;
    tellAlerts();
    const top = window === window.top, found = sharedSync();
    const shared = top ? {open: found, closed: closedSince} : null;
    const overlay = top ? frameOverlay() : null;
    const frameDialogs = top ? (overlay ? [overlay] : []) : found.map(({role, name, modal}) => ({role, name, modal}));
    const dialogs = [...document.querySelectorAll('dialog[open], [role="dialog"], [role="alertdialog"]')].filter(visible).map(el => ({tag: el.tagName.toLowerCase(), id: el.id || null, names: names(el).slice(0, 3)}));
    const errors = [...document.querySelectorAll('[aria-invalid]:not([aria-invalid="false"])')].map(el => {
      const ids = words(el.getAttribute('aria-errormessage')) || words(el.getAttribute('aria-describedby'));
      const text = words(ids.split(' ').map(id => { const r = document.getElementById(id); return r && visible(r) ? r.textContent : ''; }).join(' '));
      return {tag: el.tagName.toLowerCase(), id: el.id || null, names: names(el).slice(0, 3), text};
    }).filter(x => x.text);
    const now = JSON.stringify([dialogs, errors, found, frameDialogs]);
    if (now !== digest) { digest = now; send({e: 'observe', dialogs, errors, shared, frameDialogs}); closedSince = []; }
  };
  let pending = false;
  watch(new MutationObserver(() => { tick('mutation'); if (!pending) { pending = true; queueMicrotask(() => { pending = false; observe(); }); } }), {childList: true, subtree: true, attributes: true, characterData: true});

  // What the runtime asks of the page before it reads the tree again (incremental.py): could anything but the focus and the value of a control have changed since the last read?
  //   muts      a count of the document's mutations: the elements, the text, and every attribute but the ones in SOFT
  //   soft      the elements whose `title`, `class`, `style` or `data-*` attribute changed and nothing else did, with all their attributes: a name or a look, which can be read again alone
  //   layout    how many elements have another box, `display` or `visibility` than at the last commit (the elements of the document, in document order, are numbered 0..n-1)
  //   forms     a digest of each form control's value, in document order
  //   active    the number of the element that has the focus (-1: none, -2: one this cannot number: in a shadow tree)
  //   looks     the computed style (axtree.py STYLES) of the focused element, the elements above it and below it, those of the elements that had the focus (`before`: a number or a list) and of the ones in `soft`, and of what is below
  //             them: which is what a :focus rule or a class changes
  // `baseline` takes what it sees as the state the runtime has read; otherwise the runtime says so with `__aeCommit` once it has used the answer, and until then the next answer is about the same state.
  let mutations = 0;
  const SOFT = name => name === 'title' || name === 'class' || name === 'style' || name.startsWith('data-');
  const soft = new Set(); let reported = new Map();      // reported: each element the runtime was told of, with the attributes it had then
  const signature = el => JSON.stringify([...el.attributes].map(a => [a.name, a.value]));
  const tally = records => { for (const r of records) { if (r.type === 'attributes' && r.target.nodeType === 1 && SOFT(r.attributeName)) soft.add(r.target); else mutations++; } };
  const counter = new MutationObserver(tally);
  const COUNTED = {childList: true, subtree: true, attributes: true, characterData: true, attributeOldValue: false};
  const counted = root => counter.observe(root, COUNTED);      // a shadow root, and by `watch` the document
  watch(counter, COUNTED);
  const LOOK = ['display', 'color', 'background-color', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-decoration-line', 'visibility'];      // the computed styles axtree.py STYLES reads that a focus rule changes; `boxesOf` covers the rest
  let committed = null, latest = null;
  const lookOf = (el, pseudo) => { const cs = getComputedStyle(el, pseudo); return LOOK.map(name => cs.getPropertyValue(name)); };
  const pseudoLooks = el => { const out = {}; for (const kind of ['before', 'after', 'marker']) { const content = getComputedStyle(el, '::' + kind).content; if (kind === 'marker' || (content && content !== 'none' && content !== 'normal')) out[kind] = lookOf(el, '::' + kind); } return out; };      // the pseudo-elements that are generated: their style may follow the element's

  // A digest of the box, the `display` and the `visibility` of each element, in document order, and which element has the focus.
  const boxesOf = els => {
    const boxes = new Int32Array(els.length), sx = scrollX, sy = scrollY;      // a box is where it is on the page, as DOMSnapshot says: a fixed or sticky one moves with the scroll
    const words = new Map(); const word = s => { let id = words.get(s); if (id === undefined) words.set(s, id = words.size + 1); return id; };
    let shadows = 0, active = -1; const focus = document.activeElement;
    for (let i = 0; i < els.length; i++) {
      const el = els[i], r = el.getBoundingClientRect(), cs = getComputedStyle(el);
      let h = Math.round((r.x + sx) * 64);
      h = (Math.imul(h, 31) + Math.round((r.y + sy) * 64)) | 0; h = (Math.imul(h, 31) + Math.round(r.width * 64)) | 0; h = (Math.imul(h, 31) + Math.round(r.height * 64)) | 0;
      h = (Math.imul(h, 31) + word(cs.display)) | 0; h = (Math.imul(h, 31) + word(cs.visibility)) | 0;
      for (const what of [cs.overflowX, cs.overflowY, cs.position, cs.transform, cs.translate, cs.rotate, cs.scale, cs.perspective, cs.filter, cs.backdropFilter, cs.contain, cs.willChange, cs.float, cs.contentVisibility, cs.transformStyle, cs.offsetPath, cs.offsetPosition]) h = (Math.imul(h, 31) + word(what)) | 0;      // what clips a box's contents (axtree.py `clipped_by`) or holds its fixed boxes (`holds_fixed`), which can change with no box moving
      boxes[i] = h;
      if (el.shadowRoot) { shadows++; counted(el.shadowRoot); }
      if (el === focus) active = i;
    }
    if (focus && active < 0 && focus !== document.body && focus !== document.documentElement) active = -2;
    return {boxes, shadows, active};
  };

  // What the elements in `soft` have now and what the focus did: [looks, softs]. `looks` is null when it would be more than 1500 elements (not a focus rule's work), `softs` when an element is gone or holds more than 400 texts.
  const describe = (els, active, before) => {
    const at = new Map(), reached = new Set(), sx = scrollX, sy = scrollY; let softs = [];
    const index = el => { if (!at.size) for (let k = 0; k < els.length; k++) at.set(els[k], k); return at.get(el); };
    for (const i of [active, ...(Array.isArray(before) ? before : Number.isInteger(before) ? [before] : [])]) {
      if (i < 0) continue;
      for (let el = els[i]; el; el = el.parentElement) reached.add(index(el));      // the element, and the ones above it
      for (const el of els[i].querySelectorAll('*')) reached.add(index(el));      // and the ones below it, which inherit
    }
    for (const el of reported.keys()) {
      const i = index(el);
      if (i === undefined) { softs = null; break; }      // an element that is no longer in the document: that is a mutation the runtime has to read
      const texts = [];      // the text below it, in order: where each is drawn, or null where it is not (a class can show text that was not shown, and no element's box says so)
      for (const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT); walker.nextNode();) {
        const range = document.createRange(); range.selectNodeContents(walker.currentNode);
        if (!range.getClientRects().length) texts.push(null); else { const b = range.getBoundingClientRect(); texts.push([b.x + sx, b.y + sy, b.width, b.height]); }
      }
      if (texts.length > 400) { softs = null; break; }
      softs.push([i, el.localName, Object.fromEntries([...el.attributes].map(a => [a.name, a.value])), texts]);
      reached.add(i); for (const below of el.querySelectorAll('*')) reached.add(index(below));
    }
    const looks = reached.size > 1500 ? null : [...reached].map(i => [i, els[i].localName, lookOf(els[i]), pseudoLooks(els[i])]);
    return [looks, softs];
  };

  // A digest of the value of each form control, in document order.
  const formsOf = () => [...document.querySelectorAll('input, select, textarea')].map(el => {
    let a = 7; const eat = s => { for (let i = 0; i < s.length; i++) a = (Math.imul(a, 31) + s.charCodeAt(i)) | 0; };
    if (el.tagName === 'SELECT') { eat(String(el.selectedIndex)); for (const o of el.selectedOptions) eat(o.value + '|'); }
    else { eat(el.type === 'checkbox' || el.type === 'radio' ? (el.checked ? 'on' : 'off') + (el.indeterminate ? '~' : '') : String(el.value)); }
    return a;
  });

  window.__aeProbe = (baseline, before) => {
    tally(counter.takeRecords());
    const els = document.querySelectorAll('*'), {boxes, shadows, active} = boxesOf(els);
    if (baseline) { committed = boxes; soft.clear(); }
    latest = boxes;
    let layout = -1;      // -1: there is nothing to compare with (or the document has other elements)
    if (!baseline && committed && committed.length === els.length) { layout = 0; for (let i = 0; i < els.length; i++) if (committed[i] !== boxes[i]) layout++; }
    reported = new Map([...soft].map(el => [el, signature(el)]));
    const [looks, softs] = describe(els, active, before);
    return JSON.stringify({doc: documentId, muts: mutations, soft: softs, elements: els.length, layout, shadows, active, looks, forms: formsOf()});
  };
  window.__aeCommit = () => { if (latest) committed = latest; for (const [el, was] of reported) if (signature(el) === was) soft.delete(el); reported = new Map(); };      // an element that changed again since it was told of stays

  // What `document.open` erases: Playwright's `setContent` writes its page that way, and the spec drops every listener of the document and of its window then. No new script context is made, so the guard at the top keeps
  // this script out, and the observers above survive it. Each handler is one function, so adding it again is no change.
  // The erasure is proved, not guessed: when the document's own children change, an event of a private type is sent to the window, and one that nothing hears says `document.open` erased its listeners. A page that only swaps its root keeps them.
  // Known limit (A11-715, accepted): a `document.open` on a document with no children erases the listeners and fires no mutation, so they are not put back. No realistic `setContent` target is childless: about:blank and every loaded page have html, head and body.
  const ALIVE = '__ae-alive'; let alive = true; const onAlive = () => { alive = true; };
  // A frame's first document is empty (about:blank), and a page that reads its `contentDocument` at once has this script run there. The document the frame then loads (`srcdoc`) takes the window over and the browser runs no script
  // in it (A11-902): the observers are left on the old document, and the window's listeners are not always kept. The frame renews itself as it loads where it kept its `load` listener, and the page above says so where it did not:
  // what was set on the old document is then set on the new one. A frame in it that loaded first is renewed with it.
  let held = document;
  const renew = frame => { try { frame.contentWindow?.__aeRenew?.(); } catch (x) {} };      // a frame of another site cannot be reached, and its document is in a window of its own
  window.__aeRenew = () => {
    if (stopped || document === held) return;
    held = document; documentId = newId();
    arm(); watching.forEach(set => set()); tick('replaced'); observe();      // a listener the window has kept is not added twice
    document.querySelectorAll('iframe, frame').forEach(renew);
  };
  // A mouse press, or the lift of a finger or a pen, gives the page a user gesture in Chromium (`event_handler.cc:928/929`, `pointer_event_manager.cc:847/852`), as a key does: the runtime hears it (visited_links.py).
  // The mouse's is heard at `pointerdown`: a page that cancels that one gets no `mousedown`, and Chromium gives it the gesture all the same.
  const onPress = e => { if (e.isTrusted && (e.type === 'pointerdown') === (e.pointerType === 'mouse')) send({e: 'activated'}); };
  const renewOwn = () => window.__aeRenew();
  const onFrameLoad = e => renew(e.target);
  const unlistenOn = globalThis.removeEventListener, listeners = [];      // taken with `listenOn`, so that a wrapper of both still finds what it added
  const listenOn = addEventListener;      // the window's own, taken before a page's script can wrap it: what a wrapper adds again is another listener, and the key would be told twice
  // The window's own too: a page's `dispatchEvent` can send nothing, and every listener would seem lost. In a page that was loaded before this script, the window's is already the page's, so the browser's is taken. A page's `EventTarget`
  // can be anything, and what is no class is not asked.
  const isTarget = globalThis.EventTarget?.prototype && globalThis instanceof EventTarget;
  const dispatch = isTarget ? EventTarget.prototype.dispatchEvent : typeof dispatchEvent === 'function' ? dispatchEvent : event => globalThis.dispatchEvent(event);
  const on = (type, handler, options) => { listeners.push([type, handler, options]); listenOn(type, handler, options); };
  const arm = () => {
    for (const [type, handler] of ticks) on(type, handler, true);
    on('keydown', onKeydown, true);
    on('mouseup', onAct, true);
    on('pointerdown', onPress, true);
    on('pointerup', onPress, true);
    on('beforeinput', onAct, true);
    if (window === window.top) on('blur', onBlur, true);
    on('scroll', onScroll, {capture: true, passive: true});
    on('focus', onFocusBegun, true);
    on('focusin', onFocus, true);
    if (window !== window.top) on('focus', onFrameFocus, true);
    on('load', renewOwn);      // ahead of `observe`: a frame in a shadow tree, whose `load` the page above does not hear
    on('load', observe);
    if (window === window.top) on('load', noteGenerated, true);      // at the target, in the capture phase: ahead of a page's own `onload`, which may restyle
    on(ALIVE, onAlive);
    document.addEventListener('load', onFrameLoad, true);      // on the document: the `load` of an element does not reach the window
  };
  arm();
  // Takes out all that this script put in the document: its listeners, its observers and its names. Only a runtime that attached to an open page calls it (scoped.py).
  window.__aeStop = () => {
    stopped = true; waiting = null; endFocusNote('moved');
    for (const id of timers) clearTimeout(id);
    observers.forEach(observer => observer.disconnect());
    for (const [type, handler, options] of listeners) unlistenOn(type, handler, options);
    document.removeEventListener('load', onFrameLoad, true);
    for (const ref of listenedTrees) { const tree = ref.deref(); if (tree) { tree.removeEventListener('focus', onFocusBegun, true); tree.removeEventListener('focusin', onFocus, true); } }
    for (const ref of framesHeard) ref.deref()?.removeEventListener('load', onHeardFrameLoad);
    for (const name of ['__aeKeys', '__aeFocused', '__aeTakeRemadeCount', '__aeTakeRemadeElements', '__aeReading', '__aeAskReading', '__aeProbe', '__aeCommit', '__aeRenew', '__aeHear', '__aeCure', '__aeStop']) delete window[name];
  };
  watch(new MutationObserver(() => {
    alive = false; dispatch(new Event(ALIVE));
    if (alive) return;
    documentId = newId(); arm(); tick('opened');      // a document rewritten is a new one, as after a reload (incremental.py reads `doc`)
  }), {childList: true});
  // A frame of the page's own target can be silent while nothing fails (A11-984), so the runtime asks each, once it has loaded, whether it can be heard (cdp.py `_check_heard`): the script is on the document the window has now,
  // the window's listeners are on, and the binding takes the answer to the runtime.
  // A frame that runs no listener at all (a sandbox without `allow-scripts`, as an advertisement's) has lost none: one added now does not run either, and there is nothing to cure.
  const runsListeners = () => { let ran = false; const probe = () => { ran = true; }; listenOn(ALIVE, probe, {once: true}); dispatch(new Event(ALIVE)); return ran; };
  window.__aeHear = n => {
    if (document !== held) return 'replaced';
    alive = false; dispatch(new Event(ALIVE)); if (!alive) return runsListeners() ? 'deaf' : 'mute';
    try { window.__ae(JSON.stringify({e: 'heard', n})); } catch (x) { return 'unbound'; }
    return 'asked';
  };
  // Makes a frame that was not heard heard again, and has it tell its state once more: what it sent until now may not have arrived. A frame that runs no listener is left as it is: it tells nothing, early or late (A11-1011).
  window.__aeCure = () => { if (!runsListeners()) return; digest = ''; if (document !== held) return window.__aeRenew(); arm(); tick('relistened'); observe(); };
})()"""


# What `--mask-typed` adds to LISTENER (typed_mask.py), and nothing else does: without it the script a page is given is LISTENER to the byte
_TELL_TYPED = r"""  // The runtime is told what a field holds as the person changes it, ahead of what the page then does with it, to keep it out of all that it sends and records. A password's characters are told to that alone.
  // Of a field that cannot be read (in a closed shadow root, where the event is its host's) it is told that much.
  const typedFields = new WeakMap(); let typedSeq = 0;
  const NOT_TYPED = /^(button|checkbox|color|file|hidden|image|radio|range|reset|submit)$/;
  const onInput = e => {
    if (!e.isTrusted) return;
    let el = e.composedPath()[0];
    if (!el.isContentEditable && !/^(input|textarea|select)$/.test(el.localName)) {
      if (!typedFields.has(el)) { typedFields.set(el, ++typedSeq); send({e: 'typed', unread: true}); }
      return;
    }
    while (el.isContentEditable && el.parentElement && el.parentElement.isContentEditable) el = el.parentElement;
    const value = el.isContentEditable ? el.innerText : el.localName === 'textarea' || (el.localName === 'input' && !NOT_TYPED.test(el.type)) ? el.value : '';
    if (!value) return;
    if (!typedFields.has(el)) typedFields.set(el, ++typedSeq);
    send({e: 'typed', field: typedFields.get(el), value});
  };
"""


def _added(script, before, lines):
    assert script.count(before) == 1, before
    return script.replace(before, lines + before)


MASKING_LISTENER = _added(_added(LISTENER, '  const onKeydown = e => {\n', _TELL_TYPED), "    on('keydown', onKeydown, true);\n", "    on('input', onInput, true);\n")

# What the table of units says of a page (A11-645), asked after a document's first loaded tree and only where the runtime measures agreement: a user's run asks its page nothing more. A consent platform is told by the
# container its own script adds, as its documentation names it, so one that is added after it is asked, or is themed out of those names, reads as none. The
# viewport takes `html`'s scroll behaviour in every document: in quirks mode the scrolling element is `body`, whose own is not passed on to it.
PAGE_FACTS_JS = r"""(() => {
  const behavior = el => el ? getComputedStyle(el).scrollBehavior : null;
  const platforms = [
    ['OneTrust', '#onetrust-consent-sdk, #onetrust-banner-sdk'], ['Didomi', '#didomi-host'], ['Sourcepoint', '[id^="sp_message_container_"]'], ['Cookiebot', '#CybotCookiebotDialog'],
    ['TrustArc', '#truste-consent-track, #consent_blackbar, .truste_box_overlay'], ['Quantcast Choice', '.qc-cmp2-container, #qc-cmp2-container'], ['Usercentrics', '#usercentrics-root, #usercentrics-cmp-ui'],
    ['Osano', '.osano-cm-window'], ['CookieYes', '.cky-consent-container'], ['Termly', '#termly-code-snippet-support'], ['Axeptio', '#axeptio_overlay'],
  ];
  const found = platforms.find(([, marker]) => document.querySelector(marker));
  return {scrollBehavior: behavior(document.scrollingElement), scrollBehaviorHtml: behavior(document.documentElement), scrollBehaviorBody: behavior(document.body),
    reducedMotionNoPreference: matchMedia('(prefers-reduced-motion: no-preference)').matches, viewportWidth: innerWidth, viewportHeight: innerHeight, consentVendor: found ? found[0] : null};
})()"""
