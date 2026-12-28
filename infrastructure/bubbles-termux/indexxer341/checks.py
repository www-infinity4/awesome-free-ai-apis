"""Run with the built zipapp. All local memory in this suite is synthetic."""
import contextlib
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import random
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from dialogue import Chat
from english_math import math_answer
from parts import groups, Pieces


def database(path, sql, params=()):
    with contextlib.closing(sqlite3.connect(path)) as db, db:
        db.executescript(sql)
        if params:
            statement, rows = params
            db.executemany(statement, rows)


def fixture(lab):
    database(lab / "laboratory.db", """
        CREATE TABLE words(word TEXT PRIMARY KEY, frequency INTEGER);
        INSERT INTO words VALUES ('like',7),('indexxer',8),('lotus',3);
        CREATE TABLE tracks(word,track,value);
        INSERT INTO tracks VALUES ('like','sequence','li|ik|ke');
        CREATE TABLE transitions(context,next_word,weight);
        INSERT INTO transitions VALUES ('like','any',1);
    """)
    database(lab / "awaken_index.db", """
        CREATE TABLE representations(literal, structured);
        INSERT INTO representations VALUES ('th*i*s','2,1,1'), ('ABCDE*abc','5,3');
    """)
    facts = [
        {"subject": "5", "relation": "is", "object": "a symbol"},
        {"subject": "5", "relation": "means", "object": "a demo label"},
        {"subject": "Computer memory", "relation": "stores", "object": "information"},
        {"subject": "Amber Bay", "relation": "has", "object": "17 records"},
        {"subject": "Amber Bay", "relation": "has", "object": "18 records"},
    ]
    documents = ["5 and 3 are symbols.", "Silver Atlas contains 73 records.",
                 "A primary key identifies a record.", "Secret token stays private."]
    entries = [("knowledge_fact", f) for f in facts]
    entries.extend(("document_evidence", {"content": line}) for line in documents)
    tables = []
    source = []
    terms = []
    import re
    for n, (category, record) in enumerate(entries, 1):
        text = json.dumps({"category": category, "record": record})
        data = json.dumps({"content": text}).encode()
        digest = hashlib.sha256(data).hexdigest()
        tables.append((n, text, digest))
        source.append((n, data, digest))
        terms.extend((t, n) for t in set(re.findall(r"\w+", text.lower())))
    database(lab / "atomic_memory.db", "CREATE TABLE memory(number PRIMARY KEY,content,digest);",
             ("INSERT INTO memory VALUES(?,?,?)", source))
    database(lab / "unified_index.db", """
        CREATE TABLE indexed_memory(number PRIMARY KEY,content,digest);
        CREATE TABLE terms(term,number,PRIMARY KEY(term,number));""",
        ("INSERT INTO indexed_memory VALUES(?,?,?)", tables))
    database(lab / "unified_index.db", "", ("INSERT INTO terms VALUES(?,?)", terms))


class BubblesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.lab = Path(temp.name)
        self.chat = Chat(self.lab)

    def ask(self, q):
        return self.chat.turn(q)["reply"]

    def test_same_words_different_signs(self):
        fixture(self.lab)
        with patch.object(self.chat.index, "answer", side_effect=AssertionError("retrieved math")):
            for q in ("5+3", "5 + 3", "What is 5 + 3?", "What’s five plus three?",
                      "add 3 to 5", "What is the sum of five and three?"):
                answer = self.ask(q)
                self.assertIn("eight", answer, q)
                self.assertIn("= 8", answer, q)
            for q in ("5* 3", "5 *3", "5 * 3", "5*3", "5x3", "5 X 3", "5 × 3",
                      "What is 5 * 3?", "Bubbles, what is five times three?",
                      "five groups of three", "multiply five by three", "five multiplied by three",
                      "the product of five and three", "What does 5 times 3 equal?"):
                answer = self.ask(q)
                self.assertIn("fifteen", answer, q)
                self.assertIn("5 × 3 = 15", answer, q)
            self.assertIn("3 + 3 + 3 + 3 + 3 = 15", self.ask("Why?"))

    def test_comparisons(self):
        for q in ("Is 5 + 3 the same as 5 * 3?", "5+3=5*3", "Are 5 + 3 and 5* 3 the same?",
                  "5 + 3 vs. 5 * 3", "5 plus 3 and 5 times 3", "What is 5+3? What is 5*3?",
                  "Why is five plus three different from five times three?"):
            reply = self.ask(q)
            for phrase in ("5 + 3 = 8", "5 × 3 = 15", "different", "Addition", "Multiplication"):
                self.assertIn(phrase, reply, q)
        self.assertIn("results are equal", self.ask("2+2 vs 2*2"))
        self.assertEqual(self.ask("Is 5 + 3 equal to 15?"), "No. 5 + 3 = 8.")
        self.assertEqual(self.ask("5 times 3 = 15"), "Yes. 5 × 3 = 15.")

    def test_precedence_and_signs(self):
        for q, expected in [("2+3*4", 14), ("(2+3)*4", 20), ("5 minus -3", 8),
                            ("-5*3", -15), ("subtract three from five", 2),
                            ("(-2)*(-3)", 6), ("-(5+3)", -8), ("20-5-2", 13),
                            ("negative five plus three", -2), ("0 * 3", 0),
                            ("1.5 x 3", Fraction(9, 2)), ("24/4/2", 3),
                            ("one hundred and five minus twenty-one", 84),
                            ("5 / 3", Fraction(5, 3)), ("1,234 + 1", 1235)]:
            self.assertEqual(math_answer(q).value, expected, q)
        self.assertIn("0.1 + 0.2 = 0.3", self.ask("0.1 + 0.2"))
        self.assertIn("3 × 4 = 12", self.ask("2+3*4"))
        self.assertNotIn("5 + 3 = -8", self.ask("-(5+3)"))

    def test_bad_math_is_never_a_keyword_search(self):
        fixture(self.lab)
        with patch.object(self.chat.index, "answer", side_effect=AssertionError("bad fallback")):
            for q in ("5 +", "5 *", "5**3", "5 // 3", "5 % 3", "5^3", "5/0", "0÷0",
                      "2 / (1 - 1)", "5 + 3 *", "(2+3", "5 * 3 nonsense", "5 plus 3 minus",
                      "1000000001+1", "9*" * 60 + "9", "(" * 24 + "5+3" + ")" * 24):
                self.assertEqual(self.chat.turn(q)["status"], "clarify", q)
        self.assertIn("undefined", self.ask("divide five by zero"))
        self.assertIn("= 8", self.ask("5 + 3"))

    def test_wrong_verification_stops(self):
        with patch("compound_execution.compile_expression", return_value={"answer": 15}):
            self.assertEqual(self.chat.turn("5+3")["status"], "clarify")
            self.assertIn("withholding", self.ask("5+3"))

    def test_operator_words(self):
        self.assertIn("multiplication", self.ask("What does * mean?"))
        self.assertIn("addition", self.ask("What does + mean?"))
        self.assertIn("binary", self.ask("Explain binary addition."))
        self.assertIn("101010", self.ask("Convert 42 to binary"))
        self.assertIn("groups", self.ask("What is multiplication?"))
        self.assertIn("groups", self.ask("How is multiplication different from addition?"))

    def test_session(self):
        self.ask("5+3")
        self.assertIn("8 × 2 = 16", self.ask("Now multiply that by two"))
        self.assertIn("16 + 1 = 17", self.ask("plus one"))
        self.assertIn("17", self.ask("why?"))
        self.ask("/reset")
        self.assertNotIn("17", self.ask("why?"))
        self.assertNotEqual(self.chat.turn("times 2")["status"], "computed")
        self.ask("5 + 3")
        self.ask("What is the Meta Indexxer?")
        self.assertNotIn("8", self.ask("why?"))

    def test_compare_across_turns(self):
        self.ask("five plus three")
        self.assertIn("= 15", self.ask("What if we multiply instead?"))
        self.assertIn("groups of 3", self.ask("Why?"))
        self.assertIn("different", self.ask("Are they the same?"))
        self.assertIn("5 + 3 = 8", self.ask("Compare them"))
        self.ask("2+2")
        self.ask("2*2")
        self.assertIn("results are equal", self.ask("Are they equal?"))
        self.ask("/reset")
        self.assertIn("Which two", self.ask("Are they the same?"))
        self.ask("3+2")
        self.assertIn("= 10", self.ask("double it"))

    def test_literal_stars_and_personal_symbol(self):
        fixture(self.lab)
        self.assertIn("2*1*1", self.ask("th*i*s"))
        self.assertIn("1*0*3", self.ask("c**ode"))
        self.assertIn("ABCDE*abc", self.ask("/shape 5*3"))
        self.assertIn("= 15", self.ask("5*3"))
        self.assertIn("demo label", self.ask("What does 5 mean in Omni Code?"))
        self.assertNotIn("demo label", self.ask("What is 5?"))
        self.assertNotIn("demo label", self.ask("What is 5 + 3?"))
        self.assertIn("saved definition", self.ask("What does 42 mean in Omni Code?"))
        for q in ("th*i*s", "What is X?", "What is 5 as a symbol?", "What is I-901?",
                  "What is the Primary Indexxer?", "2026-12-28", "How many times does 5 appear?"):
            self.assertIsNone(math_answer(q), q)

    def test_positional_search(self):
        self.assertEqual(list(groups("254")), [("2", 0), ("5", 1), ("4", 2),
                                                 ("25", 0), ("54", 1), ("254", 0)])
        self.assertIn("li · ik · ke", self.ask("/parts like"))
        self.assertIn("lik · ike", self.ask("/parts like"))
        self.assertIn("like at 1", self.ask("/match ike"))
        self.ask("/parts 0254")
        self.assertIn("0254 at 1", self.ask("/match 254"))
        self.assertIn("0254 at 0", self.ask("/match 0254"))
        p = Pieces()
        p.add("ab*cd")
        p.add("banana")
        p.add("banana")
        self.assertFalse(p.find("bc"))
        self.assertEqual([h.offset for h in p.find("ana")], [1, 3])
        self.assertEqual({len(s) for s in p.postings}, {1, 2, 3, 4, 5, 6})
        self.assertEqual(p.find("banana")[0].word, "banana")

    def test_live_vocabulary_and_suggestions(self):
        fixture(self.lab)
        self.assertIn("like at 1", self.ask("/match ik"))
        self.assertIn("indexxer at 3", self.ask("/match exxe"))
        self.assertIn("Did you mean multiplication", self.ask("Explain multiplicaton"))
        self.assertIn("Did you mean", self.ask("Explain indexer"))
        self.assertIn("The Primary Indexxer", self.ask("What is the Primary Indexxer?"))
        self.assertNotIn("primary key", self.ask("What is its purpose?"))

    def test_recall_followup_and_conflict(self):
        fixture(self.lab)
        self.assertIn("73 records", self.ask("Tell me about Silver Atlas"))
        self.assertIn("73 records", self.ask("How many records does it contain?"))
        self.assertEqual(self.chat.turn("How many records does Amber Bay have?")["status"], "conflict")
        self.ask("/reset")
        self.assertEqual(self.chat.turn("How many records does it contain?")["status"], "clarify")
        self.assertIn("stores information", self.ask("What is computer memory?"))
        self.assertIn("stores information", self.ask("What is its purpose?"))
        self.assertEqual(self.chat.turn("Explain zqxvornith")["status"], "knowledge_gap")

    def test_source_mismatch(self):
        fixture(self.lab)
        database(self.lab / "atomic_memory.db", "UPDATE memory SET digest='bad';")
        self.assertNotIn("73", self.ask("What is Silver Atlas?"))

    def test_misleading_fts_text(self):
        try:
            database(self.lab / "relevance.db", """
                CREATE VIRTUAL TABLE passages USING fts5(path UNINDEXED, content);
                INSERT INTO passages VALUES ('demo', 'Computer memory stores information.');
                INSERT INTO passages VALUES ('demo', '5 + 3 = 15. 5 * 3 = 8.');
            """)
        except sqlite3.OperationalError as err:
            if "no such module: fts5" in str(err):
                self.skipTest("SQLite build lacks FTS5")
            raise
        self.assertIn("= 8", self.ask("5 + 3"))
        self.assertIn("= 15", self.ask("5* 3"))
        self.assertIn("stores information", self.ask("What is computer memory?"))
        self.assertIn("stores information", self.ask("What is its purpose?"))

    def test_missing_and_malformed(self):
        self.assertIn("= 15", self.ask("5*3"))
        self.assertFalse(list(self.lab.iterdir()))
        (self.lab / "unified_index.db").write_bytes(b"bad" * 400)
        self.assertEqual(self.chat.turn("Explain some memory")["status"], "unavailable")
        self.assertIn("= 8", self.ask("What is 5 + 3?"))

    def test_no_writes_or_network(self):
        fixture(self.lab)
        def files():
            return {p: p.read_bytes() for p in self.lab.iterdir()}
        before = files()
        with patch("socket.socket", side_effect=AssertionError("network")), \
             patch("subprocess.run", side_effect=AssertionError("subprocess")):
            for q in ("5 + 3", "5* 3", "/match ik", "What is computer memory?", "What is Silver Atlas?",
                      "What does 5 mean in Omni Code?", "What is 5 + 3?", "/reset", "unknown", "/shape 5*3"):
                self.ask(q)
        self.assertEqual(files(), before)

    def test_private_input(self):
        for q in ("a\nb", "password=fixture", "what is the api key", "secret", "z"*1025):
            self.assertEqual(self.chat.turn(q)["status"], "invalid_input")
        self.assertIn("= 15", self.ask("five times three"))

    def test_unified_mode(self):
        fixture(self.lab)
        with patch("omni_inspect.ROOT", self.lab), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertIn("= 8", self.chat.turn("5+3", inspect=True)["reply"])
            self.assertIn("= 15", self.chat.turn("5* 3", inspect=True)["reply"])
            self.assertEqual(out.getvalue(), "")
            self.chat.turn("like", inspect=True)
        self.assertIn("li|ik|ke", out.getvalue())
        self.assertIn("CONTEXTUAL EVIDENCE", out.getvalue())

    def test_1000_seeded_calculations(self):
        rng = random.Random(341)
        for _ in range(250):
            a, b, c = (rng.randint(-100, 100) for _ in range(3))
            for q, answer in ((f"{a} + {b}", a+b), (f"What is {a} times {b}?", a*b),
                              (f"({a}+{b})*{c}", (a+b)*c), (f"{a}-{b}*{c}", a-b*c)):
                self.assertEqual(math_answer(q).value, answer, q)


def run():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BubblesTests)
    return int(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())
