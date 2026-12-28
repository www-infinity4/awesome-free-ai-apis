"""Recognize complete arithmetic questions before any bag-of-words lookup."""
from dataclasses import dataclass
from fractions import Fraction
import re

SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
VALUES = {s: i for i, s in enumerate(SMALL)}
VALUES.update({s: 10 * i for i, s in enumerate(TENS)})
SIGNS = {"+": "plus", "-": "minus", "*": "times", "/": "divided by"}
OPERATORS = {
    "plus": "+", "added to": "+", "minus": "-", "times": "*",
    "multiplied by": "*", "divided by": "/", "over": "/", "x": "*",
    "negative": "-", "positive": "+",
}
WORDS = re.compile(r"\b(" + "|".join(OPERATORS) + r")\b")
HAS_NUMBER = re.compile(r"\d|\b(?:" + "|".join(VALUES) + r")\b")
PAIR = re.compile(
    r"(?:(?:the )?(sum|product|difference|quotient) (?:of|between)|"
    r"(add|multiply|subtract|divide)) (.+?) (and|by|to|from|with) (.+)")
PREFIX = re.compile(
    r"^(?:(?:hey )?bubbles[, ]+)?(?:please )?(?:(?:can|could|would) you )?"
    r"(?:(?:tell me |show me )?(?:what is|what's|how much is|how much are|"
    r"what are|what does|what do|how much does|how much do|what would|what about|"
    r"calculate|compute|evaluate|solve|work out|explain(?: how)?|compare|"
    r"how do (?:i|you)(?: (?:calculate|compute|solve))?|how to) )?")
NUMBER = re.compile(r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)")
TOKEN = re.compile(NUMBER.pattern + r"|[a-z]+|[()+*/-]|\S")
PURE = re.compile(r"[0-9\s.()+*/^%=−×÷-]+")
GLOSSARY = {
    "addition": "Addition combines quantities. For example, 4 + 2 = 6.",
    "multiplication": "Multiplication can count equal groups. Four groups of 2 give 4 × 2 = 8.",
    "subtraction": "Subtraction finds the difference between two numbers. For example, 4 − 2 = 2.",
    "division": "Division can split a quantity into equal groups. For example, 8 ÷ 2 = 4.",
    "binary addition": "Binary addition uses only 0 and 1. In a column, 1 + 1 gives 10 in binary. Write 0 and carry 1 to the next column.",
    "an operator": "An operator tells me what to do with the numbers. For example, + adds and × multiplies.",
}
LIMIT = 10**18
SHORT = "Please give a shorter calculation with smaller numbers."
BOUNDS = "Use numbers up to one billion with at most nine decimal places."
INVALID = "Please check the calculation. I can use +, −, ×, ÷ and parentheses."


class Problem(ValueError):
    """Fixed, human-readable arithmetic error."""


class Other(Exception):
    """An ordinary question, not a calculation."""


@dataclass(frozen=True)
class Answer:
    reply: str
    why: str
    value: Fraction | None = None
    status: str = "computed"
    equation: str = ""
    operands: tuple = ()


def display(x):
    """Exact finite decimals when short, fractions otherwise."""
    if x.denominator == 1:
        return str(x.numerator)
    for n in range(1, 10):
        base = 10**n
        if base % x.denominator == 0:
            digits = str(abs(x.numerator) * (base // x.denominator)).zfill(n + 1)
            return ("-" if x < 0 else "") + digits[:-n] + "." + digits[-n:]
    return str(x)


def say(x):
    if x.denominator != 1 or abs(x) > 99:
        return display(x)
    if x < 0:
        return "negative " + say(-x)
    n = int(x)
    if n < 20:
        return SMALL[n]
    return TENS[n // 10] + ("-" + SMALL[n % 10] if n % 10 else "")


def check(x):
    if abs(x) > LIMIT or x.denominator > LIMIT or abs(x.numerator) > LIMIT**2:
        raise Problem(SHORT)
    return x


def numbers(tokens):
    """Join only well-formed English number phrases, through 999."""
    i = 0
    while i < len(tokens):
        word = tokens[i]
        if word not in VALUES:
            yield word
            i += 1
            continue
        value = VALUES[word]
        i += 1
        if 1 <= value <= 9 and tokens[i:i+1] == ["hundred"]:
            value *= 100
            i += 1
            if tokens[i:i+1] == ["and"] and i + 1 < len(tokens) and tokens[i+1] in VALUES:
                i += 1
            if i < len(tokens) and tokens[i] in VALUES:
                value += VALUES[tokens[i]]
                i += 1
        if value % 100 >= 20 and value % 10 == 0 and i < len(tokens) and 1 <= VALUES.get(tokens[i], 0) <= 9:
            value += VALUES[tokens[i]]
            i += 1
        yield str(value)


def normalize(text):
    text = re.sub(r"^(?:the )?(?:answer to|result of|value of) ", "", text)
    text = re.sub(r",? (?:equals? to|(?:equals?|is) (?:how much|what)|equals?|make|"
                  r"come to|give|be|please|in english|in words|works)$", "", text).removesuffix("=").strip()
    m = PAIR.fullmatch(text)
    if m:
        noun, verb, left, join, right = m.groups()
        op = noun or verb
        sign, allowed = {
            "sum": ("+", {"and"}), "product": ("*", {"and"}),
            "difference": ("-", {"and"}), "quotient": ("/", {"and"}),
            "add": ("+", {"and", "to"}), "subtract": ("-", {"from", "and"}),
            "multiply": ("*", {"and", "by", "with"}), "divide": ("/", {"by"}),
        }[op]
        if join not in allowed:
            raise Other
        if join == "from":
            left, right = right, left
        text = f"({left}) {sign} ({right})"
    text = re.sub(r"\b(" + "|".join(TENS[2:]) + r")-(?=[a-z])", r"\1 ", text)
    text = re.sub(r"(?<=[0-9)])\s*x\s*(?=[0-9(])", "*", text)
    text = re.sub(r" groups? of ", " * ", text)
    text = WORDS.sub(lambda m: " " + OPERATORS[m[1]] + " ", text)
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    return text


class Expression:
    """Read a bounded arithmetic grammar. User text never becomes Python code."""
    def __init__(self, text):
        text = normalize(text)
        tokens = list(numbers(TOKEN.findall(text)))
        if not any(NUMBER.fullmatch(t) for t in tokens):
            raise Other
        if any(NUMBER.fullmatch(t) is None and t not in (*SIGNS, "(", ")") for t in tokens):
            if PURE.fullmatch(text) and re.search(r"\d", text):
                raise Problem(INVALID)
            raise Other
        if not any(t in SIGNS for t in tokens):
            if len(tokens) != 1 or not NUMBER.fullmatch(tokens[0]):
                raise Other
        if len(tokens) > 64 or len(text) > 240:
            raise Problem(SHORT)
        self.tokens = tokens
        self.index = 0
        self.steps = []
        self.canonical = []
        self.value = self.read()
        if self.peek() != "":
            raise Problem(INVALID)
        self.formula = "".join(self.canonical)
        self.view = re.sub(r"(?<=[0-9)])([+*/-])", r" \1 ", self.formula)
        self.view = self.view.translate(str.maketrans("*-/", "×−÷"))
        if len(self.steps) == 1:
            a, op, b, _ = self.steps[0]
            self.view = f"{display(a)} {op} {display(b)}".translate(str.maketrans("*-", "×−"))
            if op == "/":
                self.view = self.view.replace(" / ", " ÷ ")
        self.equation = self.view + " = " + display(self.value)

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else ""

    def pop(self):
        t = self.peek()
        if not t:
            raise Problem(INVALID)
        self.index += 1
        return t

    def read(self, precedence=0, depth=0):
        if depth > 14:
            raise Problem(SHORT)
        t = self.pop()
        if t == "(":
            self.canonical.append(t)
            x = self.read(0, depth + 1)
            if self.pop() != ")":
                raise Problem(INVALID)
            self.canonical.append(")")
        elif t in ("+", "-"):
            if self.peek() in ("+", "-"):
                raise Problem(INVALID)
            if t == "-":
                self.canonical.append(t)
            before = len(self.steps)
            x = self.read(3, depth + 1)
            if t == "-":
                if len(self.steps) != before:
                    self.steps.append((Fraction(0), "-", x, -x))
                x = -x
        elif NUMBER.fullmatch(t):
            if len(t) > 24 or len(t.partition(".")[2]) > 9:
                raise Problem(BOUNDS)
            x = Fraction(t)
            if x > 10**9:
                raise Problem(BOUNDS)
            self.canonical.append(display(x))
        else:
            raise Problem(INVALID)
        while self.peek() in SIGNS:
            op = self.peek()
            rank = 2 if op in ("*", "/") else 1
            if rank < precedence:
                break
            self.canonical.append(self.pop())
            y = self.read(rank + 1, depth + 1)
            if op == "/" and y == 0:
                raise Problem("Division by zero is undefined. There is no numeric answer.")
            if op == "+":
                z = x + y
            elif op == "-":
                z = x - y
            elif op == "*":
                z = x * y
            else:
                z = x / y
            self.steps.append((x, op, y, check(z)))
            x = z
        return x

    def verify(self):
        # Reuse the phone's Guido check for integer +, - and * expressions.
        if self.steps and "/" not in self.formula and "." not in self.formula:
            from compound_execution import compile_expression
            try:
                checked = compile_expression(self.formula)
            except (ValueError, SyntaxError, RecursionError):
                raise Problem(SHORT) from None
            except RuntimeError:
                raise Problem("The verification failed. I’m withholding the answer.") from None
            if checked["answer"] != self.value:
                raise Problem("The two calculations disagreed. I’m withholding the answer.")

    def explain(self):
        if not self.steps:
            return self.view
        if len(self.steps) > 1:
            return " ".join(f"{display(a)} {op} {display(b)} = {display(c)}."
                            for a, op, b, c in self.steps).replace(" * ", " × ").replace(" / ", " ÷ ")
        a, op, b, c = self.steps[0]
        u, v, w = map(display, (a, b, c))
        if op == "+":
            return f"Addition combines the two amounts. Start at {u} and add {v} to get {w}."
        if op == "-":
            return f"Subtracting {v} from {u} gives {w}. You can check by adding {v} back to {w}."
        if op == "*" and a.denominator == 1 and 1 <= a <= 8:
            repeated = " + ".join([v] * int(a))
            if a == 1:
                return f"One group of {v} contains {w}."
            return f"With {u} groups of {v}, you get {repeated} = {w}."
        if op == "*":
            return f"Multiplication scales {u} by a factor of {v}, giving {w}."
        return f"Dividing {u} by {v} gives {w}. Check it by multiplying {w} by {v} to get {u}."

    def answer(self, detailed=False):
        self.verify()
        why = self.explain()
        if detailed or len(self.steps) > 1:
            reply = self.equation + ". " + why
        else:
            a, op, b, c = self.steps[0]
            sentence = f"{say(a)} {SIGNS[op]} {say(b)} is {say(c)}"
            reply = f"{sentence[0].upper()}{sentence[1:]} ({self.equation})."
        return Answer(reply, why, self.value, equation=self.equation,
                      operands=self.steps[0][:3] if len(self.steps) == 1 else ())


def compare_results(a, b):
    result = "The results are equal." if a.value == b.value else "The results are different."
    if a.operands and b.operands and {a.operands[1], b.operands[1]} == {"+", "*"}:
        result += " Addition combines amounts. Multiplication counts equal groups."
    return Answer(f"{a.equation}. {b.equation}. {result}", f"{a.why} {b.why}", status="comparison")


def compare(q):
    """Only compare two fully parsed operands. Preserve their operators."""
    q = re.sub(r"^(?:are|is|does|do|(?:why|how) (?:are|is)|(?:the )?difference between) ", "", q)
    q = q.replace("? ", " and ")
    q = re.sub(r",? and why$", "", q)
    q = re.sub(r" (?:are )?(?:the same(?: thing| value| number)?|equal|different|different from each other)$", "", q)
    separators = (r"\s*(?:={1,2}|&|\bvs\.|\b(?:(?:is )?the same as|different (?:from|than)|"
                  r"equal to|equals?|vs|versus|and|is)\b)\s*")
    for match in re.finditer(separators, q):
        left, right = q[:match.start()], q[match.end():]
        if not left or not right:
            continue
        try:
            a = Expression(left)
            b = Expression(PREFIX.sub("", right, count=1))
        except Other:
            continue
        join = match[0].strip()
        if join in ("and", "&") and not (a.steps and b.steps):
            continue
        if a.steps and b.steps:
            return compare_results(a.answer(), b.answer())
        a.verify()
        b.verify()
        equal = a.value == b.value
        why = " ".join(x.explain() for x in (a, b) if x.steps)
        if not a.steps and not b.steps:
            reply = f"{a.view} and {b.view} are " + ("equal." if equal else "different.")
            why = reply
        else:
            expr = a if a.steps else b
            reply = expr.equation + "."
            if join in ("vs", "vs.", "versus", "different from", "different than"):
                reply += " The values are " + ("equal." if equal else "different.")
            else:
                reply = ("Yes. " if equal else "No. ") + reply
        return Answer(reply, why, status="comparison")
    return None


def math_answer(question, previous=None):
    """Return None only for a non-math turn. Never retrieve an invalid sum."""
    raw = " ".join(question.casefold().split()).replace("’", "'").rstrip("?. ")
    if not raw or raw.startswith("/") or "\n" in question:
        return None
    if previous is not None and raw in ("why", "how", "show me", "show me why", "explain that", "explain it",
                                       "show your work", "how did you get that", "why is that"):
        return Answer(previous.why, previous.why, previous.value, "explanation", previous.equation, previous.operands)
    q = PREFIX.sub("", raw, count=1).translate(str.maketrans("−×÷", "-*/")).strip()
    if not q or len(q) > 500:
        return Answer(SHORT, SHORT, status="clarify") if PURE.fullmatch(q) and q else None
    if q in GLOSSARY:
        return Answer(GLOSSARY[q], GLOSSARY[q], status="definition")
    meaning = re.fullmatch(r"(?:the )?([+*/-])(?: sign)?(?: mean| do)?(?: in (?:math|arithmetic))?", q)
    if meaning:
        kind = {"+": "addition", "-": "subtraction", "*": "multiplication", "/": "division"}[meaning[1]]
        explanation = f"In arithmetic, {meaning[1]} means {kind}. " + GLOSSARY[kind]
        return Answer(explanation, explanation, status="definition")
    if re.fullmatch(r"(?:(?:the )?difference between |how is )?(?:addition (?:and|different from) multiplication|multiplication (?:and|different from) addition)", q):
        text = GLOSSARY["addition"] + " " + GLOSSARY["multiplication"]
        return Answer(text, text, status="definition")
    if re.search(r"\b(?:symbol|symbols|digit|identifier|omni|meaning|represent|shape|code|indexxer|date|year|version)\b", q):
        return None
    if re.fullmatch(r"(?:0|[1-9]\d?)", q):
        n = int(q)
        explanation = f"{n} is {say(n)}. It comes after {n-1} and before {n+1}."
        return Answer(explanation, explanation, Fraction(n), "number")
    binary = re.fullmatch(r"(?:(?:convert )?([0-9]{1,10}) (?:in|to) binary|(?:the )?binary of ([0-9]{1,10}))", q)
    if binary:
        n = int(binary[1] or binary[2])
        reply = f"{n} in binary is {n:b}."
        return Answer(reply, reply, Fraction(n))
    if re.fullmatch(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}", q):
        return None
    if previous is not None and previous.value is not None:
        last = display(previous.value)
        swap = re.fullmatch(r"(?:what if (?:you|we) |now )?(add|subtract|multiply|divide)(?: them)?(?: instead)?", q)
        if swap and previous.operands:
            a, _, b = previous.operands
            op = {"add": "+", "subtract": "-", "multiply": "*", "divide": "/"}[swap[1]]
            q = f"({display(a)}) {op} ({display(b)})"
        elif re.fullmatch(r"(?:now )?(?:plus|minus|times|multiplied by|divided by) .+", q):
            q = f"({last}) " + q.removeprefix("now ")
        elif re.match(r"^(?:now )?(add|multiply|subtract|divide) ", q):
            q = re.sub(r"\b(?:it|that|the result)\b", f"({last})", q.removeprefix("now "))
        elif re.fullmatch(r"(?:now )?(double|triple) (?:it|that)", q):
            q = f"({last}) * " + ("2" if "double" in q else "3")
    if not HAS_NUMBER.search(q) or q.startswith("how many times "):
        return None
    try:
        # Imperatives take precedence over an 'and' inside a single expression.
        if not PAIR.fullmatch(q) or q.startswith(("the difference between ", "difference between ")):
            candidate = compare(q)
            if candidate:
                return candidate
        calc = Expression(q)
        if calc.steps:
            return calc.answer(raw.startswith(("explain ", "how do ", "show me ", "how to ")))
    except Other:
        pass
    except Problem as error:
        return Answer(str(error), str(error), status="clarify")
    # No partial calculations or word-only answers to failed arithmetic.
    if (re.search(r"(?:\d|\))\s*(?:[+*/^%=]|x\s*\d|-\s*[\d(])", q)
            or re.search(r"\b(?:plus|times|minus|divided by|multiplied by|to the power of)\b", q)
            or re.match(r"(?:add|multiply|subtract|divide) ", q)):
        return Answer(INVALID, INVALID, status="clarify")
    return None
