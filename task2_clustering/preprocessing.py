"""
Text preprocessing used by Task 2.

The same preprocessing function is used for:

1. Training documents
2. New documents submitted by the user

This guarantees that training and prediction use
the same text representation.
"""

import re
import nltk

from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer


_NLTK_READY = False


def _ensure_nltk_data():
    """
    Download required NLTK resources if they
    are not already available.
    """

    global _NLTK_READY

    if _NLTK_READY:
        return

    resources = [
        ("punkt", "tokenizers/punkt"),
        ("stopwords", "corpora/stopwords"),
        ("wordnet", "corpora/wordnet"),
        ("omw-1.4", "corpora/omw-1.4"),
    ]

    for package, path in resources:

        try:
            nltk.data.find(path)

        except LookupError:
            nltk.download(
                package,
                quiet=True,
            )

    _NLTK_READY = True


# Make sure NLTK data is available
_ensure_nltk_data()


# Lemmatizer
lemmatizer = WordNetLemmatizer()


# Stop words
try:

    STOPWORDS = set(
        stopwords.words("english")
    )

except LookupError:

    STOPWORDS = set()


# Only alphabetic words
TOKEN_PATTERN = re.compile(
    r"[a-zA-Z]+"
)


def clean_text(text):
    """
    Basic cleaning before preprocessing.
    """

    if not text:
        return ""

    # Remove HTML tags
    text = re.sub(
        r"<[^>]+>",
        " ",
        text,
    )

    # Remove URLs
    text = re.sub(
        r"http\S+",
        " ",
        text,
    )

    # Remove repeated whitespace
    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def preprocess(text):
    """
    Preprocess document text.

    Steps:

    1. Clean text
    2. Convert to lowercase
    3. Tokenize
    4. Remove stop words
    5. Remove very short words
    6. Lemmatize
    7. Join tokens
    """

    text = clean_text(text)

    text = text.lower()

    tokens = TOKEN_PATTERN.findall(text)

    filtered_tokens = []

    for token in tokens:

        if token in STOPWORDS:
            continue

        if len(token) <= 2:
            continue

        lemma = lemmatizer.lemmatize(token)

        filtered_tokens.append(lemma)

    return " ".join(filtered_tokens)


if __name__ == "__main__":

    example = """
    The government announced new economic
    policies to reduce inflation.
    """

    print("Original:")
    print(example)

    print("\nProcessed:")
    print(preprocess(example))