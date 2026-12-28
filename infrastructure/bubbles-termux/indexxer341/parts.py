"""Positional character postings. Disjoint runs never form a shared piece."""
from collections import defaultdict
from dataclasses import dataclass
import re

RUN = re.compile(r"[^\W\d_]+|\d+|[^\s]", re.UNICODE)


@dataclass(frozen=True)
class Hit:
    word: str
    offset: int


def groups(text):
    """Retain literal text, zero-based character offsets and complete tokens."""
    for token in RUN.finditer(text):
        s = token.group()
        for width in range(1, min(5, len(s)) + 1):
            for i in range(len(s) - width + 1):
                yield s[i:i + width], token.start() + i
        if len(s) > 5:
            yield s, token.start()


class Pieces:
    """In-memory inverted index. Track every occurrence, including repeats."""
    def __init__(self):
        self.words = set()
        self.postings = defaultdict(list)

    def add(self, word):
        if word in self.words:
            return
        self.words.add(word)
        for piece, offset in groups(word):
            self.postings[piece.casefold()].append(Hit(word, offset))

    def find(self, piece):
        return self.postings.get(piece.casefold(), ())

    def suggest(self, word):
        # A suggestion can never supply evidence or change the question.
        if len(word) < 4 or not word.isalpha():
            return []
        query = set(p.casefold() for p, _ in groups(word) if len(p) in (2, 3))
        candidates = defaultdict(set)
        for key in query:
            for hit in self.find(key):
                if hit.word.isalpha() and abs(len(hit.word) - len(word)) <= 2:
                    candidates[hit.word].add(key)
        scores = []
        for term, common in candidates.items():
            if term.casefold() == word.casefold():
                continue
            target = set(p.casefold() for p, _ in groups(term) if len(p) in (2, 3))
            similarity = 2 * len(common) / (len(query) + len(target))
            if similarity >= 0.50 and len(common) >= 2:
                scores.append((-similarity, term))
        return [term for _, term in sorted(scores)[:3]]


def describe(text):
    if not text or len(text) > 40:
        return "Use /parts with 1 to 40 characters."
    sizes = defaultdict(list)
    for piece, _ in groups(text):
        sizes[len(piece)].append(piece)
    return "\n".join(f"{n}  " + " · ".join(sizes[n]) for n in sorted(sizes))


def shape(text):
    if re.fullmatch(r"\d+(?:\*\d+)+", text):
        return text
    if "*" in text and text[0].isalpha() and text[-1].isalpha() and all(
            c.isalpha() or c == "*" for c in text):
        return "*".join(str(len(part)) for part in text.split("*"))
    return None
