"""NVDA's own math provider, MathCAT, started where NVDA run from source would start it (A11-1169): `mathPres.initialize()` (core.py), with NVDA's provider unmodified over the library and the rules of
include/nvda-mathcat/assets (middleware/bundle/mathcat/install.sh). What differs from NVDA on Windows is stood in here (`start` adds the fleet's voice language, and goes on without a formula where the system's C library is too old for the library):

* the speech style is looked for with a Windows path (`localization.getSpeechStyleFromDirectory` globs `...\\*_Rules.yaml`): without this NVDA finds no style and says "1 over 2" where it says "1 half";
* the speech rate is divided by (`convertSSMLTextForNVDA`), and the test suite's synthesizer says 0, after which nothing of a formula is said;
* the library raises OSError for MathML it cannot read, and NVDA's `log.exception` reads `winerror` from an OSError, which only Windows has: the run would end at the first such formula.
"""
import glob, os, sys, types

LIBRARY = 'libmathcat_py.so'
RATE = 50      # the middle of NVDA's scale of 0 to 100
FLEET_VOICE_LANGUAGE = 'en_US'      # the voice the fleet's NVDA speaks with (OneCore), as `synth.language` gives it


def synthesizer(base):
    """The synthesizer class `base` with a speech rate."""
    class Synthesizer(base):
        def _get_rate(self): return RATE
    return Synthesizer


class Errors:
    """The library with the errors NVDA meets on a formula as errors that its own handling can log."""
    def __init__(self, library): self.library = library

    def __getattr__(self, name):
        function = getattr(self.library, name)
        def call(*args):
            try: return function(*args)
            except BaseException as error:      # a panic of the library (PyO3) is not an Exception, and would end the run past NVDA's handling of a formula
                if not (isinstance(error, OSError) or type(error).__name__ == 'PanicException'): raise
                raise RuntimeError(str(error)) from None
        return call


def start():
    """Make MathCAT NVDA's math provider. NVDA itself would only log that it is not available, and every formula would then be said as nothing: here the start fails."""
    from NVDAState import ReadPaths
    assets = ReadPaths.mathCATDir
    missing = [name for name in (LIBRARY, 'Rules') if not os.path.exists(os.path.join(assets, name))]
    if missing: raise RuntimeError(f'no MathCAT in {assets} ({", ".join(missing)} missing): run setup.sh, which puts it there (middleware/bundle/mathcat/install.sh)')
    if assets not in sys.path: sys.path.append(assets)      # NVDA's own start adds the folder of libmathcat_py
    import gui
    gui.blockAction.when = lambda *context: lambda script: script      # MathCAT imports `globalCommands`, whose scripts are declared under it: with `gui` stood in, every start would print NVDA's warning of a script that is not one
    try: from mathPres.MathCAT import MathCAT, localization
    except ImportError as error:      # any other failure is a broken layout, and ends the start with its own words
        if 'GLIBC_' not in str(error): raise
        print(f'foresay: formulas are not said: NVDA\'s math provider needs a newer C library than this system has (glibc 2.34): {error}', file=sys.stderr, flush=True)
        return
    localization.glob = types.SimpleNamespace(glob=lambda pattern: glob.glob(pattern.replace('\\', os.sep)))
    MathCAT.libmathcat = Errors(MathCAT.libmathcat)
    if os.environ.get('EMU_FLEET_VOICES'):      # as the fleet is read (emu/driver.py): its voice is `en-US` and MathCAT's language `en`, so a formula is marked as a change of language (`convertSSMLTextForNVDA`): in a German part it is said as "English"
        from mathPres.MathCAT import speech as ssml
        ssml.getCurrentLanguage = lambda: FLEET_VOICE_LANGUAGE
    import mathPres
    mathPres.initialize()
    if mathPres.speechProvider is None: raise RuntimeError(f'NVDA could not start MathCAT from {assets}: run setup.sh again')
