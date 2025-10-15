import regex as re
from typing import Iterable, List


# Fallback for Python's `re` without Unicode properties: use a simpler regex
_SIMPLE_WORD_RE = re.compile(r"[A-Za-z0-9_'-]+")

_DEFAULT_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "he",
    "in",
    "is",
    "it",
    "its",
    "of",
    "on",
    "that",
    "the",
    "to",
    "was",
    "were",
    "will",
    "with",
}


def _word_regex():
    try:
        # test if \p{L} is supported (not in stdlib re, but kept for portability)
        return re.compile(r"[\p{L}\p{N}]+", flags=re.UNICODE)
    except re.error:
        import re as stdre
        return stdre.compile(r"[A-Za-z0-9_]+")

_RE = _word_regex()


def tokenize(text: str, stopwords: Iterable[str] = _DEFAULT_STOPWORDS) -> List[str]:
    """Tokenize text into lowercase terms, removing basic stopwords.

    - Lowercases
    - Splits on non-word boundaries
    - Filters out a small stopword set
    """
    text = text.lower()
    terms = _RE.findall(text)
    if not terms:
        # fallback split if regex returns nothing (edge cases)
        terms = re.split(r"[^a-z0-9_'-]+", text)
    return [t for t in terms if t and t not in stopwords]
