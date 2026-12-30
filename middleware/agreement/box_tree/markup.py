"""The stand-in's buffer (emu/standin.py `Buffer`, `Control`, `TextField`) of a markup of NVDA's own buffer, as `VBuf_getTextInRange` gives it (nvdaHelper/vbufBase/storage.cpp
`generateAttributesForMarkupOpeningTag`). No NVDA.

A control's ID is Chromium's unique ID, which is below zero; `standin` and `objlayer` take an ID below zero for none, so every ID here is its negation. The document's handle is the box's window: it is the stand-in's."""
import re, xml.parsers.expat

import standin

HANDLE = 0x1000      # emu/objlayer.py `HWND`: the window every object of the stand-in is in, and so the document handle NVDA looks a field up by
COMPUTED = ('_startOfNode', '_endOfNode', '_offsetFromStartOfNode', '_offsetFromEndOfNode', '_childcount', '_childcontrolcount', '_indexInParent', '_parentChildCount', 'isBlock', 'isHidden',
            'controlIdentifier_docHandle', 'controlIdentifier_ID')
HEADER_CELLS = ('table-columnheadercells', 'table-rowheadercells')


def own_id(unique_id): return abs(int(unique_id))


def _rewritten(key, value):
    if key == 'ia2TextWindowHandle': return str(HANDLE)
    if key in ('ia2TextUniqueID', 'table-id'): return str(own_id(value))
    if key in HEADER_CELLS: return ''.join(f'{HANDLE},{own_id(i)};' for i in re.findall(r'-?\d+,(-?\d+);', value))
    return value


def _joined(text):
    """A surrogate pair that travelled as two `unich` elements is one character again."""
    return text.encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'surrogatepass')


class _Reading:
    def __init__(self): self.buffer = standin.Buffer(); self.open = []; self.text = None; self.attrs = None

    def start(self, name, attrs):
        if name == 'unich': self.text.append(chr(int(attrs['value']))); return
        own = {key: _rewritten(key, value) for key, value in attrs.items() if key not in COMPUTED}
        if name == 'text': self.text, self.attrs = [], (attrs, own); return
        field = standin.Control(HANDLE, own_id(attrs['controlIdentifier_ID']), is_block=attrs['isBlock'] == '1')
        self.buffer.by_id[field.id] = field; self.buffer.by_key[field.key] = field
        self._add(field, attrs, own)

    def end(self, name):
        if name == 'text':
            self._add(standin.TextField(_joined(''.join(self.text))), *self.attrs); self.open.pop(); self.text = None
        elif name == 'control': self.open.pop()

    def characters(self, data):
        if self.text is not None: self.text.append(data)

    def _add(self, field, attrs, own):
        field.is_hidden = attrs['isHidden'] == '1'; field.is_block = attrs['isBlock'] == '1'; field.attrs = own
        if self.open: field.parent = self.open[-1]; self.open[-1].kids.append(field)
        else: self.buffer.root = field
        self.open.append(field)


def parse(markup):
    """The `standin.Buffer` of the whole buffer's markup; an empty markup is an empty buffer."""
    reading = _Reading()
    if not markup: return reading.buffer
    parser = xml.parsers.expat.ParserCreate()      # no namespaces: NVDA's attribute names hold `::`
    parser.buffer_text = True
    parser.StartElementHandler, parser.EndElementHandler, parser.CharacterDataHandler = reading.start, reading.end, reading.characters
    parser.Parse(markup, True)
    return reading.buffer


def code_point_offset(text, wide_offset):
    """The offset in characters of `wide_offset`, which NVDA counts in UTF-16 units."""
    units = 0
    for offset, char in enumerate(text):
        if units >= wide_offset: return offset
        units += 2 if char > '\uffff' else 1
    return len(text)
