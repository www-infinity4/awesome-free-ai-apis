"""Read the Indexxer databases in place, without importing or starting workers."""
from contextlib import closing
import hashlib
import json
import re
import sqlite3
import time

from parts import Pieces
from recall import SENSITIVE, count_answer, plan, result, select, supports

# Descriptions of the actual worker and unified.py, available even on a fresh phone.
BUILTIN = {
    "primary indexxer": "The Primary Indexxer records each word, its frequency, its character positions and adjacent pairs. It also counts which words follow it.",
    "meta indexxer": "The Meta Indexxer groups words that share a feature, such as length or letter frequencies.",
    "predictive watcher": "The Predictive Watcher checks how often a prediction matches the next word in a test.",
    "containment": "Containment records recurring phrases and how often they appear.",
    "contextual evidence": "Contextual evidence shows passages containing the search terms, along with their sources.",
    "indexxer": "The Indexxer stores words, patterns and links to passages. I check for arithmetic before using those links.",
}
SYMBOL = re.compile(
    r"(?:what does (.+?) (?:mean|represent|stand for)(?: (?:as a symbol|in omni(?: code)?))?|"
    r"(?:what is|explain|describe|tell me about) (?:the )?symbol (.+?)|"
    r"(?:what is|explain|describe|tell me about) (.+?) (?:as a symbol|in omni(?: code)?))", re.I)
MAX_VOCAB = 4096


class Index:
    def __init__(self, lab):
        self.lab = lab
        self.pieces = Pieces()
        self.loaded = False
        self.truncated = False
        self.unavailable = set()
        for word in ("addition subtraction multiplication division operator plus minus times "
                     "divided multiply subtract equal groups sum difference product quotient "
                     "primary meta predictive watcher containment contextual evidence indexxer").split():
            self.pieces.add(word)

    def rows(self, database, sql, args=()):
        path = self.lab / database
        if self.lab.is_symlink() or path.is_symlink() or not path.is_file():
            return []
        try:
            deadline = time.monotonic() + 0.5
            with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro",
                                        uri=True, timeout=0.25)) as db:
                db.execute("PRAGMA query_only=ON")
                db.execute("PRAGMA trusted_schema=OFF")
                db.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
                return db.execute(sql, args).fetchall()
        except (sqlite3.Error, OSError):
            self.unavailable.add(database)
            return []

    def vocabulary(self):
        if self.loaded:
            return self.pieces
        rows = self.rows("laboratory.db",
                         "SELECT word FROM words WHERE length(word) BETWEEN 2 AND 24 "
                         "ORDER BY word LIMIT ?", (MAX_VOCAB + 1,))
        self.truncated = len(rows) > MAX_VOCAB
        for word, in rows[:MAX_VOCAB]:
            if isinstance(word, str) and word.isalnum() and not SENSITIVE.search(word):
                self.pieces.add(word)
        self.loaded = True
        return self.pieces

    def matches(self, piece):
        if not piece.isalnum() or len(piece) > 24:
            return "Use /match with a single letter group or digit sequence."
        index = self.vocabulary()
        hits = index.find(piece)
        rows = [f"{h.word} at {h.offset}" for h in hits[:12]]
        coverage = f"{len(index.words)} distinct terms"
        if self.truncated:
            coverage += " in a limited vocabulary sample"
        if self.unavailable:
            coverage += " with some databases unavailable"
        return (f"{len(hits)} occurrences across {coverage}. Offsets start at zero."
                + ("\n" + ", ".join(rows) if rows else ""))

    def passages(self, topic):
        words = list(dict.fromkeys(re.findall(r"\w+", topic.lower())))
        if not words or len(words) > 16:
            return
        # Keep the original document lines together. A character match alone
        # never supplies a fact and scored word overlap never answers a sum.
        placeholders = ",".join("?" for _ in words)
        rows = self.rows("unified_index.db", f"""
            SELECT m.number,m.content,m.digest FROM indexed_memory m
              JOIN terms t ON t.number=m.number
            WHERE t.term IN ({placeholders}) AND length(m.content)<=65536
            GROUP BY m.number ORDER BY count(*) DESC, m.number LIMIT 40
            """, tuple(words))
        for number, content, digest in rows:
            if not isinstance(content, str):
                continue
            try:
                packet = json.loads(content)
                record = packet["record"]
                kind = packet["category"]
                if not isinstance(record, dict):
                    continue
                if kind == "document_evidence":
                    source = self.rows("atomic_memory.db",
                                       "SELECT content,digest FROM memory "
                                       "WHERE number=? AND length(content)<=1100000", (number,))
                    if not source:
                        continue
                    data, stored = source[0]
                    if (not isinstance(data, bytes) or stored != digest or
                            hashlib.sha256(data).hexdigest() != stored or json.loads(data)["content"] != content):
                        continue
                    yield record["content"]
                elif kind in ("knowledge_fact", "derived_knowledge"):
                    subject, relation, obj = (record[k] for k in ("subject", "relation", "object"))
                    if all(isinstance(value, str) and value for value in (subject, relation, obj)):
                        yield f"{subject} {relation.replace('_', ' ')} {obj}."
            except (ValueError, TypeError, KeyError, RecursionError):
                continue
        query = " AND ".join('"' + w + '"' for w in words)
        for line, in self.rows("relevance.db",
                "SELECT substr(content,1,8192) FROM passages WHERE passages MATCH ? "
                "ORDER BY bm25(passages) LIMIT 12", (query,)):
            yield line

    def answer(self, question, prior=""):
        self.unavailable.clear()
        meaning = SYMBOL.fullmatch(question.strip().rstrip("?.! "))
        if meaning:
            term = next(t for t in meaning.groups() if t)
            literal = re.escape(term)
            rule = re.compile(r"^(?:(?:in omni(?: code)?,? )?(?:the )?(?:symbol )?)" + literal +
                              r"\s+(?:means|represents|stands for|is a symbol for|denotes)\s+\S", re.I)
            hit = select(self.passages(term), rule.match, term)
            return hit or result(reply="I don’t have a saved definition for that symbol.")
        parsed = plan(question, prior)
        if not parsed:
            return result("clarify", "Which subject do you mean?")
        _, topic, unit, intent = parsed
        if not topic:
            return result(reply="Could you name the topic or write the calculation on its own?")
        name = topic.casefold()
        if name in BUILTIN and not unit and intent in (None, "purpose"):
            return result("description", BUILTIN[name], topic=topic)
        passages = self.passages(topic)
        if unit:
            hit = count_answer(passages, topic, unit)
        else:
            hit = select(passages, supports(topic, intent), topic)
        if hit and hit["status"] != "knowledge_gap":
            return hit
        if self.unavailable:
            return result("unavailable", "I couldn’t read part of the local index. Try again after the worker finishes.")
        suggestions = self.vocabulary().suggest(name)
        if suggestions:
            return result("clarify", "Did you mean " + " or ".join(suggestions) + "?")
        return result(reply="I couldn’t find a supporting passage in the available local indexes.")
