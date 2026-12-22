"""MVP tokenizer. Does not claim to perform morphological analysis."""
import re
import unicodedata
from collections import Counter

WORD_RE = re.compile(r"[^\W_]+(?:['’ʻ‘`´ʼ][^\W_]+)*", re.UNICODE)
SENTENCE_RE = re.compile(r"[^.!?\n]+(?:[.!?]+|$)", re.UNICODE)
APOSTROPHES = str.maketrans({"’": "'", "ʻ": "'", "‘": "'", "`": "'", "´": "'", "ʼ": "'", "\u02bc": "'"})

def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).translate(APOSTROPHES).casefold()

def segment(text: str):
    for match in SENTENCE_RE.finditer(text):
        chunk = match.group(0)
        leading = len(chunk) - len(chunk.lstrip())
        body = chunk.strip()
        if body:
            yield body, match.start() + leading

def tokenize(text: str):
    for match in WORD_RE.finditer(text):
        yield {"text": match.group(), "normalized": normalize(match.group()), "start": match.start(), "end": match.end()}

def word_frequencies(texts):
    return Counter(t["normalized"] for text in texts for t in tokenize(text))
