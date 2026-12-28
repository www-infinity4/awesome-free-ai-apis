"""One line per turn. The topic and the last two calculations stay in this session."""
import re
from pathlib import Path
import unicodedata

from english_math import compare_results, math_answer
from local_index import Index
from parts import describe, shape
from recall import BadInput, SENSITIVE, result

HELP = """Ask in English or type a calculation.
  Is 5 + 3 the same as 5 * 3?
  Why?
  What is the Primary Indexxer?
  /parts like       show overlapping groups
  /match ik         search the session vocabulary
  /shape 5*3        treat a number pattern as an Awaken shape
  /inspect like     show the original five Indexxer layers
  /status           show which local files are present
  /reset            clear this session
  /exit             finish"""


class Chat:
    def __init__(self, lab=None):
        self.lab = lab if lab is not None else Path.home() / "omni-index-lab"
        self.index = Index(self.lab)
        self.last = None
        self.pair = []
        self.topic = ""

    def turn(self, text, inspect=False):
        if (not isinstance(text, str) or len(text) > 1024 or
                any(unicodedata.category(c).startswith("C") for c in text)):
            return result("invalid_input", "Please use one short line at a time.")
        q = " ".join(text.split())
        if not q:
            return result("clarify", "What would you like to know?")
        if SENSITIVE.search(q) and not re.fullmatch(r"[0-9 ()*/+÷×−=?.-]+", q):
            return result("invalid_input", "Leave private credentials out of the question.")
        command, _, arg = q.partition(" ")
        command = command.casefold()
        if command == "/reset":
            self.__init__(self.lab)
            return result("reset", "Session cleared.")
        if command == "/help":
            return result("help", HELP)
        if command == "/status":
            names = ["unified_index", "atomic_memory", "relevance", "laboratory",
                     "meta", "containment", "watcher", "awaken_index"]
            present = [n for n in names if (self.lab / (n + ".db")).is_file()]
            return result("status", "Local files present: " + (", ".join(present) or "none") +
                          ". Arithmetic, /parts and the built-in vocabulary work offline.")
        if command == "/parts":
            if 0 < len(arg) <= 40 and arg.isalnum() and len(self.index.pieces.words) < 4500:
                self.index.pieces.add(arg)
            return result("parts", describe(arg))
        if command == "/match":
            return result("matches", self.index.matches(arg))
        if command == "/inspect" and not arg:
            return result("help", "Try /inspect followed by a word.")
        # An explicit command requests the pattern. Bare numeric stars multiply.
        if command == "/shape" or ("*" in q and not any(c.isdigit() for c in q) and shape(q)):
            pattern = shape(arg if command == "/shape" else q)
            if not pattern:
                return result("clarify", "Try /shape th*i*s or /shape 2*1*1.")
            rows = self.index.rows("awaken_index.db",
                "SELECT literal FROM representations WHERE structured=? ORDER BY literal LIMIT 10",
                (pattern.replace("*", ","),))
            words = [w for w, in rows if isinstance(w, str) and len(w) <= 60 and shape(w) == pattern
                     and not SENSITIVE.search(w)]
            return result("shape", pattern + ("\n" + ", ".join(words) if words else ""))
        if q.startswith("/") and command != "/inspect":
            return result("help", "Unknown command. Use /help for examples.")
        if re.fullmatch(r"(?:are they (?:the )?same|are those equal|are they equal|"
                        r"how are they different|why are they different|compare them|"
                        r"what(?: is|['’]s) the difference)\??", q, re.I):
            if self.last and self.last.status == "comparison":
                return result("comparison", self.last.reply)
            if len(self.pair) < 2:
                return result("clarify", "Which two calculations would you like me to compare?")
            self.last = compare_results(*self.pair)
        else:
            self.last = math_answer(q, self.last)
            if self.last and self.last.status == "computed" and self.last.equation:
                self.pair = self.pair[-1:] + [self.last]
            elif not self.last or self.last.status != "explanation":
                self.pair.clear()
        if self.last is not None:
            self.topic = ""
            return result(self.last.status, self.last.reply)
        if inspect or command == "/inspect":
            import omni_inspect
            omni_inspect.investigate(arg if command == "/inspect" else q)
            return result("inspection", "")
        if q.casefold().strip("!?.") in ("hi", "hello", "hello bubbles", "hi bubbles", "bubbles"):
            return result("greeting", "I’m here. Ask me a question or give me a calculation.")
        try:
            item = self.index.answer(q, self.topic)
        except BadInput:
            return result("invalid_input", "Try a shorter question with a named topic.")
        self.topic = item["topic"]
        return item
