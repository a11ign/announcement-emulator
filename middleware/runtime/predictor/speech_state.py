"""The predictor (predictor.py): what NVDA remembers of what it last said, so as not to say it again, or to say that it changed. Nothing of NVDA's puts it back between two pages.
The sweeper's process reads it too, so it imports nothing of the predictor's."""
import sys

# `speech.speech._speechState`: the language (speech/languageHandling.py `getSpeechSequenceWithLangs`), the list level and the table cell (speech/speech.py `getPropertiesSpeech`)
REMEMBERED = ('lastReportedLanguage', 'oldTreeLevel', 'oldTableID', 'oldRowNumber', 'oldRowSpan', 'oldColumnNumber', 'oldColumnSpan')


def of_a_new_page():
    """What the fleet's boxes start a page from: NVDA's own language, and level 1, so that a first list item of level 1 says its level last, as theirs do on 18506, 18514 and 18662."""
    import languageHandler
    from speech.languageHandling import getLangToReport
    return {**dict.fromkeys(REMEMBERED), 'lastReportedLanguage': getLangToReport(languageHandler.getLanguage()), 'oldTreeLevel': 1}


def start_from(remembered=None):
    """Makes `remembered` what NVDA goes on from; None is what a new page starts from. Nothing where NVDA is not loaded, as in a test that stands in for it."""
    speech = sys.modules.get('speech.speech')
    if speech is None: return
    for name, value in (of_a_new_page() if remembered is None else remembered).items(): setattr(speech._speechState, name, value)


def remembered_now():
    speech = sys.modules.get('speech.speech')
    return None if speech is None else {name: getattr(speech._speechState, name) for name in REMEMBERED}
