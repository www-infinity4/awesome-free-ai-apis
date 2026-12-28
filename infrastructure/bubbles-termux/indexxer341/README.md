# Bubbles 341 · English arithmetic and Indexxer chat

This is a side-by-side Termux chat release. It leaves the recovery archive, earlier launchers, memory and ongoing workers in place. The existing phone commands still open their earlier versions.

Use the unextracted ZIP with Python 3.10 or newer and SQLite. The ZIP runs directly from Downloads. No packages, network service, account or installation are needed.

```sh
python -I -B "$HOME/storage/downloads/Bubbles341.zip" chat
```

## Try a conversation

```text
5 + 3
What if we multiply instead?
Are they the same?
Why?
What does 5 mean in Omni Code?
/shape 5*3
th*i*s
/parts like
/parts 254
/match 54
/inspect like
/reset
/exit
```

The first turn gives “Five plus three is eight (5 + 3 = 8).” The second uses the same two numbers and gives “Five times three is fifteen (5 × 3 = 15).” The comparison evaluates both calculations. A follow-up explains the groups. A symbol question needs an explicit saved definition. The shape command treats a numeric pattern as an Awaken lookup.

## Why the older answers could match

In the archived phone sources, the unified inspector, the unified memory lookup and the Purpose Indexxer select word characters. Both signs disappear. Searching for either expression can bring back the same record about the digit 5. The separate execution router can compute both bare expressions, but a question beginning with “What is” can bypass the arithmetic branch. In a disposable database with one example record “5 is a symbol,” both English questions retrieved that record.

The new chat reads a whole calculation before text retrieval. It never evaluates user text as code. For integer addition, subtraction and multiplication it checks its result against the archived Guido register machine through compound_execution.py. Disagreement with the check withholds the answer. Division and decimal input use exact rational arithmetic. A short terminating decimal is shown when possible. Other fractions stay exact. A malformed or unsupported calculation may need rephrasing.

The original worker stores eight features per word, including an adjacent pair sequence. Its transitions use one to four preceding tokens. The original inspector exposes Primary, Meta, Predictive Watcher, Containment and Contextual Evidence. Run the ZIP with the unified argument for that view with the new arithmetic routing, or use /inspect to request a literal inspection.

## Scope and limits

- English arithmetic covers common forms of the four operations, parentheses, comparisons, signed values, English whole numbers up to 999, and some follow-ups. Input numbers go up to one billion with at most nine decimal places. A calculation has a 64-token limit. The existing integer machine also has 32 data registers. Shorten a calculation if it reaches a limit.
- Spelling suggestions and /match use positional character postings for lengths one through five and whole tokens. Repeats keep their offsets. A match never crosses a sign or a letter-to-digit boundary. The in-memory vocabulary includes built-in terms, single words and numbers inspected with /parts, and up to 4,096 eligible rows from laboratory.db in word order. It is a limited sample. A missing suggestion says nothing about the full corpus.
- For non-math questions the app uses short built-in explanations and local passage selection adapted from Bubbles 145. It can read unified_index.db, atomic_memory.db and relevance.db in the existing ~/omni-index-lab folder. It checks document records against atomic memory. Retrieved text is labeled unverified. Count questions can return conflicting evidence. The program does not learn from prompts, run a general language model, convert audio, or modify the phone's installation.
- /status lists file presence. /inspect uses the archived diagnostic display, which can print local passages and paths. Use it privately. The live session keeps the current topic, two recent calculations and the sampled vocabulary in memory. /reset clears these. No transcript is written.
- The optional JSON mode accepts one question, or a JSON object with question and optional prior text on standard input. The four return fields are reply, status, topic and evidence. Computed results have zero retrieved passages.

## Build and verify from this repository

Run from this directory with a fresh output filename. The builder checks three pinned sources in the sibling phone-source directory, substitutes a direct import of the same Guido engine, and retains the five-layer investigation function without the old interactive loop. It includes only the ten explicitly selected Python files.

```sh
python3 -B build.py Bubbles341.zip
python3 -I -B Bubbles341.zip test
python3 -I -B Bubbles341.zip ask "Is 5 + 3 the same as 5 * 3?"
```

The suite uses synthetic temporary data. It covers misleading records, a wrong arithmetic check, literal star patterns, digit groups, typos, follow-ups, source consistency, read-only access and 1,000 seeded arithmetic cases. SQLite builds without FTS5 skip the dedicated full-text fixture. Testing in a Python workspace cannot confirm the files installed on any individual phone.
