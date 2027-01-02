"""A11-1210: with `--mask-typed` nothing typed into a page is in what the engine sends, records or prints.

Where typed text, or a hash of it, can be in what the browser's side tells, and what stands there instead (`typed_mask.py`):
  a `keydown`                  `key` is `*` and `code` is gone; `at.title`, `url` and `pageUrl` lose what repeats it
  a `focusin`                  `names` and `pictured`: a field's own text is among them (a `textarea`'s and an editing host's `textContent`); `focusTree.nodes`, as a tree's node
  `at-focus`, `reading`        `control.value` (`noteField`), `control.names` (`text`), `control.description`, `next.names`
  `live`, `alert`, `observe`   their words (`text`, `dialogs`, `errors`, `shared`)
  `typed`                      `value`, what a field holds, a password field's too: it stays in the mask. `unread`: a field that cannot be read
  a tree's node                `value`, and below a field `name`, `value` and `description`; `wordStarts`, `wordEnds`, `sentenceStarts` and `lineStartOffsets`, which are made of them
  a tree                       `title`, `url`, `topLinks`, `hiddenLineBreaks`
  a failed read, `verify`       an address; the nodes that differ, which are left out
The digest of the fields' values (`formsOf`) stays in the reader's process. The first part needs no browser; the second a Chromium (`AE_CHROME` names another) and NVDA's source in `$EMU_DOWNLOADS`."""
import gzip, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time, unittest, urllib.request

import typed_mask
from frame_listening import FrameListening
from page_script import LISTENER, MASKING_LISTENER
from test_a11_1209_scoped import CHROMIUM, Browser, Site, PAGES
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
B = typed_mask.BULLET


def key(char, **more): return {'e': 'keydown', 'page': 0, 'key': char, 'code': 'KeyA', 'at': {'editable': True}, **more}


def node(ix, role, children=(), **more):
    return {'ix': ix, 'uid': ix, 'backendId': ix, 'role': role, 'state': {}, 'value': '', 'wordStarts': [], 'wordEnds': [], 'sentenceStarts': [], 'lineStartOffsets': [], **({'childrenIx': list(children)} if children else {}), **more}


def tree(value, said='Nothing yet', t=10):
    return {'page': 0, 't': t, 'url': 'http://a/', 'title': 'Form', 'nodes': [
        node(0, 'rootWebArea', (1, 3), name='Form'), node(1, 'textField', (2,), htmlTag='input', inputType='text', name='Token', value=value), node(2, 'staticText', name=value), node(3, 'staticText', name=said)]}


def places(value, pieces, path=''):
    """The paths of the strings of a row that hold one of `pieces`. A name that holds one itself is not written."""
    if isinstance(value, str):
        if any(piece in value.lower() for piece in pieces): yield path
    elif isinstance(value, dict):
        for name, held in value.items():
            shown = '<name>' if any(piece in name.lower() for piece in pieces) else name
            yield from places(held, pieces, f'{path}.{shown}' if path else shown)
    elif isinstance(value, list):
        for ix, held in enumerate(value): yield from places(held, pieces, f'{path}[{ix}]')


def row_of(line):
    """What a line is, by the engine's own words: a recording's row or a message that was sent; nothing for a line of text."""
    try: row = json.loads(line)
    except ValueError: return '', None
    if not isinstance(row, dict): return '', None
    body = next((row[name] for name in ('body', 'rec') if isinstance(row.get(name), dict)), row)
    said = [f'{name}={value}' for name, value in (('k', row.get('k') or body.get('kind') or row.get('type')), ('e', body.get('e')), ('why', body.get('why'))) if value]
    return ' '.join(said), row


def finds(where, text, secrets):
    """Where five characters in a row of one of `secrets` ({its name: it}) stand in `text`: one entry for a secret and a line, which names the row and never the text."""
    out = []
    for number, line in enumerate(text.splitlines(), 1):
        for name, secret in secrets.items():
            pieces = [secret[i:i + 5].lower() for i in range(len(secret) - 4)]
            if not any(piece in line.lower() for piece in pieces): continue
            said, row = row_of(line)
            at = ', '.join(places(row, pieces)) if row is not None else ''
            out.append(' '.join(filter(None, (f'{where} row {number}', said, f'at {at}' if at else '', f'holds {name}'))))
    return out


class WhereASecretStands(unittest.TestCase):
    def test_the_row_is_named_and_the_text_is_not(self):
        rows = [{'k': 'page', 'body': {'e': 'live', 'text': 'nothing'}}, {'k': 'snap', 'body': {'why': ['mutation'], 'nodes': [{}, {'name': 'Echo HUNTER2'}]}}, {'type': 'record', 'rec': {'kind': 'speech', 'text': 'unter'}}]
        found = finds('recorded', '\n'.join([*map(json.dumps, rows), 'a line said hunter2']), {'EDITED': 'hunter2', 'DROPPED': 'Lc4093rDyM'})
        self.assertEqual(found, ["recorded row 2 k=snap why=['mutation'] at body.nodes[1].name holds EDITED", 'recorded row 3 k=speech at rec.text holds EDITED', 'recorded row 4 holds EDITED'])


class TheKeys(unittest.TestCase):
    def masked(self, event): return typed_mask.TypedMask().incoming('page', event, 1)[0][1]

    def test_a_character_is_a_star_and_says_no_code(self):
        for event in (key('a'), key('a', shift=True), key('\u20ac', ctrl=True, alt=True), key('\u00e5', alt=True), key(' '), key('7', at={'editable': False})):
            told = self.masked(event)
            self.assertEqual((told['key'], 'code' in told), ('*', False), event)

    def test_a_named_key_a_shortcut_and_a_space_outside_a_field_are_kept(self):
        for event in (key('Tab'), key('v', ctrl=True), key('c', meta=True), key(' ', at={'editable': False})):
            self.assertEqual(self.masked(event), event)


class WhatRepeats(unittest.TestCase):
    def test_a_word_that_holds_what_was_typed_is_bullets(self):
        mask = typed_mask.TypedMask()
        for char in 'hunter2': mask.incoming('page', key(char), 1)
        self.assertEqual(mask.hidden({'text': 'You typed (Hunter2), hunters stay'}), {'text': f'You typed {B * 10} hunters stay'})

    def test_a_shorter_run_of_it_hides_nothing_once_it_has_gone_on(self):
        mask = typed_mask.TypedMask()
        for char in 'passw0rd': mask.incoming('page', key(char), 1)
        self.assertEqual(mask.hidden({'text': 'Password'}), {'text': 'Password'})

    def test_three_characters_are_too_few_to_hide_by(self):
        mask = typed_mask.TypedMask()
        for char in 'abc': mask.incoming('page', key(char), 1)
        self.assertEqual(mask.hidden({'text': 'abc'}), {'text': 'abc'})

    def test_a_focus_move_and_a_key_that_types_nothing_end_a_run_and_shift_does_not(self):
        mask = typed_mask.TypedMask()
        for event in (*map(key, 'user'), {'e': 'focusin', 'page': 0}, *map(key, 'ab'), key('Shift'), *map(key, 'cd'), key('Enter'), *map(key, 'next')): mask.incoming('page', event, 1)
        self.assertEqual(mask.secrets.texts, {'user', 'abcd', 'next'})

    def test_the_engine_s_own_words_are_not_the_page_s(self):
        mask = typed_mask.TypedMask()
        for char in 'search': mask.incoming('page', key(char), 1)
        self.assertEqual(mask.hidden({'role': 'searchBox', 'name': 'Search'}), {'role': 'searchBox', 'name': B * 6})

    def test_in_an_address_the_part_that_holds_it_alone_is_hidden_as_it_is_written(self):
        mask = typed_mask.TypedMask()
        for char in 'a b&c': mask.incoming('page', key(char, at={'editable': True}), 1)
        self.assertEqual(mask.hidden({'url': 'http://a/find?q=a+b%26c&page=2'}), {'url': f'http://a/find?q={B * 7}&page=2'})


class TheTrees(unittest.TestCase):
    def test_a_field_s_value_and_the_text_below_it_are_bullets_and_nothing_is_changed_in_place(self):
        mask, given = typed_mask.TypedMask(), tree('two words')
        [(_, told, _)] = mask.incoming('snap', given, 1)
        field, text, other = told['nodes'][1:]
        self.assertEqual((field['name'], field['value'], text['name'], other['name']), ('Token', B * 9, B * 9, 'Nothing yet'))
        self.assertEqual((field['wordStarts'], text['wordStarts']), (list(range(9)), list(range(9))))
        self.assertEqual(given, tree('two words'))
        self.assertIs(other, given['nodes'][3])

    def test_a_node_that_did_not_change_is_the_same_object_in_the_next_tree(self):
        mask, given = typed_mask.TypedMask(), tree('token-1234')
        [(_, first, _)] = mask.incoming('snap', given, 1)
        [(_, second, _)] = mask.incoming('snap', {**given, 'nodes': list(given['nodes'])}, 2)
        self.assertEqual([a is b for a, b in zip(first['nodes'], second['nodes'])], [True] * 4)

    def test_a_placeholder_under_an_empty_input_is_the_page_s_own(self):
        given = tree('')
        given['nodes'][2]['name'] = 'Your token'
        [(_, told, _)] = typed_mask.TypedMask().incoming('snap', given, 1)
        self.assertEqual(told['nodes'][2]['name'], 'Your token')

    def test_the_part_of_a_tree_that_a_focus_move_carries_is_masked_as_a_tree_is(self):
        part = {'ancestors': [9], 'nodes': [node(0, 'textField', (1,), htmlTag='input', inputType='text', name='Held', value='was-there'), node(1, 'staticText', name='was-there')]}
        [(_, event, _)] = typed_mask.TypedMask().incoming('page', {'e': 'focusin', 'page': 0, 'names': ['Held'], 'focusTree': part}, 1)
        self.assertEqual([(n['name'], n['value']) for n in event['focusTree']['nodes']], [('Held', B * 9), (B * 9, '')])
        self.assertEqual((event['focusTree']['ancestors'], part['nodes'][0]['value']), ([9], 'was-there'))

    def test_a_value_that_is_no_longer_the_first_one_seen_is_hidden_wherever_it_stands(self):
        mask = typed_mask.TypedMask()
        [(_, first, _)] = mask.incoming('snap', tree('', 'pasted-99 was here before'), 1)
        self.assertEqual(first['nodes'][3]['name'], 'pasted-99 was here before')
        [(_, second, _)] = mask.incoming('snap', tree('pasted-99', 'You gave pasted-99'), 2)
        self.assertEqual(second['nodes'][3]['name'], f'You gave {B * 9}')

    def test_what_the_page_says_a_field_holds_is_hidden_and_goes_no_further(self):
        mask = typed_mask.TypedMask()
        for value in ('past', 'pasted-99', 'pasted-9'): self.assertEqual(mask.incoming('page', {'e': 'typed', 'page': 0, 'field': 1, 'value': value}, 1), [])
        self.assertEqual(mask.secrets.texts, {'pasted-99', 'pasted-9'})
        [(_, event, _)] = mask.incoming('page', {'e': 'live', 'page': 0, 'text': 'Got pasted-99'}, 2)
        self.assertEqual(event['text'], f'Got {B * 9}')

    def test_each_line_of_a_wrapped_text_has_its_part_of_what_is_hidden(self):
        mask = typed_mask.TypedMask()
        mask.incoming('page', {'e': 'typed', 'page': 0, 'field': 1, 'value': 'meet me at the station'}, 1)
        given = {'page': 0, 'nodes': [node(0, 'staticText', (1, 2), name='meet me at the station'), node(1, 'inlineTextBox', name='meet me at '), node(2, 'inlineTextBox', name='the station')]}
        [(_, told, _)] = mask.incoming('snap', given, 2)
        self.assertEqual([n['name'] for n in told['nodes'][1:]], [f'{B * 4} {B * 2} {B * 2} ', f'{B * 3} {B * 7}'])

    def test_a_name_cut_short_of_a_long_value_is_bullets(self):
        mask, value = typed_mask.TypedMask(), ' '.join(['word'] * 60)
        mask.incoming('page', {'e': 'typed', 'page': 0, 'field': 1, 'value': value}, 1)
        [(_, event, _)] = mask.incoming('page', {'e': 'focusin', 'page': 0, 'names': [value[:200], 'Notes', 7], 'pictured': value[:200]}, 2)
        self.assertEqual((set(event['names'][0]), event['names'][1:], set(event['pictured'])), ({B}, ['Notes', 7], {B}))

    def test_what_the_path_of_an_address_says_stays_as_it_was_and_its_query_does_not(self):
        mask = typed_mask.TypedMask()
        self.assertEqual(mask.hidden({'url': 'http://a/search'}), {'url': 'http://a/search'})
        mask.incoming('page', {'e': 'typed', 'page': 0, 'field': 1, 'value': 'search'}, 1)
        self.assertEqual(mask.hidden({'url': 'http://a/search?q=search', 'axRole': 'searchBox', 'trigger': 'search'}), {'url': f'http://a/search?q={B * 6}', 'axRole': 'searchBox', 'trigger': 'search'})

    def test_a_text_learned_elsewhere_is_not_lost_as_a_run_goes_on_from_it(self):
        mask = typed_mask.TypedMask()
        for event in (*map(key, 'abcd'), {'e': 'focusin', 'page': 0}, *map(key, 'abcde')): mask.incoming('page', event, 1)
        self.assertEqual(mask.secrets.texts, {'abcd', 'abcde'})

    def test_a_key_that_types_more_than_one_character_and_a_key_of_an_input_method_tell_nothing(self):
        for name, told in (('\u0644\u0627', '*'), ('Process', 'Process'), ('Dead', 'Dead')):
            [(_, event, _)] = typed_mask.TypedMask().incoming('page', key(name), 1)
            self.assertEqual((event['key'], 'code' in event), (told, False), name)

    def test_the_differences_verify_found_are_left_out(self):
        [(_, body, _)] = typed_mask.TypedMask().incoming('verify', {'t': 1, 'ok': False, 'diff': ['value: abc'], 'ax': ['abc']}, 1)
        self.assertEqual(body, {'t': 1, 'ok': False})


class Stderr(unittest.TestCase):
    def test_of_an_exception_its_place_and_its_type_are_printed_and_no_message(self):
        probe = '\n'.join(['import subprocess, sys', 'sys.path.insert(0, sys.argv[1])', 'import typed_mask', 'typed_mask.quiet_stderr()', 'print("said-aloud", file=sys.stderr, flush=True)',
                           'subprocess.run([sys.executable, "-c", "raise ValueError(\'first said-aloud\\\\nsecond said-aloud\')"])', 'raise KeyError("said-aloud")'])
        out = subprocess.run([sys.executable, '-I', '-c', probe, str(HERE)], capture_output=True, text=True, timeout=60)
        self.assertNotIn('said-aloud', out.stderr)
        self.assertIn('Traceback (most recent call last):\n', out.stderr)
        self.assertIn('ValueError\n', out.stderr)
        self.assertIn('KeyError\n', out.stderr)      # the one that ended the process


# ------------------------------------------------------------------------------------------------ in a real browser

# Each secret, and the characters that come of it: no five of them in a row may be found
TYPED = {'password': 'Xq7-Vw2zKp9', 'plain': 'tk_9Zq8f3kQwX', 'area': 'Jm4471zGqV', 'editable': 'Bd9926qXnH', 'shown': 'Wf551kVzRt', 'framed': 'Ny73gHxQb2', 'echoed': 'Pz6604cLdM'}
PASTED, BEFORE = 'Gk880vXjQ3', 'Rd3120mWqZ'
EDITED, DROPPED = 'hunter2', 'Lc4093rDyM'      # typed as `hunr2`, then `te` in its middle; and pasted into a password field
CLOSED = 'Vq7734kTsW'      # typed into a field in a closed shadow root, which the page script cannot read

PAGES['/typed.html'] = f"""<!doctype html><html lang="en"><title>Sign in</title><main><h1>Sign in</h1>
<label>Pass word <input type="password" id="password"></label>
<label>Access token <input id="plain"></label>
<label>Notes <textarea id="area"></textarea></label>
<div id="editable" role="textbox" aria-label="Message" contenteditable="true" tabindex="0"></div>
<label>Turned <input type="password" id="shown" oninput="this.type='text'"></label>
<label id="echo-label" for="echoed">Code</label> <input id="echoed" oninput="say.textContent = 'You typed ' + this.value; document.querySelector('#echo-label').textContent = 'Code ' + this.value">
<div aria-live="polite" id="say"></div>
<label>Held <input id="before" value="{BEFORE}"></label>
<label>Pasted <input id="paste" oninput="heard.textContent = 'Got ' + this.value"></label>
<div aria-live="assertive" id="heard"></div>
<label>Edited <input type="password" id="edited" oninput="shout.textContent = 'Echo ' + this.value"></label><div aria-live="polite" id="shout"></div>
<label>Dropped <input type="password" id="dropped" oninput="also.textContent = 'Also ' + this.value"></label><div aria-live="polite" id="also"></div>
<x-field id="closed"></x-field><script>document.querySelector('#closed').attachShadow({{mode: 'closed', delegatesFocus: true}}).innerHTML = '<input aria-label="Shut">'</script>
<iframe title="Inner" src="/typed-frame.html"></iframe></main>"""
PAGES['/same.html'] = '<!doctype html><html lang="en"><title>Shop</title><main><h1>Shop</h1><a href="/other">Offers</a> <button>Buy now</button><label>Search <input></label><h2>More</h2><p>Nothing here is typed.</p><a href="/last">Help</a></main>'
PAGES['/typed-frame.html'] = '<!doctype html><html lang="en"><title>Inner</title><label>Framed <input id="framed"></label>'


class TheListener(unittest.TestCase):
    def test_without_the_option_a_page_is_given_the_listener_to_the_byte_and_with_it_the_typed_text_too(self):
        cdp = FrameListening()
        self.assertEqual(cdp.listener, LISTENER)
        for added in ("'typed'", 'onInput', 'typedFields'): self.assertNotIn(added, LISTENER)
        cdp.follow = True
        self.assertEqual(cdp.listener, f'window.__aeFollowsNvda = true;\n{LISTENER}')
        cdp.follow, cdp.mask_typed = False, True
        self.assertEqual(cdp.listener, MASKING_LISTENER)
        self.assertIn("on('input', onInput, true);", MASKING_LISTENER)


@unittest.skipUnless(CHROMIUM and HAVE, "needs a Chromium, and the emulator's virtualenv and NVDA's source (setup.sh)")
class WhatIsSaidWithNothingTyped(unittest.TestCase):
    def said(self, *options):
        site = Site(); self.addCleanup(site.server_close); self.addCleanup(site.shutdown)
        browser = Browser(); self.addCleanup(browser.close)
        engine = subprocess.Popen([str(PYTHON), '-I', str(HERE / 'main.py'), '--cdp', str(browser.port), *options], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        guard = threading.Timer(180, engine.kill); guard.start()
        self.addCleanup(guard.cancel); self.addCleanup(engine.kill); self.addCleanup(engine.stdout.close); self.addCleanup(engine.stdin.close)
        out = []
        reader = threading.Thread(target=lambda: out.extend(engine.stdout), daemon=True); reader.start()
        browser.wait(lambda: out, 'the engine to be ready', 120)
        target, session = browser.open(site.url('/same.html'))
        browser.send('Target.activateTarget', {'targetId': target})
        browser.wait(lambda: any(b'"speech"' in line for line in out), 'the page to be read', 120)
        for _ in range(4): browser.key(session); time.sleep(1)
        engine.stdin.write(b'{"cmd": "drain", "id": 1}\n{"cmd": "quit"}\n'); engine.stdin.flush()
        engine.wait(90); reader.join(30)
        records = [json.loads(line).get('rec', {}) for line in out]
        return [record['text'] for record in records if record.get('kind') == 'speech']

    def test_it_is_the_same_with_the_option_and_without(self):
        plain = self.said()
        self.assertTrue(any('Buy now' in text for text in plain), plain)
        self.assertEqual(self.said('--mask-typed'), plain)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AnEngineWithNoBrowser(unittest.TestCase):
    def engine(self, *args, **env):
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0)); port = free.getsockname()[1]
        engine = subprocess.Popen([str(PYTHON), '-I', str(HERE / 'main.py'), '--port', str(port), *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), **env})
        guard = threading.Timer(90, engine.kill); guard.start()
        self.addCleanup(guard.cancel); self.addCleanup(engine.kill); self.addCleanup(engine.stderr.close); self.addCleanup(engine.stdout.close); self.addCleanup(engine.stdin.close)
        self.assertIn(b'ready', engine.stdout.readline())
        return engine, port

    def test_what_the_mask_cannot_take_is_left_out_and_the_engine_goes_on(self):
        engine, port = self.engine('--mask-typed')
        urllib.request.urlopen(f'http://127.0.0.1:{port}/page', json.dumps({'e': 'typed', 'page': 0, 'field': {}, 'value': 'Zz81-secret'}).encode(), timeout=30).close()
        engine.stdin.write(b'{"cmd": "drain", "id": 7}\n'); engine.stdin.flush()
        sent = []
        while not sent or '"drained"' not in sent[-1]:
            sent.append(engine.stdout.readline().decode())
            self.assertTrue(sent[-1], sent)
        self.assertIn('TypeError', ''.join(sent))
        self.assertNotIn('Zz81', ''.join(sent))

    def test_what_was_kept_before_the_text_was_known_is_hidden_as_it_is_sent(self):
        engine, port = self.engine('--mask-typed')
        for event in ({'e': 'keydown', 'page': 0, 't': 1, 'key': 'Tab', 'pageUrl': 'http://a/?q=Zz81secret'}, {'e': 'typed', 'page': 0, 'field': 1, 'value': 'Zz81secret'}):
            urllib.request.urlopen(f'http://127.0.0.1:{port}/page', json.dumps(event).encode(), timeout=30).close()
        engine.stdin.write(b'{"cmd": "drain", "id": 7}\n'); engine.stdin.flush()
        sent = ['']
        while '"drained"' not in sent[-1]:
            sent.append(engine.stdout.readline().decode())
            self.assertTrue(sent[-1], sent)
        self.assertIn(f'http://a/?q={B * 10}'.encode('unicode_escape').decode(), sent[-1])
        self.assertNotIn('Zz81', ''.join(sent))

    def test_the_command_that_ends_it_is_still_noted(self):
        with tempfile.TemporaryDirectory() as folder:
            dump = pathlib.Path(folder, 'dump')
            engine, _ = self.engine(AE_DUMP=str(dump))
            engine.stdin.write(b'{"cmd": "quit"}\n'); engine.stdin.flush()
            engine.wait(60)
            self.assertIn('"cmd": "quit"', dump.read_text())


@unittest.skipUnless(CHROMIUM and HAVE, "needs a Chromium, and the emulator's virtualenv and NVDA's source (setup.sh)")
class AMaskedReading(unittest.TestCase):
    """One reading of a page on which each secret is typed into its field, then a paste; read once for all the cases."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory(); cls.addClassCleanup(folder.cleanup)
        recording, dump = pathlib.Path(folder.name, 'run.jsonl.gz'), pathlib.Path(folder.name, 'dump')
        site = Site(); cls.addClassCleanup(site.server_close); cls.addClassCleanup(site.shutdown)
        browser = Browser(); cls.addClassCleanup(browser.close)
        engine = subprocess.Popen([str(PYTHON), '-I', str(HERE / 'main.py'), '--cdp', str(browser.port), '--mask-typed', '--verify'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'AE_RECORD': str(recording), 'AE_DUMP': str(dump)})
        guard = threading.Timer(240, engine.kill); guard.start(); cls.addClassCleanup(guard.cancel); cls.addClassCleanup(engine.kill)
        out, err = [], []
        readers = [threading.Thread(target=lambda: out.extend(engine.stdout), daemon=True), threading.Thread(target=lambda: err.append(engine.stderr.read()), daemon=True)]
        for reader in readers: reader.start()
        browser.wait(lambda: out, 'the engine to be ready', 120)
        target, session = browser.open(site.url('/typed.html'))
        browser.send('Target.activateTarget', {'targetId': target})
        def heard(word): return any(word in line.decode() for line in out)
        browser.wait(lambda: heard('"speech"'), 'the page to be read', 120)

        def press(char, modifiers=0, into=session):
            for kind in ('keyDown', 'keyUp'): browser.send('Input.dispatchKeyEvent', {'type': kind, 'key': char, 'modifiers': modifiers, **({'text': char} if kind == 'keyDown' else {})}, into)

        def reach(ident):
            for _ in range(20):
                browser.key(session); time.sleep(0.4)
                if browser.value(session, 'document.activeElement.tagName === "IFRAME" ? document.activeElement.contentDocument.activeElement.id : document.activeElement.id') == ident: return
            raise AssertionError(f'Tab did not reach {ident}')

        for ident in ('password', 'plain', 'area', 'editable', 'shown', 'echoed', 'before', 'paste', 'edited', 'dropped', 'closed', 'framed'):
            reach(ident)
            for char in TYPED.get(ident, ''): press(char); time.sleep(0.03)
            if ident == 'plain': press('\u20ac', modifiers=3)
            if ident == 'paste': browser.send('Input.insertText', {'text': PASTED}, session)
            if ident == 'dropped': browser.send('Input.insertText', {'text': DROPPED}, session)
            if ident == 'edited':
                for char in 'hunr2': press(char)
                for _ in 'r2': browser.key(session, 'ArrowLeft', 'ArrowLeft', 37)
                for char in 'te': press(char)
            if ident == 'closed':
                for char in CLOSED: press(char); time.sleep(0.03)
            time.sleep(1)
        cls.values = browser.value(session, '[...document.querySelectorAll("input, textarea")].map(e => e.value).concat(document.querySelector("#editable").textContent, document.querySelector("iframe").contentDocument.querySelector("input").value)')
        engine.stdin.write(b'{"cmd": "drain", "id": 1}\n{"cmd": "quit"}\n'); engine.stdin.flush()
        engine.wait(90)
        for reader in readers: reader.join(30)
        cls.sent, cls.printed = b''.join(out).decode(), b''.join(err).decode()
        cls.recorded = gzip.decompress(recording.read_bytes()).decode()
        cls.records = [message['rec'] for message in map(json.loads, out) if message['type'] == 'record']
        cls.rows = [json.loads(line) for line in cls.recorded.splitlines()]
        cls.dumped = dump.exists()

    SECRETS = {**{f'TYPED[{name!r}]': secret for name, secret in TYPED.items()}, 'PASTED': PASTED, 'BEFORE': BEFORE, 'EDITED': EDITED, 'DROPPED': DROPPED}

    def test_the_page_took_every_secret(self):
        self.assertEqual([name for name, secret in self.SECRETS.items() if not any(secret in value for value in self.values)], [])

    def test_no_secret_is_in_what_is_sent_recorded_or_printed(self):
        for where, text in (('sent', self.sent), ('recorded', self.recorded), ('printed', self.printed)):
            self.assertEqual(finds(where, text, {**self.SECRETS, 'CLOSED': CLOSED}), [])
            self.assertFalse('\u20ac' in text.replace('\\u20ac', '\u20ac'), f'{where} holds the AltGr character')

    def test_every_character_typed_is_a_star_with_no_code(self):
        keys = [row['body'] for row in self.rows if row['k'] == 'page' and row['body']['e'] == 'keydown']
        self.assertEqual({k['key'] for k in keys if len(k['key']) == 1}, {'*'})
        self.assertEqual(sum(k['key'] == '*' for k in keys), sum(map(len, TYPED.values())) + len(EDITED) + len(CLOSED) + 1)      # and the AltGr character
        self.assertEqual([k for k in keys if k['key'] == '*' and 'code' in k], [])

    def test_a_field_is_told_by_its_name_with_its_value_as_bullets_and_a_key_echoes_as_in_a_protected_field(self):
        spoken = [r['text'] for r in self.records if r['kind'] == 'speech']
        self.assertTrue(any('Access token' in text for text in spoken), spoken)
        self.assertTrue(any('Held' in text and ('bullet' in text or B in text) for text in spoken), spoken)
        self.assertIn('star', spoken)

    def test_the_field_the_page_script_cannot_read_is_said_in_what_is_sent_and_recorded(self):
        for text in (self.sent, self.recorded): self.assertIn(typed_mask.UNREAD, text)

    def test_the_files_written_before_the_mask_are_not_written(self):
        self.assertFalse(self.dumped)


if __name__ == '__main__': unittest.main()
