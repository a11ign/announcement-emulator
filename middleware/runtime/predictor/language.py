"""The predictor (predictor.py): the language NVDA last said. The sweeper's process reads it too, so it imports nothing of the predictor's."""
import sys


def start_from_language(language=None):
    """Makes `language` the one NVDA last said: it says a language where the words' own differs from it (speech/languageHandling.py `getSpeechSequenceWithLangs`), and nothing of NVDA's puts it back between two pages.
    None is NVDA's own language, which the fleet's boxes start a page from. Nothing where NVDA is not loaded, as in a test that stands in for it."""
    speech = sys.modules.get('speech.speech')
    if speech is None: return
    if language is None:
        import languageHandler
        from speech.languageHandling import getLangToReport
        language = getLangToReport(languageHandler.getLanguage())
    speech._speechState.lastReportedLanguage = language


def last_said_language():
    speech = sys.modules.get('speech.speech')
    return None if speech is None else speech._speechState.lastReportedLanguage
