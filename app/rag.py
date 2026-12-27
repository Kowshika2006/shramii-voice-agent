"""RAG over a short FAQ + price list.

Simple local retrieval (no API key needed): each FAQ section is a
"document". We score documents by word overlap with the question
(a tiny TF-IDF-style keyword score). If the best score is too low,
we honestly say we don't know and hand over to a human -
we NEVER invent a price.

In production this same interface would use embeddings + a vector
store (LangChain retriever); the calling code would not change.
"""
import math
import os
import re
from collections import Counter

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
STOP = {"the", "a", "an", "is", "are", "do", "does", "how", "what", "much",
        "will", "i", "my", "me", "to", "of", "for", "in", "on", "it", "can",
        "you", "there", "your", "please", "tell"}


def _load_docs():
    docs = []
    for fname in ("faq.md", "price_list.md"):
        text = open(os.path.join(DATA_DIR, fname), encoding="utf-8").read()
        for section in text.split("\n## ")[1:]:
            title, _, body = section.partition("\n")
            docs.append({"title": title.strip(), "body": body.strip(),
                         "source": fname})
    return docs


DOCS = _load_docs()


def _words(text):
    return [w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP]


# IDF: rare words (e.g. "warranty") count more than common words ("charge")
_df = Counter()
for d in DOCS:
    _df.update(set(_words(d["title"] + " " + d["body"])))
IDF = {w: math.log((len(DOCS) + 1) / (c + 1)) + 1 for w, c in _df.items()}


def retrieve(question: str, threshold: float = 3.5):
    """Return (answer, found). found=False means: unknown -> human."""
    q = set(_words(question))
    best, best_score = None, 0.0
    for d in DOCS:
        doc_words = set(_words(d["title"] + " " + d["body"]))
        # Title match counts double - the title is the question itself
        title_words = set(_words(d["title"]))
        score = sum(IDF.get(w, 1) for w in q & doc_words)
        score += sum(IDF.get(w, 1) for w in q & title_words)
        if score > best_score:
            best, best_score = d, score
    if best is None or best_score < threshold:
        return None, False
    return best["body"], True
