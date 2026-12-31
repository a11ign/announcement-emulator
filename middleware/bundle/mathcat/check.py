#!/usr/bin/env python3
"""python3 middleware/bundle/mathcat/check.py <assets> <version>

Proves that the MathCAT in <assets> speaks (A11-1169): the library loads, is the crate version pins.env names, and with the rules beside it says one half as ClearSpeak does and brailles it.
build.sh runs it with the lean bundle's own Python on what it is about to archive, so no platform's bundle is made with a MathCAT that does not.
"""
import sys

HALF = '<math><mfrac><mn>1</mn><mn>2</mn></mfrac></math>'
# NVDA's braille code for English when its setting is Auto (mathPres/MathCAT/preferences.py, getAutoBrailleCode); MathCAT opens its own default, Nemeth, at start
NVDA_BRAILLE_CODE = 'UEB'


def check(libmathcat, assets, version):
    """What is wrong with the library and its rules, or None."""
    if libmathcat.GetVersion() != version: return f'MathCAT {libmathcat.GetVersion()}, and pins.env names {version}'
    libmathcat.SetRulesDir(f'{assets}/Rules')      # the first call after GetVersion, as NVDA's provider makes it
    for name, value in (('TTS', 'None'), ('Language', 'en'), ('SpeechStyle', 'ClearSpeak')): libmathcat.SetPreference(name, value)
    libmathcat.SetMathML(HALF)
    spoken = ' '.join(libmathcat.GetSpokenText().split())
    if spoken != '1 half': return f'one half is said as {spoken!r}'
    libmathcat.SetPreference('BrailleCode', NVDA_BRAILLE_CODE)
    if not libmathcat.GetBraille(''): return 'one half has no braille'
    return None


def main(argv):
    assets, version = argv[1], argv[2]
    sys.path.insert(0, assets)
    import libmathcat_py
    wrong = check(libmathcat_py, assets, version)
    if wrong: print(f'MathCAT in {assets}: {wrong}', file=sys.stderr)
    return 1 if wrong else 0


if __name__ == '__main__': sys.exit(main(sys.argv))
