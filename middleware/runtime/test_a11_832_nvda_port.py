"""A11-832: what NVDA 2026.3 asks of the stand-ins that 2026.1.1 did not, where a wrong answer is silent. Run through NVDA's source where it is installed; every test but the last one passes on both versions."""
import json, os, pathlib, subprocess, unittest

from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = DOWNLOADS / 'nvda-src' / 'source'

SCRIPT = """import json, sys
sys.path.insert(0, '.')
import predict
predict.boot_nvda()
import driver, speech, speechDictHandler, stubs, textInfos, winBindings.icu
import textInfos.offsets as offsets
from NVDAObjects.IAccessible.chromium import ChromeVBufTextInfo

def raises(error, call):
    try: call()
    except error: return True
    return False

definitions = getattr(speechDictHandler, 'definitions', None)
builtin = definitions.getDictionaryDefinition('builtin').dictionary if definitions else speechDictHandler.dictionaries['builtin']
speech.speakMessage('said last')
print(json.dumps({
    'icu': winBindings.icu.ICU_AVAILABLE, 'icu in the ledger': 'winBindings.icu' in stubs.LEDGER, 'icu makes names up': not raises(AttributeError, lambda: winBindings.icu.ubrk_open),
    'nvda uses icu': getattr(offsets, 'ICU_AVAILABLE', False), 'sentences': raises(NotImplementedError, lambda: offsets.OffsetsTextInfo._getSentenceOffsets(None, 0)),
    'rules': len(builtin), 'broken up': speechDictHandler.processText('fooBar HTTPServer Win32'),
    'last said': getattr(speech.speech, '_lastSpeech', None) and [x for x in speech.speech._lastSpeech[0] if isinstance(x, str)]}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class Booted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_nvda_is_told_that_there_is_no_icu(self):
        self.assertEqual([self.found[k] for k in ('icu', 'icu in the ledger', 'icu makes names up', 'nvda uses icu')], [False] * 4)

    def test_nvda_does_not_make_sentences_up_without_icu(self):
        self.assertTrue(self.found['sentences'])

    def test_the_builtin_dictionary_is_loaded_and_breaks_words_up(self):
        self.assertEqual((self.found['rules'], self.found['broken up']), (3, 'foo Bar HTTP Server Win 32'))

    @unittest.skipUnless((SOURCE / 'winBindings' / 'icu.py').exists(), 'NVDA 2026.1.1 does not keep what it said last')
    def test_nvda_keeps_what_it_said_last(self):
        self.assertEqual(self.found['last said'], ['said last'])


if __name__ == '__main__': unittest.main()
