"""Topic, evidence and count checks adapted from the Bubbles 145 recall engine."""
import re
import unicodedata


class BadInput(Exception):
    pass


SENSITIVE = re.compile(
    r"(?i)(?:password|passwd|bearer|secret|token|api[ _-]?key|credentials?|authorization|"
    r"private[ _-]?key|session[ _-]?id|cookie|access[ _-]?key|\.env\b|://[^/\s]+@|"
    r"\b(?:gh[pousr]_|github_pat_|sk-|AKIA)|[a-z0-9_+/=-]{36,})")
ABOUT = re.compile(
    r"^(?:what (?:do you know|can you (?:tell|teach) me|do you remember) about|"
    r"tell me (?:more )?about|what (?:is|are)|explain|describe|summarize|"
    r"what about|who (?:is|was)|recall|what[’']s)\s+(.+)$", re.I)
COUNT = re.compile(
    r"^(?:and )?how many ([\w-]+) (?:(?:does|do|did) (.+?) "
    r"(?:contain|include|have|hold|store)|(?:are |were )?(?:there )?(?:in|on|at) (.+))$", re.I)
REFERENCES = {"it", "that", "this", "them", "that one", "they", "this one", "that document",
              "the same one", "the same document", "the same project", "that project"}
FOLLOWUPS = [
    (re.compile(r"(?:and )?(?:what(?: is|'s) its purpose|what is it (?:used )?for|"
                r"why was it created|what does it do|what is its function)", re.I), "purpose"),
    (re.compile(r"(?:and )?where is it(?: stored| kept| located)?", re.I), "location"),
    (re.compile(r"(?:and )?(?:who (?:created|built|wrote|designed) it|who is its author)", re.I), "author"),
]
ROLE = re.compile(r"^(?:what is the (?:purpose|function) of (.+)|"
                  r"what does (.+) do|what is (.+) used for)$", re.I)
EXPLORE = re.compile(r"^(?:explore\s+(.+)|(.+?)\s+explore)$", re.I)
BOUNDARY = re.compile(r"(?:[;\n]+|(?<=[.!?])\s+)")
# Require a predicate attached to the named subject. Return the original quote,
# keeping qualifications and distinguishing observed behavior from speculation.
PREDICATES = {
    "purpose": re.compile(
        r"^(?:(?:is|was|are|were)\s+(?:used (?:for|to)|designed to|created to|built to|"
        r"intended (?:to|for)|responsible for)|(?:has|serves) the purpose of|"
        r"(?:store|save|keep|hold|record|organize|retrieve|find|sort|filter|classify|"
        r"calculate|identify|process|track|measure|search|convert|provide|protect|"
        r"map|link|detect|monitor|collect|preserve|manage|analyze|index|encode|read|"
        r"write|generate|predict|rank|return|use|allow|enable|support|recover|"
        r"restore|check|validate|verify|extract|transform|build|coordinate|"
        r"translate|compare|route|group|capture|recognize|connect|resolve)(?:s|es)?|"
        r"identifies|classifies|verifies)\s+\S", re.I),
    "location": re.compile(r"^(?:(?:is|was|are|were) )?(?:stored|kept|located|saved) (?:in|on|at|under) ", re.I),
    "author": re.compile(r"^(?:(?:is|was|are|were) )?(?:created|designed|built|written) by ", re.I),
}


def clean_input(text, maxlen=1024):
    if not isinstance(text, str) or len(text) > maxlen or any(
            unicodedata.category(c).startswith("C") for c in text):
        raise BadInput
    text = " ".join(text.split())
    if text.startswith(("/", "!", "\\")) or SENSITIVE.search(text):
        raise BadInput
    return text


def plan(question, prior):
    q = clean_input(question).rstrip("?.! ").strip()
    if not q:
        raise BadInput
    prior = clean_input(prior, 240)
    for pattern, intent in FOLLOWUPS:
        if pattern.fullmatch(q):
            return (q, prior, None, intent) if prior else None
    match = COUNT.fullmatch(q)
    about = ABOUT.fullmatch(q)
    role = ROLE.fullmatch(q)
    explore = EXPLORE.fullmatch(q)
    how = re.fullmatch(r"how (?:do|does) (.+) work", q, re.I)
    unit = intent = None
    if match:
        unit, subject = match[1], match[2] or match[3]
    elif explore:
        subject, intent = explore[1] or explore[2], "explore"
    elif role:
        subject, intent = role[1] or role[2] or role[3], "purpose"
    elif how:
        subject = how[1]
    elif about:
        subject = about[1]
    elif re.fullmatch(r"(?:and )?how many [\w-]+", q, re.I):
        unit, subject = q.split()[-1], "it"
    elif re.fullmatch(r"(?:tell me more|go on|what else|can you elaborate|and then)", q, re.I):
        subject = "it"
    elif (len(q) <= 240 and len(q.split()) <= 10 and re.fullmatch(r"[\w][\w '’.-]*", q)
          and not re.match(r"^(?:what|who|where|why|how|when|which|can|does|is|are|do)\b", q, re.I)):
        subject = q
    else:
        subject = ""
    if subject.casefold() in REFERENCES:
        subject = prior
        if not subject:
            return None
        q = f"How many {unit} does {subject} contain" if unit else "Tell me about " + subject
    subject = re.sub(r"^the\s+", "", subject, flags=re.I)
    if len(subject) > 240:
        raise BadInput
    return q, subject, unit, intent


def result(status="knowledge_gap", reply="I don't have enough evidence for that.",
           evidence=0, topic=""):
    return dict(status=status, reply=reply, evidence=evidence, topic=topic)


def excerpt(value):
    if not isinstance(value, str) or SENSITIVE.search(value):
        return ""
    return " ".join("".join(c if not unicodedata.category(c).startswith("C") else " "
                            for c in value).split())[:900]


def sentences(text):
    if not isinstance(text, str) or SENSITIVE.search(text):
        return
    for part in BOUNDARY.split(text):
        line = re.sub(r"^According to my retained documents:\s*", "", excerpt(part), flags=re.I)
        if line and not line.endswith("?") and not re.match(r"^(?:Source|Memory|Status):", line, re.I):
            yield line


def literal(topic):
    return re.escape(topic).replace(r"\ ", r"\s+")


def supports(topic, intent):
    """One independent piece of evidence must support the complete request."""
    if intent == "explore":
        words = set(re.findall(r"\w+", topic.casefold()))
        return lambda s: bool(words) and words <= set(re.findall(r"\w+", s.casefold()))
    if not topic:
        return None
    label = literal(topic)
    if not re.search(r"\w", topic):
        raise BadInput
    phrase = re.compile(r"(?<![\w-])" + label + r"(?![\w-])", re.I)
    if intent is None:
        return phrase.search
    prefix = re.compile(r"^(?:the |a |an )?" + label + r"(?:\s+|:\s*)", re.I)
    explicit = re.compile(r"^(?:the )?" + intent + r" of (?:the )?" + label + r" is \S", re.I)
    possessive = re.compile(r"^(?:the )?" + label + r"['’]s " + intent + r" is \S", re.I)

    def check(s):
        start = prefix.match(s)
        return bool(explicit.match(s) or possessive.match(s)
                    or (start and PREDICATES[intent].match(s[start.end():])))
    return check


def select(lines, matches, topic):
    answers = {}
    for value in lines:
        for line in sentences(value):
            if matches(line):
                answers.setdefault(line.casefold(), line)
                if len(answers) == 2:
                    break
        if len(answers) == 2:
            break
    if answers:
        return result("library_based_unverified", "\n".join(answers.values()), len(answers), topic)


def count_answer(lines, topic, unit):
    """For counts, require a direct subject, quantity and unit in one clause."""
    stem = re.escape(unit.casefold().removesuffix("s"))
    measure = re.compile(r"(?<![\w.,+-])(\d+(?:,\d{3})*)\s+" + stem + r"s?\b", re.I)
    relation = re.compile(
        r"^(?:the\s+)?" + literal(topic) + r"\s*(?:[:—-]\s*|"
        r"(?:has|holds|contains|includes|stores|lists|covers|tracks|comprises)\s+"
        r"(?:(?:exactly|a total of)\s+)?|"
        r"(?:uses|has)\s+(?:a |an |the )?(?:[\w-]+\s+){0,4}"
        r"(?:catalog|catalogue|index|database|collection|dataset|table|file|list)\s+"
        r"(?:with|of|containing|including|holding)\s+)$", re.I)
    answers = {}
    for value in lines:
        for line in sentences(value):
            for clause in re.split(r"\s+(?:and|but|while|whereas)\s+", line, flags=re.I):
                values = list(measure.finditer(clause))
                if not values or not relation.fullmatch(clause[:values[0].start()]):
                    continue
                if len(values) > 1:
                    return result("clarify", "Which count do you mean?")
                answers.setdefault(values[0][1].replace(",", ""), clause)
    if len(answers) > 1:
        return result("conflict", "The saved lines give different counts. Which source should I use?")
    if answers:
        return result("library_based_unverified", next(iter(answers.values())), 1, topic)
    return result()
