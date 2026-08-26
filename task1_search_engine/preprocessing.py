"""
Text pre-processing shared by both the crawler (indexing side) and the search
engine (query side), so that documents and queries are normalised the same way.

Pipeline: lower-case -> strip punctuation/non-alphanumerics -> tokenise ->
remove stop-words -> stem (Porter stemmer).
"""
import re
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

_NLTK_READY = False


def _ensure_nltk_data():
    global _NLTK_READY
    if _NLTK_READY:
        return
    for pkg, path in [("punkt", "tokenizers/punkt"), ("punkt_tab", "tokenizers/punkt_tab"),
                       ("stopwords", "corpora/stopwords")]:
        try:
            nltk.data.find(path)
        except LookupError:
            nltk.download(pkg, quiet=True)
    _NLTK_READY = True


_ensure_nltk_data()
_stemmer = PorterStemmer()
try:
    _STOPWORDS = set(stopwords.words("english"))
except LookupError:
    _STOPWORDS = set()

_TOKEN_RE = re.compile(r"[a-zA-Z]+")


def clean_text(text: str) -> str:
    """Basic cleaning: lower-case, strip HTML leftovers/extra whitespace."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)  # strip stray HTML tags
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize_and_stem(text: str):
    """Full pipeline -> list of stemmed, stop-word-free tokens."""
    text = clean_text(text).lower()
    tokens = _TOKEN_RE.findall(text)
    tokens = [t for t in tokens if t not in _STOPWORDS and len(t) > 1]
    stemmed = [_stemmer.stem(t) for t in tokens]
    return stemmed


def preprocess_for_index(text: str) -> str:
    """Returns a space-joined string of processed tokens, ready for TF-IDF."""
    return " ".join(tokenize_and_stem(text))
