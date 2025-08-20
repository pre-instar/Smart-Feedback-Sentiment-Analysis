import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

# Ensure lexicon is present (downloads once into NLTK data dir)
def _ensure_vader():
    try:
        nltk.data.find('sentiment/vader_lexicon.zip')
    except LookupError:
        nltk.download('vader_lexicon')

_ensure_vader()
_vader = SentimentIntensityAnalyzer()

def score(text: str):
    """
    Returns (pos, neu, neg, compound, label)
    Label rules: compound >= 0.05 -> positive; <= -0.05 -> negative; else neutral
    """
    if text is None:
        text = ""
    s = _vader.polarity_scores(text)
    compound = s['compound']
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return s['pos'], s['neu'], s['neg'], compound, label
