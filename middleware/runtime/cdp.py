"""What the runtime hears from the test's browser: the keys the test presses and the changes the page makes, as the page reports them, and the accessibility tree, read through the browser's DevTools port.

The middleware adds `--remote-debugging-port` beside Playwright's pipe, and this connects to it, attaches to every page (the contexts a suite opens with `browser.newContext()` included) and installs a listener that reports
each trusted `keydown`, each `focusin`, each live region that changed and a note that something did, for the tree to be read again after (`Cdp`, incremental.py, axtree.py). The page itself sees every focus move and every key, which a tree
that is read after the fact does not: a test that presses Tab three times in ten milliseconds leaves one tree update for the three. Nothing is sent to a page but that listener, and, for each `focusin`, questions that change nothing:
which DOM node the element is and what the browser calls it, and the small part of its tree that holds the element, which a menu shown only while it has the focus has no other tree to be read from (`Resolution`, focus_tree.py).

Each page's tree is read and converted in a process of its own (page_reader.py, A11-613), so that a very large page does not hold back the events and trees of the others; what the page says is heard here.
"""
import datetime, json, math, os, re, sys, threading, time

import focus_tree, frame_tree, page_reader
from devtools import BROWSER_GONE, PAGE_CLOSED, Devtools
from predict import is_time      # what the predictor orders events by

# How far a page's `Date.now()` may be from the runtime's receipt of its event and still be the real clock. The delivery of the binding call takes tens of milliseconds, and a page that is busy, or a runtime that is reading a
# tree or sweeping, takes seconds over a burst of them: at 1000 the first Tabs of a walk of 18176 were dated by their receipt, later than the page's own time that the Tabs after them kept, and the predictor told them in the
# wrong order (A11-761, `order, stops`: 13 and 9 units that were a miss in one of two readings of one code). A clock that a test has moved (`page.clock`) is hours or years from the real one, never seconds.
PAGE_CLOCK_TOLERANCE_MS = 10_000


def stamp_time(event, received_ms):
    """The time of a page's event, as a number of milliseconds on the runtime's clock (A11-619, A11-655). The page makes it: the listener runs in the page, with the page's own `Date.now` and `JSON.stringify`, and a page that patches either sends a `t`
    that is not a number: cornell.edu gives `Date.now` an old shim, `function () { return new Date(); }`, and `JSON.stringify` writes the Date as `"2026-12-15T14:50:17.867Z"`. One such time among the numbers of the others made the
    predictor's sort of its events raise, for every event after it. A number is kept; a string that reads as a finite number, or as a date with its zone, becomes that many milliseconds; anything else is dated by when the
    runtime received it, and says so (`clock: 'runtime'`), as a reader of the record may want to know.

    A time more than `PAGE_CLOCK_TOLERANCE_MS` from the receipt, either way, is the clock of a page that a test has moved (`page.clock`): every tree, page fact and test window is on the runtime's clock, so the event is dated by the
    receipt too, and says so. Within the tolerance the page's own time is kept."""
    t = event.get('t')
    if not is_time(t):
        t = read_time(t) if isinstance(t, str) else None
        if t is None: return {**event, 't': received_ms, 'clock': 'runtime'}
        event = {**event, 't': t}
    return event if abs(t - received_ms) <= PAGE_CLOCK_TOLERANCE_MS else {**event, 't': received_ms, 'clock': 'runtime'}


def read_time(text):
    """What a page's time `text` says, in milliseconds, or None: a number, or an ISO 8601 date with a zone (what `Date.prototype.toJSON` writes)."""
    try: number = float(text)
    except ValueError:
        try: moment = datetime.datetime.fromisoformat(text.strip())
        except ValueError: return None
        if not moment.tzinfo: return None      # a date without a zone is of no clock we know
        try: return round(moment.timestamp() * 1000)
        except (OverflowError, OSError, ValueError): return None      # a year the clock has no number for
    if not math.isfinite(number): return None
    return int(number) if number == int(number) else number


LISTENER = r"""(() => {
  if (window.__aeKeys) return; window.__aeKeys = true;
  const words = x => (x || '').replace(/\s+/g, ' ').trim();
  const visible = el => !el.checkVisibility || el.checkVisibility({visibilityProperty: true});
  // The element's text with the `alt` of its pictures, in order, but not of what is `aria-hidden`. A link of pictures (a logo) has no other name to guess it by. Sent with a `focusin` only, and apart from `names`:
  // a dialog or an error is reported again when its names change, and a picture that comes into one is no news. `localName` is in lower case in HTML and XHTML alike.
  const pictureText = el => [...el.childNodes].map(n => n.nodeType === 3 ? n.data : n.nodeType !== 1 || n.getAttribute('aria-hidden') === 'true' ? '' : n.localName === 'img' ? n.alt : pictureText(n)).join(' ');
  const pictured = el => el.querySelector('img') ? words(pictureText(el)).slice(0, 200) : '';
  const names = el => {      // what the element's accessible name may be made of; the runtime matches one of them to the tree's node
    const out = [el.getAttribute('aria-label'), el.getAttribute('title'), el.getAttribute('alt'), el.getAttribute('placeholder'), el.value && /^(button|submit|reset)$/.test(el.type) ? el.value : null, words(el.textContent).slice(0, 200)];
    for (const l of (el.labels || [])) out.push(words(l.textContent));
    for (const id of words(el.getAttribute('aria-labelledby')).split(' ')) { const tree = el.getRootNode(), r = id && (tree.getElementById ? tree : document).getElementById(id); if (r) out.push(words(r.textContent)); }      // an id is its own tree's (an element a page has removed has none)
    return out.map(words).filter(Boolean);
  };
  const where = () => { let a = document.activeElement; while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement; return a ? {tag: a.tagName, type: a.type || null, editable: !!(a.isContentEditable || /^(INPUT|TEXTAREA)$/.test(a.tagName))} : null; };
  const newId = () => Math.random().toString(36).slice(2);
  let documentId = newId();      // one for each document: the guard above lets the script in once; a document opened anew (`document.open`, as `setContent` does) is another, and has its own (see `arm`)
  const send = o => { try { window.__ae(JSON.stringify({t: Date.now(), url: location.href, ...(window === window.top ? {doc: documentId} : {}), ...o})); } catch (x) {} };      // `doc`: which document of the page an event is of, as the tree's (a frame's own is not the page tree's)
  // A note that something changed, for the runtime to read the tree again after (the tree comes through this port: axtree.py). One note at a time, a moment after the change.
  let ticking = false, again = null;
  const tick = why => { if (ticking) { if (why !== 'scripted-key' || !again) again = why; return; } ticking = true; send({e: 'tick', why}); setTimeout(() => { ticking = false; if (again) { const w = again; again = null; tick(w); } }, 20); };
  // A `keyup` that a script dispatched is no key of the test's (predict.py `KEY_READS`): the tree is read for it all the same, under a reason of its own, which never takes the place of another that waits.
  const ticks = ['input', 'change', 'keyup', 'load', 'hashchange', 'popstate', 'pageshow', 'readystatechange', 'scroll'].map(type => [type, e => tick(type === 'keyup' && !e.isTrusted ? 'scripted-key' : type)]);      // one handler each, made once: `arm` can add them again and none is doubled
  tick('installed');
  const onScroll = () => { last.scroll = Date.now(); };
  const onKeydown = e => {
    if (!e.isTrusted) return;
    last.key = Date.now(); if (e.key === 'Tab') { last.tab = last.key; noteTransforms(); }      // the trigger's guess for a dialog (`triggerAt`)
    send({e: 'keydown', key: e.key, code: e.code, ctrl: e.ctrlKey, alt: e.altKey, meta: e.metaKey, shift: e.shiftKey, at: where()});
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
  const listen = tree => { if (tree && tree.nodeType === 11 && !listened.has(tree)) { listened.add(tree); tree.addEventListener('focusin', onFocus, true); } };
  const inDialog = el => { for (let n = el; n; n = hostOf(n)) if (n.closest('dialog, [role="dialog"], [role="alertdialog"]')) return true; return false; };
  // Whether the element is shown as it takes the focus: the tree is read some time later, when a menu may have closed and the browser calls the stop hidden (predict.py `shown_on_focus`). `null` where the check threw.
  const shown = el => {
    try {
      if (!visible(el)) return false;
      for (let n = el; n; n = hostOf(n)) if (n.closest('[aria-hidden="true"]')) return false;      // out of a shadow tree too, as `inDialog` goes      // out of a shadow tree too, as `inDialog` goes
      return true;
    } catch (x) { return null; }
  };
  // How many elements of the focused element's own kind (same tag and `role`) are shown as it takes the focus, after the page's own `focus` handlers, where its kind has a position in a set. The tree is read some time
  // later, when a page that loads more as the focus scrolls it may hold a larger set (predict.py `set_as_at_focus`, A11-991).
  const IN_SET_TAGS = ['article', 'li', 'option', 'dt'], IN_SET_ROLES = ['article', 'comment', 'listitem', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'option', 'radio', 'tab', 'term', 'treeitem'];
  const ofKind = el => {
    const tag = el.localName, role = el.getAttribute('role');
    if (!IN_SET_TAGS.includes(tag) && !IN_SET_ROLES.includes(role)) return {};
    try { return {ofKind: [...el.getRootNode().querySelectorAll(CSS.escape(tag))].filter(n => n.getAttribute('role') === role && shown(n)).length}; } catch (x) { return {}; }      // the move is told whatever the count does
  };
  const onFocus = e => {
    if (heard.has(e)) return; heard.add(e);
    const el = e.composedPath()[0];
    if (!e.isTrusted || !el || el.nodeType !== 1) return;
    last.focusin = Date.now(); if (markEntered(el)) queueMicrotask(observe);      // a dialog the focus went into says so (`focusMovedIn`)
    listen(el.shadowRoot);      // a host that takes the focus itself: a move from it into its tree is not told outside
    for (let n = el; hostOf(n); n = hostOf(n)) listen(n.getRootNode());
    focused.set(++focusSeq, el); if (focused.size > 1024) focused.delete(focused.keys().next().value);
    send({e: 'focusin', seq: focusSeq, tag: el.tagName.toLowerCase(), id: el.id || null, role: el.getAttribute('role'), names: names(el), pictured: pictured(el), drawn: drawn(el), shown: shown(el), inDialog: inDialog(el), ...ofKind(el)});
    if (carriedAway(el)) send({e: 'carried', seq: focusSeq});
  };
  // A page that moves its track in its own focus handler can carry the element out of the box that clips it before NVDA reads it (A11-931, 18633's carousel of links). The tree is read too late to say so: a test's next
  // Tab often comes first, and moves the track again. So it is looked at here, in the page: the inline `transform` of what has one is noted as Tab is pressed, and compared as the element takes the focus, by when the
  // page's `focus` handlers have run (a `focusin` handler's move comes too late to be seen). A transform that glides (`getAnimations`) has not moved anything yet, and neither does a scroll of the browser's own, which
  // changes none. No listener of its own: the runtime's one for `focusin` is enough. (Two more once seemed to lose 18104's framed video its focus; the frame was lost without them too, having been made before this script was set to run in it: `_check_frames`, A11-984.)
  const above = el => { const out = []; for (let n = el; (n = n.parentElement || hostOf(n)) && n !== document.body && n !== document.documentElement;) out.push(n); return out; };
  let noted = null;      // element -> its inline transform at the last Tab
  const noteTransforms = () => { try { noted = new WeakMap([...document.querySelectorAll('[style*="transform"]')].map(n => [n, n.style.transform])); } catch (x) {} };
  // Whether a box above the element cuts it off wholly, on an axis it clips. `overflow` does nothing to a box of no layout of its own, and an absolute element passes a box that neither is positioned nor transformed
  // (axtree.py `passes_by`).
  const clippedAway = (el, boxes) => {
    const at = el.getBoundingClientRect();
    if (!(at.width > 0 && at.height > 0)) return false;
    let position = getComputedStyle(el).position;
    return boxes.some(n => {
      const style = getComputedStyle(n);
      if (position === 'fixed' || (position === 'absolute' && style.position === 'static' && style.transform === 'none')) return false;
      position = style.position;
      if (style.display === 'inline' || style.display === 'contents') return false;
      const box = n.getBoundingClientRect();
      return (style.overflowX !== 'visible' && (at.right <= box.left || at.left >= box.right)) || (style.overflowY !== 'visible' && (at.bottom <= box.top || at.top >= box.bottom));
    });
  };
  const carriedAway = el => {
    try {
      if (!noted) return false;
      const boxes = above(el);
      return boxes.some(n => (n.style?.transform || '') !== (noted.get(n) || '') && !n.getAnimations().length) && clippedAway(el, boxes);
    } catch (x) { return false; }      // not known: the trees are left to say it
  };
  // A frame that holds nothing to focus (an embedded video, an advertisement) takes the focus itself: no element of it gets a `focusin`, the page that holds it hears a `focusout` and nothing else, and NVDA says the frame's
  // document. The frame's own window hears the focus: told as a move to its document when, a moment later, no element of the frame has it. A frame that holds a control hears the window first, with the body still the active
  // element (measured), and then the control's own `focusin`, which tells it.
  const onFrameFocus = e => {
    if (!e.isTrusted || e.target !== window) return;
    setTimeout(() => {
      const at = document.activeElement;
      if (!document.hasFocus() || (at && at !== document.body && at !== document.documentElement)) return;
      focused.set(++focusSeq, document); if (focused.size > 1024) focused.delete(focused.keys().next().value);
      send({e: 'focusin', seq: focusSeq, tag: 'html', id: null, role: null, names: [words(document.title)].filter(Boolean), pictured: '', drawn: '', inDialog: false, frame: true});
    }, 0);
  };

  // Each observer of the document, as a function that sets it on the document the window has now (`__aeRenew`).
  const watching = [];
  const watch = (observer, options) => { const set = () => observer.observe(document, options); watching.push(set); set(); };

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
  const onBlur = () => setTimeout(() => {
    const f = document.activeElement;
    if (f && f.tagName === 'IFRAME' && !watchedFrames.has(f)) { watchedFrames.add(f); f.addEventListener('load', () => setTimeout(() => observe(), 0)); }
    observe();
  }, 0);

  // Dialogs that are open, and fields with an error message. The flags are made from what appeared; they are reported when the set changes.
  let digest = '';
  const observe = () => {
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
      for (const what of [cs.overflowX, cs.overflowY, cs.position, cs.transform, cs.translate, cs.rotate, cs.scale, cs.perspective, cs.filter, cs.backdropFilter, cs.contain, cs.willChange]) h = (Math.imul(h, 31) + word(what)) | 0;      // what clips a box's contents (axtree.py `clipped_by`) or holds its fixed boxes (`holds_fixed`), which can change with no box moving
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
    if (document === held) return;
    held = document; documentId = newId();
    arm(); watching.forEach(set => set()); tick('replaced'); observe();      // a listener the window has kept is not added twice
    document.querySelectorAll('iframe, frame').forEach(renew);
  };
  const renewOwn = () => window.__aeRenew();
  const onFrameLoad = e => renew(e.target);
  const listenOn = addEventListener;      // the window's own, taken before a page's script can wrap it: what a wrapper adds again is another listener, and the key would be told twice
  const dispatch = typeof dispatchEvent === 'function' ? dispatchEvent : event => globalThis.dispatchEvent(event);      // the window's own too: a page's `dispatchEvent` can send nothing, and every listener would seem lost
  const arm = () => {
    for (const [type, handler] of ticks) listenOn(type, handler, true);
    listenOn('keydown', onKeydown, true);
    if (window === window.top) listenOn('blur', onBlur, true);
    listenOn('scroll', onScroll, {capture: true, passive: true});
    listenOn('focusin', onFocus, true);
    if (window !== window.top) listenOn('focus', onFrameFocus, true);
    listenOn('load', renewOwn);      // ahead of `observe`: a frame in a shadow tree, whose `load` the page above does not hear
    listenOn('load', observe);
    listenOn(ALIVE, onAlive);
    document.addEventListener('load', onFrameLoad, true);      // on the document: the `load` of an element does not reach the window
  };
  arm();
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
  // Makes a frame that was not heard heard again, and has it tell its state once more: what it sent until now may not have arrived.
  window.__aeCure = () => { digest = ''; if (document !== held) return window.__aeRenew(); arm(); tick('relistened'); observe(); };
})()"""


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


LISTEN_TRIES = 5      # times LISTENER is run in a target whose documents are replaced as it is run (`Cdp._run_listener`)
LOAD_SAID_TWICE = 2.0      # seconds: a load that both this connection and a page's process say they heard is one load
RAW_LOG = os.environ.get('AE_RAW')      # a file to append the raw answers of each tree read to: how a DevTools fixture is made
CONVERSATION_LOG = os.environ.get('AE_CONVERSATION')      # a file to append one line to for each tree read: the commands it sent, what the browser answered, and the tree it made (middleware/runtime/fixtures/incremental)
PROFILE_LOG = os.environ.get('AE_PROFILE')      # a file to append one line to for each tree read: what it cost (the round trip to the browser, the conversion, the whole read) and how it was made (A11-229)


def browser_build(version):
    """The Chromium build a browser names in `Browser.getVersion`'s `product`, or `/json/version`'s `Browser` ('HeadlessChrome/156.0.8078.4', 'Chrome/156.0.8078.4', 'Edg/155.0.4283.1'), or None when it names none."""
    found = re.search(r'/(\d+\.\d+\.\d+\.\d+)\b', version or '')
    return found.group(1) if found else None


class Cdp(Devtools):
    """Calls `on_event(event)` for each trusted keydown and focusin in any page of the browser that `finder` connects to (`own_browser.OwnBrowser`, or `devtools.AtPort`). Reconnects when the browser is launched again (a Playwright worker is restarted).

    It is also where the trees come from (axtree.py, the only tree source): each note that a page changed makes it read the page's accessibility tree and
    DOM through the same port (incremental.py: whole, or from what changed when only the focus did), and `on_tree(snapshot)` is called with the node list the emulator reads. With `verify`, each incremental read is
    checked against one from scratch, and `on_verify(record)` is called where they differ. `on_connect()` is called each time the browser is reached (the first, and again after a launch),
    and `on_read_failed(body)` for each tree read that raised. With `on_facts`, each document's page is asked for PAGE_FACTS_JS after its first loaded tree is handed on, and `on_facts(body)` is called with the answer. Each event carries the number of its page, which is the one its trees carry (`page`).

    A page is read by a process of its own (`page_reader.PageReaders`). It is read here instead where no process can be had for it, and in a run that keeps what each read was given (AE_RAW, AE_CONVERSATION), which
    is written from this process; `reads['inProcess']` counts the trees read here."""
    on_facts = None      # until `__init__` says otherwise

    def __init__(self, finder, on_event, on_tree, on_attach=lambda target, browser: None, on_connect=lambda: None, verify=False, on_verify=lambda body: None, on_read_failed=lambda body: None, on_facts=None):
        self.finder, self.on_event, self.on_attach, self.on_tree, self.on_connect = finder, on_event, on_attach, on_tree, on_connect
        self.verify, self.on_verify, self.on_read_failed = verify, on_verify, on_read_failed
        self.on_facts, self.facts_asked = on_facts, {}      # `facts_asked`: session -> the root of the document whose facts have been asked for
        self.ws = None; self.browser = None; self.next_id = 0; self.stopped = False; self.installed = set(); self.lock = threading.Lock(); self.outbox = []; self.out = threading.Lock(); self.target_of = {}; self.url_of = {}
        self.replies = {}; self.wanted = {}; self.wake = threading.Condition(); self.seq = 0; self.page_numbers = {}; self.readers = {}; self.generation = 0; self.hints = {}; self.loaded = set(); self.visited = {}; self.contexts = {}; self.reading = {}; self.serving = set(); self.read_ended = {}; self.tree_threads = {}; self.heard_load = {}; self.reads = {'full': 0, 'incremental': 0, 'verified': 0, 'differing': 0, 'failed': 0, 'inProcess': 0, 'fullMs': 0.0, 'incrementalMs': 0.0}
        self.ending = None
        self.asked = 0; self.heard_answers = set()      # `_check_heard`: how many times a frame has been asked, and the numbers of the questions whose answers have come through `__ae`
        self.checking = set()      # (session, context) of each frame's document that is being asked, or was given up on
        self.frames = {}; self.frame_count = {}; self.focus_frame = {}      # frames: a frame's session -> {'page': the page's session, 'id': the frame's id, 'number': its number in the page}; frame_count: a page's session -> how many frames it has had; focus_frame: a page's session -> the session of the frame that has the focus
        self.page_readers = None if RAW_LOG or CONVERSATION_LOG else page_reader.PageReaders(page_reader.command(verify))
        self.thread = threading.Thread(target=self._run, daemon=True, name='cdp'); self.thread.start()
        self.trees = threading.Thread(target=self._trees, daemon=True, name='trees'); self.trees.start()

    def _connect(self):
        ws, product, address = self.finder.connect(lambda: self.stopped)
        if ws:
            self.browser = browser_build(product)      # the build that is running, which is not always the one Playwright's browsers.json names (a team's channel or executablePath)
            if self.page_readers: self.page_readers.browser = address      # before any page of it is attached, so before any reader is given one
        return ws

    def _run(self):
        while not self.stopped:
            self.ws = self._connect()
            if self.ws is None: return
            self.installed.clear(); self.target_of.clear(); self.url_of.clear(); self.frames.clear(); self.frame_count.clear(); self.focus_frame.clear(); self.generation += 1
            if self.page_readers and self.generation > 1: self.page_readers.restart()      # the processes of the browser before are of no use
            with self.wake: self.wanted.clear()      # the tree reader takes from it under this lock
            try:
                self.on_connect()
                # A page is held until its listener is in, so that a test that is quick still has its first tree read (everything but a page is let go at once, below)
                self._send('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True})
                self._send('Target.setDiscoverTargets', {'discover': True})
                while True: self._handle(json.loads(self.ws.recv()))
            except (ConnectionError, OSError): pass
            finally:
                self.ws.close(); self._abandon_replies()
                if not self.stopped: self._detach_all()      # the pages of a browser that has gone are closed ones, and are let go before it is reached again

    def _handle(self, m):
        if 'id' in m: return self._answered(m)
        method = m.get('method')
        if method == 'Target.targetInfoChanged' and m['params']['targetInfo']['type'] == 'page': self.url_of[m['params']['targetInfo']['targetId']] = m['params']['targetInfo']['url']
        if method == 'Target.attachedToTarget' and m['params']['targetInfo']['type'] == 'iframe' and m.get('sessionId') in self.target_of: self._install_frame(m['params']['sessionId'], m['sessionId'], m['params']['targetInfo']['targetId'])      # a frame of another site, in a page that is read (the page's own session says so)
        elif method == 'Target.attachedToTarget' and m['params']['targetInfo']['type'] != 'page' and m['params'].get('waitingForDebugger'):
            self._send('Runtime.runIfWaitingForDebugger', {}, m['params']['sessionId'])      # a worker, a frame of no page that is read: not read here, and not to be kept waiting
        if method == 'Target.attachedToTarget' and m['params']['targetInfo']['type'] == 'page':
            self.target_of[m['params']['sessionId']] = m['params']['targetInfo']['targetId']; self.url_of[m['params']['targetInfo']['targetId']] = m['params']['targetInfo']['url']
            self._install(m['params']['sessionId'], m['params']['targetInfo']['targetId'])
        elif method == 'Target.targetCreated' and m['params']['targetInfo']['type'] == 'page' and m['params']['targetInfo']['targetId'] not in self.installed:
            self._send('Target.attachToTarget', {'targetId': m['params']['targetInfo']['targetId'], 'flatten': True})
        elif method == 'Target.detachedFromTarget': self._detached(m['params'].get('sessionId'))
        elif method == 'Target.targetDestroyed': self._forget_target(m['params'].get('targetId'))      # a late `targetInfoChanged` can put the address back after the detach
        elif method in ('Runtime.executionContextCreated', 'Runtime.executionContextDestroyed', 'Runtime.executionContextsCleared'): self._track_context(m)
        elif method == 'Page.frameStoppedLoading': self._loaded_frame(m.get('sessionId'), m['params']['frameId'])
        elif method == 'Page.javascriptDialogOpening' and m['params'].get('type') != 'beforeunload':      # a native alert, confirm or prompt: not in the DOM, so the page cannot tell of it. Not a `DialogEvent` (its role is a DOM one); a mark of its own (dialog_events.py)
            target = self.target_of.get(m.get('sessionId'))
            if target is not None: self._deliver({'e': 'native-dialog', 'type': m['params'].get('type'), 't': round(time.time() * 1000), 'pageUrl': self.url_of.get(target), 'url': self.url_of.get(target), 'page': self._page_number(self.generation, target)})
        elif method == 'Accessibility.nodesUpdated':      # a node the reader asked after has changed, whatever raised no event of the page's (a CSS rule, the browser's own state): read again, with what the browser says
            session = m.get('sessionId')
            with self.wake: self.hints.setdefault(session, []).append(m['params'].get('nodes') or [])
            self._want(session, 'nodesUpdated')
        elif method == 'Accessibility.loadComplete':
            session = m.get('sessionId')
            with self.wake: self.loaded.add(session); self.heard_load[session] = time.time()
            self._want(session, 'loadComplete')
        elif method == 'Runtime.bindingCalled' and m['params']['name'] == '__ae':
            try: event = json.loads(m['params']['payload'])
            except ValueError: return
            if event.get('e') == 'heard': self.heard_answers.add(event.get('n')); return      # an answer to `_check_heard`, not an event of the page's
            session = m.get('sessionId')
            if event.get('e') == 'tick': self._want(session, event.get('why', 'tick')); return      # a note for the tree reader, not an event for the predictor
            if event.get('e') == 'carried': self._carried_away(session, event.get('seq')); return      # a note on the `focusin` before it
            event = stamp_time(event, round(time.time() * 1000))      # before anything else is done with it: the page chose what `t` is
            frame = self.frames.get(session)      # told by the listener of a frame of another site: it is the page's event, from a frame
            target = self.target_of.get(frame['page'] if frame else session)
            if frame: event['inFrame'] = True
            self._note_focus(frame['page'] if frame else session, session if frame else None, event)
            event['pageUrl'] = self.url_of.get(target)      # the address of the page the frame is in: a frame's own address is not the page's
            if target is not None: event['page'] = self._page_number(self.generation, target)
            if event.get('e') == 'focusin' and type(event.get('seq')) is int: self._resolve(session, m['params'].get('executionContextId'), event)      # told on, and the tree read, once the browser has said which DOM node it is
            else: self._deliver(event); self._want(session, event.get('e'))

    def _detached(self, gone):
        """A page or frame that is closed answers nothing more: what waits for it is told so, and nothing is kept of it. With the last session of a page the predictor is told that the page has closed (`closed`, once, and only of a
        page it has heard of: one with a number). A tree read in flight is let finish, as it may be the page's only one (`_serve`)."""
        frame = self.frames.pop(gone, None)
        if frame and self.focus_frame.get(frame['page']) == gone: self.focus_frame.pop(frame['page'], None)      # a frame that is gone holds the focus no more
        its_frames = [session for session, held in self.frames.items() if held['page'] == gone]
        with self.wake:      # with `_serve`, which numbers a page under this lock: one of the two tells of the close
            target = self.target_of.pop(gone, None)
            closed = target is not None and not self._attached(target)
            number = self.page_numbers.get((self.generation, target)) if closed else None
        self._drop_reader((self.generation, target))
        sessions = (gone, *its_frames)
        for session in sessions: self._fail_session(session)
        for session in sessions: self._forget_session(session)      # after what waited has been told: an answer that ends a `Resolution` asks for a tree again
        if closed: self._forget_target(target)
        if number is not None: self._tell_closed(number)

    def _detach_all(self):
        for session in list(self.target_of): self._detached(session)

    def _attached(self, target): return target in list(self.target_of.values())

    def _drop_reader(self, page):
        self.readers.pop(page, None)      # its uids are of no use to a page that is gone
        if self.page_readers: self.page_readers.drop(page)

    def _forget_session(self, session):
        with self.wake:
            for held in (self.wanted, self.hints, self.visited, self.contexts, self.heard_load, self.read_ended): held.pop(session, None)
            self.loaded.discard(session)
        for held in (self.frames, self.frame_count, self.focus_frame, self.facts_asked): held.pop(session, None)

    def _forget_target(self, target):
        self.installed.discard(target); self.url_of.pop(target, None)

    def _tell_closed(self, number): self._deliver({'e': 'closed', 't': round(time.time() * 1000), 'page': number})

    def _deliver(self, event, pending=False):
        """Hands an event to `on_event` in the order its page made them: one that waits for the browser's answer (a `focusin`, see `Resolution`) holds back the events after it of that page, so that a key typed after a focus move is heard after it, and those of no other. Returns the entry to `_release`."""
        entry = {'event': event, 'ready': not pending}
        with self.out: self.outbox.append(entry); self._flush()
        return entry

    def _carried_away(self, session, seq):
        """`carriedAway` on the `focusin` that waits for its `Resolution`: the page's own handlers moved the element out of the box that clips it as it took the focus (LISTENER). The page says so in the
        same event, so it is heard before the browser answers what was asked of that element."""
        with self.out:
            for entry in self.outbox:
                if not entry['ready'] and entry.get('session') == session and entry['event'].get('seq') == seq: entry['event']['carriedAway'] = True

    def _release(self, entry):
        with self.out: entry['ready'] = True; self._flush()

    def _flush(self):
        waiting, at = set(), 0      # `waiting`: the pages that have an event held
        while at < len(self.outbox):
            page = self.outbox[at]['event'].get('page')
            if self.outbox[at]['ready'] and page not in waiting: self.on_event(self.outbox.pop(at)['event'])
            else: waiting.add(page); at += 1

    def busy(self):
        """Whether the browser's side still has something to give: an event that waits (for its own `Resolution`, or behind one), or a tree that is wanted or being read."""
        with self.out:
            if self.outbox: return True
        with self.wake: return bool(self.wanted) or bool(self.serving)

    def undelivered(self):
        """Takes the events that have not been handed on, as they are."""
        with self.out: held, self.outbox = self.outbox, []
        return [dict(entry['event']) for entry in held]

    def _page_number(self, generation, target):
        with self.wake: return self.page_numbers.setdefault((generation, target), len(self.page_numbers))

    def _resolve(self, session, context, event):
        """Tells on a `focusin` after asking the browser which element it is: see `Resolution`."""
        entry = self._deliver(event, pending=True); entry['session'] = session
        Resolution(self, session, event, entry).start(context)

    def _want(self, session, why):
        if not session: return
        if session in self.frames: session = self.frames[session]['page']      # what a frame says is for the tree of the page that holds it
        with self.wake: self.wanted.setdefault(session, set()).add(why); self.wake.notify()

    def _read(self, session, target, generation, cost=None):
        """The converted tree of one page, with what reading it cost put into `cost`: read by the page's own process, or here where it has none."""
        process = self._process_of(session, target, generation)
        if process:
            try: return self._read_apart(process, session, target, cost)
            except page_reader.Died as e:
                if self.stopped: raise RuntimeError(f'the run ended while the page was read: {e}')      # the process was ended by `stop`: not a read to make again here
                print(f'the reader process of a page is given up, and the page read in the runtime: {e}', file=sys.stderr)
                self.page_readers.give_up((generation, target))
        return self._read_here(session, target, generation, cost)

    def _process_of(self, session, target, generation):
        if not self.page_readers or session not in self.target_of: return None
        return self.page_readers.of((generation, target), target, lambda why: self._process_wants(session, why))

    def _process_wants(self, session, why):
        """What a page's process says: the page is to be read again. Of a load it says what this connection may not have heard (it did not ask for the page's tree, which the browser says a load of it for); the same load is not read twice."""
        if session not in self.target_of: return      # the page has been closed: nothing is kept of it
        if why == 'loadComplete':
            with self.wake:
                if time.time() - self.heard_load.get(session, 0) > LOAD_SAID_TWICE: self.loaded.add(session)
        self._want(session, why)

    def _read_apart(self, process, session, target, cost):
        _, visits, loaded = self._heard(session)      # the browser tells this connection of no node it has not been asked about: what it says of the page's nodes, the process hears itself
        self.reading[session] = process
        try: answer = process.read(visits, loaded)
        finally: self.reading.pop(session, None)
        self._account(target, answer, answer.tree)
        if cost is not None: cost.update(answer.cost)
        return answer.tree

    def _read_here(self, session, target, generation, cost):
        """The page's reader (incremental.py) is taken before the read: a page that is closed while it is read forgets its reader (`Target.detachedFromTarget`), and a tree made by a new one
        numbers every node again, which the predictor takes for a new document and speaks again."""
        import incremental
        reader = self.readers.get((generation, target)) or incremental.Reader(verify=self.verify, keep=self._keep if RAW_LOG else None)
        told = self._tell(reader, session)
        talk = []
        def ask(commands):
            answers = self.call_many(commands, session)
            if CONVERSATION_LOG and not reader.checking: talk.append([commands, answers])      # what `verify` asks for itself is not part of the read
            return answers
        contexts = self._contexts_of(session)
        self.reading[session] = reader
        try: converted = reader.read(ask, contexts.get)
        finally: self.reading.pop(session, None)
        self._account(target, reader, converted)
        with self.wake: self.reads['inProcess'] += 1
        if CONVERSATION_LOG: self._talk(target, reader, talk, contexts, converted, told)
        if session in self.target_of: self.readers.setdefault((generation, target), reader)      # a page that went while it was read leaves nothing behind
        if cost is not None: cost.update(reader.cost)
        return converted

    def wait_for_first_reads(self, limit=6.0):
        """Returns when no page is being read for the first time, but for those whose read began more than `limit` seconds ago: each is waited for by itself, so that a very large page does not end the wait for the page that came after it. The predictor's work (speech, sweeps) and the reading of a tree share one Python's lock: a page of twenty thousand
        nodes is read in 1.5 s alone and 4 s beside a sweep, which is longer than a test that walks it lasts, and a page that is closed before it has been read has no prediction at all."""
        while True:
            began = [r.urgent_since for r in list(self.reading.values())]      # each read once: its own thread clears it
            if not any(since is not None and time.time() - since <= limit for since in began): return
            time.sleep(0.02)

    def _tell(self, reader, session):
        """What the browser said of the page since its last read, given to the reader (and returned as it was said, for AE_CONVERSATION)."""
        hints, visits, loaded = self._heard(session)
        page_reader.tell(reader, hints, visits, loaded)
        return {'hints': hints, 'visits': visits, 'loaded': loaded}

    def _heard(self, session):
        """What the reader of the socket has put down of a page since its last read: the nodes said to have changed, the elements the focus has been on, and whether a document has loaded. It is told once."""
        with self.wake:
            hints = self.hints.pop(session, []); visits = self.visited.pop(session, ()); loaded = session in self.loaded; self.loaded.discard(session)
        return list(hints), sorted(visits), loaded

    def _account(self, target, reader, converted):
        """The counts of the run's reads (the run summary's `treeReads`), and a record where `verify` found the incremental tree differ from a read from scratch."""
        how = reader.cost.get('how')
        with self.wake:      # the reads of several pages count into the same totals
            self.reads[how] += 1; self.reads[how + 'Ms'] = round(self.reads[how + 'Ms'] + reader.cost.get('totalMs', 0), 1)
            if reader.mismatches: self.reads['differing'] += 1
            elif self.verify and how == 'incremental' and reader.cost.get('verified') == 'same': self.reads['verified'] += 1
        if reader.mismatches: self.on_verify({'ok': False, 'page': target, 'diff': reader.mismatches, 'ax': reader.ax_found, 'nodes': len(converted['nodes'])})

    def _keep(self, raw):
        """AE_RAW=<file>: what each read was given, whole, one line each (as AE_RECORD keeps what the runtime was told), for the fixtures `test_axtree.py` converts."""
        with self.out, open(RAW_LOG, 'a') as f: f.write(json.dumps(raw, separators=(',', ':')) + '\n')

    def _talk(self, target, reader, talk, contexts, converted, told):
        """AE_CONVERSATION=<file>: each read as it was had, for a test to have it again: what the browser said since the last read, the commands sent and the answers, and the tree made. Every read is kept, so that the reader's
        state is the same when they are played in order; `verified` says whether `verify` found an incremental read the same as one from scratch."""
        with self.out, open(CONVERSATION_LOG, 'a') as f:
            f.write(json.dumps({'page': target, 'how': reader.cost.get('how'), 'reason': reader.cost.get('reason'), 'verified': reader.cost.get('verified'), 'contexts': contexts, 'told': told, 'conversation': talk, 'tree': converted}, separators=(',', ':')) + '\n')

    def _profile(self, page, why, took, cost):
        """AE_PROFILE=<file>: one line for each tree read, with what it cost."""
        with self.out, open(PROFILE_LOG, 'a') as f: f.write(json.dumps({'at': round(time.time() * 1000), 'page': page, 'why': why, 'totalMs': round(took * 1000, 1), **cost}, separators=(',', ':')) + '\n')

    def _trees(self):
        """Gives each page that has changed, and has none, a reader of its own (`_page_trees`), so that the first tree of one page is not waited for behind a slow read of another."""
        while not self.stopped:
            with self.wake:
                unread = [session for session in self.wanted if session not in self.tree_threads]
                if not unread: self.wake.wait(0.5)
                for session in unread:
                    self.tree_threads[session] = threading.Thread(target=self._page_trees, args=(session,), daemon=True, name='trees')
                    self.tree_threads[session].start()

    def _page_trees(self, session):
        """Reads one page's tree until nothing more is wanted of it, one read at a time (its `incremental.Reader` holds what the last read left), and rests as long as a read took when that was more than a tenth of
        a second (so that reading is at most half the time of a busy page)."""
        try:
            while not self.stopped:
                with self.wake:
                    why = self.wanted.pop(session, None)
                    if why is None: return
                    self.serving.add(session)
                try: took = self._serve(session, why)
                finally:
                    with self.wake:
                        self.serving.discard(session)      # after the tree has been handed on, so that `busy` holds until it has
                        if session in self.target_of: self.read_ended[session] = time.monotonic()      # what waits for this read's page counts from here (`Resolution`)
                if took > 0.1: time.sleep(min(took, 0.5))      # a page that is slow to read is not read more than half the time; a quick one is read again at once, because a test that is quick is closed in a few tens of milliseconds
        finally:
            with self.wake: self.tree_threads.pop(session, None); self.wake.notify()      # what was wanted of it since is for another reader to take

    def _serve(self, session, why):
        """Reads one page's tree and hands it on. Returns how long the read took, or 0 where there is no tree to hand on."""
        target = self.target_of.get(session)
        if target is None: return 0
        generation = self.generation
        try: return self._read_and_hand_on(session, target, generation, why)
        finally:
            if not self._attached(target): self._drop_reader((generation, target))      # closed while it was read, however the read ended: a reader may have been taken for it since `_detached`

    def _read_and_hand_on(self, session, target, generation, why):
        started = time.time(); cost = {}
        try: converted = self._read_frame(session, self._read(session, target, generation, cost), cost)
        except (RuntimeError, TimeoutError, ConnectionError, OSError, ValueError) as e: return self._read_failed(generation, target, e)      # the page is gone, or navigating: the next note reads it again
        except Exception as e:      # a tree this cannot convert is one tree lost, and not the end of the trees
            import traceback; traceback.print_exc(); return self._read_failed(generation, target, e)
        if generation != self.generation: return 0
        if len(converted['nodes']) <= 1: return 0      # a document with nothing in it yet (the blank page a navigation starts from): its language, which the page has not set yet, would be taken for the page's
        took = time.time() - started
        with self.wake:      # numbered and handed on in one step: `Ordered` (main.py) starts from the first number it is given, and drops a lower one that comes after it
            unheard = (generation, target) not in self.page_numbers
            number = self._page_number(generation, target)
            closed = not self._attached(target)      # closed while it was read
            self.seq += 1
            self.on_tree({'kind': 'snap', 'seq': self.seq, 't': round(started * 1000), 'page': number, 'why': sorted(w for w in why if w), 'ms': round(took * 1000, 1), **converted})
        if PROFILE_LOG: self._profile(number, sorted(w for w in why if w), took, cost)
        if closed and unheard: self._tell_closed(number)      # `_detached` found no number to tell of
        if self.on_facts and not closed: self._ask_page_facts(session, converted, {'t': round(started * 1000), 'page': number, 'url': converted['url']})
        return took

    def _ask_page_facts(self, session, tree, of):
        """Asks a document's page for PAGE_FACTS_JS, once its first loaded tree has been handed on, and waits for nothing: the tree is not held up, and `on_facts` is called when the answer comes, with `of` (the
        tree's time, page and address). A page that does not answer is asked again after its next tree."""
        root = tree['nodes'][0]
        if not root.get('docLoaded', True) or self.facts_asked.get(session) == root['uid']: return
        self.facts_asked[session] = root['uid']
        def answered(message):
            found = message.get('result', {}).get('result', {}).get('value')
            if found is None: self.facts_asked.pop(session, None)
            else: self.on_facts({**found, **of})
        try: self._post('Runtime.evaluate', {'expression': PAGE_FACTS_JS, 'returnByValue': True}, session, then=answered)
        except (RuntimeError, ConnectionError, OSError): self.facts_asked.pop(session, None)

    def _read_failed(self, generation, target, error):
        with self.wake: self.reads['failed'] += 1
        self.on_read_failed({'t': round(time.time() * 1000), 'page': self._page_number(generation, target), 'url': self.url_of.get(target), 'error': f'{type(error).__name__}: {error}'})
        return 0

    def _install(self, session, target):
        if target in self.installed: return
        self.installed.add(target); self.on_attach(target, self.browser)
        self._send('Runtime.enable', {}, session)      # without it the browser does not send `Runtime.bindingCalled`
        self._send('Runtime.addBinding', {'name': '__ae'}, session)
        self._send('Accessibility.enable', {}, session)      # the browser then says when a node it was asked about has changed (nodesUpdated) and when a document has loaded (loadComplete), and answers getChildAXNodes
        self._send('Page.enable', {}, session)      # the script below is run on each new document only while the Page domain is enabled
        self._send('Page.addScriptToEvaluateOnNewDocument', {'source': LISTENER}, session)
        self._run_listener(session)      # the document already there
        self._check_frames(session)      # and the documents of its frames that are
        self._send('Target.setAutoAttach', {'autoAttach': True, 'waitForDebuggerOnStart': True, 'flatten': True}, session)      # a frame of another site is a target, and the browser says so to the page that holds it
        self._send('Runtime.runIfWaitingForDebugger', {}, session)

    def _install_frame(self, session, page_session, frame_id):
        """A frame of another site is a target of its own, and its listener is the page's (LISTENER): the keys and focus moves in it are told as the page's own, with `inFrame`, and its tree is read where it holds the focus (`_read_frame`). The frame is
        held until its listener is in, as a page is (`Runtime.runIfWaitingForDebugger`)."""
        number = self.frame_count[page_session] = self.frame_count.get(page_session, 0) + 1
        self.frames[session] = {'page': page_session, 'id': frame_id, 'number': number}
        self._send('Runtime.enable', {}, session)
        self._send('Runtime.addBinding', {'name': '__ae'}, session)
        self._send('Accessibility.enable', {}, session)
        self._send('Page.enable', {}, session)
        self._send('Page.addScriptToEvaluateOnNewDocument', {'source': LISTENER}, session)
        self._run_listener(session)
        self._check_frames(session)      # a frame of another site that was there before this connection has frames of its own already
        self._send('Runtime.runIfWaitingForDebugger', {}, session)

    def _run_listener(self, session, tries=LISTEN_TRIES):
        """Runs LISTENER in the document the target has, and again if that document was replaced under it (A11-807). A page can begin to navigate before the commands sent to hold it have taken effect: the new document is then made
        before `addScriptToEvaluateOnNewDocument` covers it, and the navigation ends this evaluate with an error. Nothing else would listen on that document, and the page would be heard from its frames only. The script runs once in a
        document (`__aeKeys`), so to run it again is no change where it ran. A page or browser that has gone is not asked again."""
        def answered(message):
            error = (message.get('error') or {}).get('message')
            if error is None or error in (PAGE_CLOSED, BROWSER_GONE): return
            if tries > 1: self._run_listener(session, tries - 1)
            else: print(f'a page or frame could not be listened on, and what it does is not heard: {error}', file=sys.stderr)
        self._post('Runtime.evaluate', {'expression': LISTENER}, session, then=answered)

    def _check_frames(self, session):
        """Asks each frame the page has as its listener goes in. A frame's document that was made before `addScriptToEvaluateOnNewDocument` took effect has no listener, and `_run_listener` runs it in the main document
        alone: 18104's framed video was silent this way (A11-984). One that has loaded by now is told of by no `frameStoppedLoading` either."""
        def answered(message):
            below = list(message.get('result', {}).get('frameTree', {}).get('childFrames', []))
            while below:
                each = below.pop()
                below += each.get('childFrames', [])
                self._check_heard(session, each['frame']['id'])
        self._post('Page.getFrameTree', {}, session, then=answered)

    def _loaded_frame(self, session, frame):
        """A frame inside a target that is listened on (a page, or a frame of another site) has loaded a document. It has no target of its own, so of what is sent to the target only `addScriptToEvaluateOnNewDocument`
        puts LISTENER in it: it is asked whether it can be heard. The target's own frame has `_run_listener`."""
        own = self.frames[session]['id'] if session in self.frames else self.target_of.get(session)
        if own is not None and frame != own: self._check_heard(session, frame)

    def _check_heard(self, session, frame):
        """Asks the frame's document whether it can be heard (`_ask_heard`), unless it is being asked or was given up on: it is said on stderr once."""
        context = self._contexts_of(session).get(frame)
        if context is None or (session, context) in self.checking: return
        self.checking.add((session, context))
        self._ask_heard(session, context, LISTEN_TRIES)

    def _ask_heard(self, session, context, tries):
        """Asks a document whether it can be heard, cures what it says is wrong, and asks again. It can be heard where an answer came through `__ae`: the browser says of the binding call before it answers the
        question. After `tries` cures it is said on stderr. Nothing waits for any of this. A frame or page that has gone, or a document that has been replaced, answers with an error and is let be: the load of the
        document after it is asked in its turn."""
        self.asked += 1
        number = self.asked

        def answered(message):
            heard = number in self.heard_answers
            self.heard_answers.discard(number)
            state = (message.get('result') or {}).get('result', {}).get('value') or 'unlistened'
            if state == 'asked': state = 'unbound'      # the frame made the call, and it did not come here: what it calls is not the browser's binding
            if 'error' in message or heard: return self.checking.discard((session, context))
            if tries == 0 or state == 'mute':      # `mute`: the frame runs no listener, so there is none to cure; what it does is not heard all the same
                return print(f'a page or frame could not be listened on, and what it does is not heard: {state}', file=sys.stderr)
            try: self._cure(session, context, state)
            except (OSError, ConnectionError): return      # the browser has gone
            self._ask_heard(session, context, tries - 1)

        try: self._evaluate_in(session, context, f'window.__aeHear && window.__aeHear({number})', answered)
        except (OSError, ConnectionError): pass

    def _cure(self, session, context, state):
        """Gives a document that is not heard what its `state` says it lacks, and has it listen and tell its state again (LISTENER `__aeCure`)."""
        if state == 'unbound':      # taken away and added again: to add a binding the session already has puts nothing back in a document that has lost it
            self._send('Runtime.removeBinding', {'name': '__ae'}, session); self._send('Runtime.addBinding', {'name': '__ae'}, session)
        if state == 'unlistened': self._evaluate_in(session, context, LISTENER)
        self._evaluate_in(session, context, 'window.__aeCure && window.__aeCure()')

    def _evaluate_in(self, session, context, expression, then=None):
        self._post('Runtime.evaluate', {'expression': expression, 'contextId': context, 'returnByValue': True}, session, then=then)

    def _note_focus(self, page_session, frame_session, event):
        """Which frame has the focus, for the page's next tree: the one a `focusin` was told from, until the page tells one of its own elements (the `iframe` element that holds a frame is the frame's, not the page's)."""
        if event.get('e') != 'focusin' or event.get('tag') == 'iframe': return
        if frame_session: self.focus_frame[page_session] = frame_session
        else: self.focus_frame.pop(page_session, None)

    def _read_frame(self, page_session, page_tree, cost):
        """`page_tree`, with the tree of the frame that holds the focus under the frame's element; `page_tree` as it was where no frame has the focus, the frame cannot be read, or the page has no element for it (a frame that
        is not read does not stop the page's tree)."""
        import axtree
        holder = self.focus_frame.get(page_session)
        info = self.frames.get(holder)
        if not info: return page_tree
        try:
            raw = axtree.fetch(lambda commands: self.call_many(commands, holder))
            tree = axtree.Converter().convert(raw)
            owner = self.call_many([('DOM.getFrameOwner', {'frameId': info['id']})], page_session)[0]['backendNodeId']
        except (RuntimeError, TimeoutError, ConnectionError, OSError, ValueError, KeyError, IndexError, TypeError): return page_tree
        spliced = frame_tree.splice(page_tree, tree, owner, info['number'])
        if spliced is None: return page_tree
        cost['frameNodes'] = len(tree['nodes'])
        return spliced

    def stop(self):
        self.stopped = True
        with self.wake: self.wake.notify()
        self.ending = self.page_readers.close() if self.page_readers else None
        if self.ws: self.ws.close()

    def join(self):
        """Waits for what `stop` began: the reader processes ending."""
        if self.ending: self.ending.join()


class Resolution:
    """Tells on one `focusin` after asking the browser which element it was, as the event arrives and without holding up the tree: the DOM node (`DOM.describeNode`; the number the accessibility tree holds as
    `backendDOMNodeId`), and the role and name the browser computed for it (`Accessibility.getPartialAXTree`). Matching by these is exact where the page script's guess at a name is not (a name that CSS or a hidden span adds
    to is not in the element's own text). Two round trips, asked before the tree is read again so that the read does not hold them up, and three more for the nearest list or menu (its subtree, its place in the tree and its DOM) (`focusTree`, A11-663), asked at once with the others. A page that is closed first, an element that is gone, a browser that does not answer
    (a page stopped in an alert, a socket that dropped) leave the event as the page sent it. Every answer is handled on the thread that reads the socket; the timers are the only others.

    The browser is given WAIT seconds, and longer while it is busy with the page: a read of the page's tree holds the page's main thread, on which the question is answered. While a read is in flight or wanted when WAIT
    ends, the move goes on waiting, until WAIT after the reads have ended and LIMIT seconds from the question at most. A move whose element has been named waits for nothing more once WAIT is over."""
    WAIT = 1.5
    LIMIT = 20      # seconds, as long as any call to the browser is given (devtools.py `call_many`)

    def __init__(self, cdp, session, event, entry):
        self.cdp, self.session, self.event, self.entry = cdp, session, event, entry
        self.frame = cdp.frames.get(session); self.context = None; self.held = None; self.root = None; self.identified = False; self.expected = {'node', 'ax'}; self.answers = {}; self.failure = None; self.told = False; self.lock = threading.Lock(); self.began = time.monotonic(); self.answered_at = {}
        self.page = self.frame['page'] if self.frame else session      # whose tree reads hold the question up: a frame's tree is read with its page's
        self.timer = None; self.waited_for_a_read = False

    def start(self, context):
        self.context = context; self.began = time.monotonic()
        with self.lock: self.wait_for(self.WAIT)
        with self.cdp.wake: self.event['readInFlight'] = self.session in self.cdp.serving      # whether this page's tree was being read as the question was asked: a read holds the page's main thread
        expression = f'window.__aeFocused && window.__aeFocused.get({self.event["seq"]})'      # the element the listener kept (LISTENER)
        where = {'contextId': context} if context is not None else {}
        self.ask('Runtime.evaluate', {'expression': expression, **where}, self.on_element)
        if not self.frame: self.ask('Runtime.evaluate', {'expression': focus_tree.menu_root_expression(self.event['seq']), **where}, self.on_root)      # answered after the element's, in the order sent. A frame's elements are of another process, and its list or menu is not in the page's focus tree

    def wait_for(self, seconds):
        """Has `wait_over` called in `seconds`. Called with the lock held."""
        self.timer = threading.Timer(seconds, self.wait_over); self.timer.daemon = True; self.timer.start()

    def wait_over(self):
        """A wait has ended: the move is told as one the browser did not answer in time, unless the page's reads have held the question up (the class) and it is waited for still."""
        with self.lock:
            if self.told: return
            more = self.seconds_more()
            if more > 0: return self.wait_for(more)
        self.tell('timeout')

    def seconds_more(self):
        """How many seconds more the move is waited for, none or fewer where it is over. Called with the lock held."""
        now = time.monotonic(); left = self.began + self.LIMIT - now
        if self.identified: return 0      # the element is named: all that could still come is its focus tree, which is too late (`add_focus_tree`)
        with self.cdp.wake: busy = self.page in self.cdp.serving or self.page in self.cdp.wanted; ended = self.cdp.read_ended.get(self.page)
        if busy:
            self.waited_for_a_read = True
            return min(self.WAIT, left)
        if not self.waited_for_a_read or ended is None: return 0
        return min(ended + self.WAIT - now, left)

    def ask(self, method, params, then, optional=False):
        try: self.cdp._post(method, params, self.session, then)
        except (OSError, ConnectionError, AttributeError):
            if not optional: self.tell('failed')      # a question for the focus tree that cannot be sent leaves the tree out, and is no failure of the resolution

    def stamp(self, stage):
        """Notes when a stage answered, in milliseconds from `start()`: `resolveMs` of the event says which answers came before it was told. Called with the lock held."""
        if not self.told and stage not in self.answered_at: self.answered_at[stage] = round((time.monotonic() - self.began) * 1000, 1)

    def on_element(self, message):
        with self.lock: self.stamp('element')
        self.held = ((message.get('result') or {}).get('result') or {}).get('objectId')
        if not self.held: return self.tell(self.ended_without(message, 'no-element'))
        self.ask('DOM.describeNode', {'objectId': self.held}, lambda reply: self.on_answer('node', reply))
        self.ask('Accessibility.getPartialAXTree', {'objectId': self.held, 'fetchRelatives': False}, lambda reply: self.on_answer('ax', reply))

    def on_root(self, message):
        """The nearest list or menu above the element: its AX subtree, the nodes above it and its DOM are asked at once, and the event is told when they are answered too. The browser answers in the order it was asked, so this answer is in before the element's
        own: an event that has been told by the time it comes, or whose root the browser could not give, goes without a focus tree and is told as it was."""
        with self.lock:
            self.stamp('root')
            if self.told or 'error' in message:
                released = ((message.get('result') or {}).get('result') or {}).get('objectId')
                if released: self.cdp._send('Runtime.releaseObject', {'objectId': released}, self.session)
                return
            self.root = ((message.get('result') or {}).get('result') or {}).get('objectId')
            if self.root: self.expected |= {'subtree', 'relatives', 'described'}
        if self.root:
            self.ask('Accessibility.queryAXTree', {'objectId': self.root}, lambda reply: self.on_answer('subtree', reply), optional=True)
            self.ask('Accessibility.getPartialAXTree', {'objectId': self.root, 'fetchRelatives': True}, lambda reply: self.on_answer('relatives', reply), optional=True)      # the nodes above the root, up to the document
            self.ask('DOM.describeNode', {'objectId': self.root, 'depth': -1}, lambda reply: self.on_answer('described', reply), optional=True)

    @staticmethod
    def ended_without(message, otherwise):
        """How a resolution ended whose answer held no element: `closed` where the page was closed or the browser went, `failed` for any other error of the command, else `otherwise`."""
        error = (message.get('error') or {}).get('message')
        if error is None: return otherwise
        return 'closed' if error in (PAGE_CLOSED, BROWSER_GONE) else 'failed'

    def on_answer(self, name, reply):
        """An answer that comes after the event was told changes nothing of it (it has been handed on, and what the predictor and the recording saw would depend on timing); it still lets the browser's objects go."""
        try:
            with self.lock:
                self.answers[name] = reply.get('result'); self.stamp(name)
                if 'error' in reply and name in ('node', 'ax'): self.failure = self.failure or self.ended_without(reply, 'failed')      # a failed question for the focus tree leaves it out and is no failure of the resolution
                named = {'node', 'ax'} <= self.answers.keys() and not self.identified
                if named: self.identified = True
                late = time.monotonic() - self.began > self.WAIT
            if named:
                self.let_go_of_element()      # first: a browser that has gone leaves the event as the page sent it, and `closed`
                with self.lock:
                    if not self.told: self.event.update(self.said_by_browser())      # the element is named as soon as the browser has said so: where the focus tree is not answered in time, the move is told with the node and not as the page sent it
                if late: self.tell(self.failure or self.how_it_ended())      # named after WAIT: its focus tree would not be added
            if not self.expected <= self.answers.keys(): return
            if self.root: self.cdp._send('Runtime.releaseObject', {'objectId': self.root}, self.session)
            with self.lock:
                if not self.told: self.add_focus_tree()
        except OSError: self.failure = self.failure or 'closed'      # the browser has gone, and its answers with it (`_abandon_replies`)
        finally:
            if self.expected <= self.answers.keys(): self.tell(self.failure or self.how_it_ended())

    def said_by_browser(self):
        """What the answers so far say of the element (`what_is`); an answer of a shape it does not read says nothing, and the event is told as it was."""
        try: return self.of_frame(self.what_is(self.answers.get('node'), self.answers.get('ax')))
        except (KeyError, IndexError, TypeError, AttributeError, ValueError): return {}

    def of_frame(self, said):
        """What was said of an element of a frame, with its DOM node as the page's spliced tree holds it (frame_tree.py `namespaced`)."""
        if self.frame and said.get('backendNodeId') is not None: return {**said, 'backendNodeId': frame_tree.namespaced(said['backendNodeId'], self.frame['number'])}
        return said

    def let_go_of_element(self):
        """The browser's object for the element is released, and the page is not kept holding it."""
        self.cdp._send('Runtime.releaseObject', {'objectId': self.held}, self.session)
        self.cdp._send('Runtime.evaluate', {'expression': f'window.__aeFocused && window.__aeFocused.delete({self.event["seq"]})', **({'contextId': self.context} if self.context is not None else {})}, self.session)

    def add_focus_tree(self):
        """The part of the browser's tree that holds the element, on the event as `focusTree`: only for an element the browser has in its tree, and where every answer it needs came within WAIT and no command failed (`focus_tree.capture`). Later it may show a menu that has closed since."""
        if time.monotonic() - self.began > self.WAIT: return
        if self.failure or 'axIgnored' in self.event or self.event.get('backendNodeId') is None or 'subtree' not in self.answers: return
        try: found = focus_tree.capture(self.event['backendNodeId'], self.answers['relatives'], self.answers['subtree'], self.answers['described'])
        except (KeyError, IndexError, TypeError, ValueError) as error:      # an answer of a shape the converter does not read: the focus tree is an addition, and the event is told without it
            self.event['focusTreeError'] = type(error).__name__; return
        if found: self.event['focusTree'] = found

    def how_it_ended(self):
        """`node` where the browser named the element's DOM node, `ignored` where it is out of the accessibility tree, else `failed`: it answered, and named no node."""
        if 'axIgnored' in self.event: return 'ignored'
        return 'node' if self.event.get('backendNodeId') is not None else 'failed'

    def tell(self, how='failed'):
        """Told on, once, with how the resolution ended (`resolution` of the event; the predictor's `lost` record says it): `node`, `ignored`, `timeout` (no answer in the time the class gives), `no-element` (the listener no longer held the element), `failed` (a command failed), `closed` (the page or the browser went first)."""
        with self.lock:
            if self.told: return
            self.told = True      # from here on no answer writes to the event
            if how == 'timeout' and self.event.get('backendNodeId') is None and 'node' in self.answers: self.event.update(self.said_by_browser())      # the timer: the browser named the element and has not yet said its role and name, and the node alone matches it exactly
            self.event['resolution'] = self.how_it_ended() if self.event.get('backendNodeId') is not None else how      # a node the browser named is a `node`, whatever else failed
            self.event['resolveMs'] = dict(self.answered_at)
        if self.timer: self.timer.cancel()
        self.cdp._release(self.entry)
        if self.event.get('backendNodeId') is not None and not self.frame:      # the reader reads the nodes the focus has been on again (the page's reader: not those of a frame)
            with self.cdp.wake: self.cdp.visited.setdefault(self.session, set()).add(self.event['backendNodeId'])
        self.cdp._want(self.session, 'focusin')      # and now the tree is read

    @staticmethod
    def what_is(node, ax):
        """What the browser said of an element: `{backendNodeId, axName, axRole}`, and `axDescription` and `axDescriptionFrom` where it describes the element, with what it could not say left out. For an element it leaves out of the accessibility tree there is no name or role, and its
        answer is `{backendNodeId, axIgnored}`: the names of its reasons, in its order. It is asked some milliseconds after the focus, so that is how the element is by then, and not how it was when it was focused."""
        import axtree
        backend = ((node or {}).get('node') or {}).get('backendNodeId')
        if backend is None: return {}
        of_element = [n for n in (ax or {}).get('nodes') or [] if n.get('backendDOMNodeId') == backend]
        if not of_element: return {'backendNodeId': backend}
        own = next((n for n in of_element if not n.get('ignored')), None)
        if own is None: return {'backendNodeId': backend, 'axIgnored': [reason['name'] for reason in of_element[0].get('ignoredReasons') or []]}
        said = {'backendNodeId': backend, 'axName': own['name'].get('value', '') if isinstance(own.get('name'), dict) else '', 'axRole': axtree.role_of(own)}
        description = own['description'].get('value') if isinstance(own.get('description'), dict) else None
        if not description: return said
        listed = node['node'].get('attributes') or []      # name, value, name, value
        return {**said, 'axDescription': description, 'axDescriptionFrom': axtree.description_from(dict(zip(listed[::2], listed[1::2])))}
