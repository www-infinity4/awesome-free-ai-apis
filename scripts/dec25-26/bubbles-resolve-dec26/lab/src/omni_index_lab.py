#!/usr/bin/env python3
"""Omni Index Lab — bounded continual indexer (Kris Dec 25 upgrade).

Upgrades the pasted worker.py concept:
- Finite by default: max_cycles is required-bounded (default 10), never an
  uncontrolled infinite loop. Interval, files/cycle, file size, tokens/file
  and generation length are all capped.
- Checkpoint/resume: cycle + totals persist in SQLite meta; a rerun resumes
  numbering instead of restarting, Ctrl-C saves progress.
- Restart equivalence (Dec 26 fix): interrupting and resuming produces the
  same experiments, GENERATED output and token totals as one uninterrupted
  run over the same corpus. Three pieces make that hold:
  * total_tokens is updated inside the same transaction that commits a
    document, so a mid-cycle interrupt cannot leave tokens indexed but
    unrecorded; on open it is also reconciled against SUM(documents.tokens),
    which heals databases already damaged that way.
  * The RNG state is persisted atomically with each experiment, so a
    reopened lab continues the generation sequence instead of replaying it
    (replayed outputs were swallowed by the experiments UNIQUE dedupe,
    which is why 2+2 cycles yielded 2 experiments instead of 4).
  * Each cycle's experiment result is recorded with the cycle number in the
    same transaction, so retrying a cycle that was interrupted after its
    experiment committed returns that same output instead of generating an
    extra one. An interrupt during generation restores the RNG to its last
    persisted state, so the retry regenerates the identical output.
  A persisted RNG state takes precedence over --seed on reopen: the seed
  only starts a fresh database. Delete laboratory.db to start over.
- Dedupe: documents by SHA-256 of exact bytes; experiments unique.
- Exact preservation: original bytes hashed, tokens keep original case
  (lowercasing in the original destroyed exact text).
- Fast visible output: one flushed CYCLE line per cycle with counts.
- Deterministic option: --seed makes generation reproducible.
No network, no AI claim: Markov transitions + tracks over Kris's corpus.
"""
import argparse, hashlib, json, pathlib, random, re, sqlite3, time
from collections import Counter

TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)
SUFFIXES = {".txt", ".md", ".json", ".csv"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(hash TEXT PRIMARY KEY, path TEXT, tokens INTEGER);
CREATE TABLE IF NOT EXISTS words(word TEXT PRIMARY KEY, frequency INTEGER);
CREATE TABLE IF NOT EXISTS tracks(word TEXT, track TEXT, value TEXT, PRIMARY KEY(word,track));
CREATE TABLE IF NOT EXISTS transitions(context TEXT, next_word TEXT, weight INTEGER,
  PRIMARY KEY(context,next_word));
CREATE TABLE IF NOT EXISTS experiments(id INTEGER PRIMARY KEY, output TEXT UNIQUE, created REAL);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
"""

def tracks_for(word):
    return {
        "alphabet": word,
        "numeric": ",".join(str(ord(c)) for c in word),
        "reverse": word[::-1],
        "length": str(len(word)),
        "frequency": str(sorted(Counter(word).items())),
        "sequence": "|".join(word[i:i+2] for i in range(len(word)-1)),
        "position": str(list(enumerate(word))),
        "symbols": "".join(c for c in word if not c.isalnum()),
    }

class OmniIndexLab:
    def __init__(self, root, max_file_bytes=2_000_000, max_tokens_per_file=200_000,
                 max_files_per_cycle=100, max_depth=4, gen_len=80, seed=None):
        self.root = pathlib.Path(root)
        self.corpus = self.root / "corpus"
        self.corpus.mkdir(parents=True, exist_ok=True)
        self.max_file_bytes = max_file_bytes
        self.max_tokens_per_file = max_tokens_per_file
        self.max_files_per_cycle = max_files_per_cycle
        self.max_depth = max_depth
        self.gen_len = gen_len
        self.db = sqlite3.connect(self.root / "laboratory.db")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        # Heal token totals damaged by pre-fix interrupts (indexed but the
        # meta counter never caught up): documents are the source of truth.
        indexed = self.db.execute(
            "SELECT COALESCE(SUM(tokens),0) FROM documents").fetchone()[0]
        if self._meta_get("total_tokens", 0) != indexed:
            with self.db:
                self._meta_set("total_tokens", indexed)
        # Continue the persisted generation sequence if there is one; the
        # seed only starts a fresh database.
        self.rng = random.Random(seed)
        self._rng_initial_state = self.rng.getstate()
        self._restore_rng()

    def close(self):
        self.db.close()

    def _meta_get(self, key, default=0):
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return int(row[0]) if row else default

    def _meta_get_text(self, key, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def _meta_set(self, key, value):
        self.db.execute("INSERT INTO meta VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (key, str(value)))

    def _save_rng_state(self):
        """Persist RNG state; caller wraps in a transaction with the
        experiment insert so the two commit or roll back together."""
        version, internal, gauss = self.rng.getstate()
        self._meta_set("rng_state", json.dumps([version, list(internal), gauss]))

    def _restore_rng(self):
        raw = self._meta_get_text("rng_state")
        if raw is None:
            self.rng.setstate(self._rng_initial_state)
        else:
            version, internal, gauss = json.loads(raw)
            self.rng.setstate((version, tuple(internal), gauss))

    def ingest(self, path):
        """Return new token count; 0 if oversize or already seen (dedupe)."""
        path = pathlib.Path(path)
        if path.stat().st_size > self.max_file_bytes:
            return 0
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if self.db.execute("SELECT 1 FROM documents WHERE hash=?", (digest,)).fetchone():
            return 0
        tokens = TOKEN_RE.findall(raw.decode("utf-8", errors="replace"))[:self.max_tokens_per_file]
        with self.db:
            for word, count in Counter(tokens).items():
                self.db.execute(
                    "INSERT INTO words VALUES(?,?) ON CONFLICT(word) DO UPDATE SET frequency=frequency+excluded.frequency",
                    (word, count))
                self.db.executemany("INSERT OR IGNORE INTO tracks VALUES(?,?,?)",
                                    [(word, k, v) for k, v in tracks_for(word).items()])
            for depth in range(1, self.max_depth + 1):
                pairs = Counter((" ".join(tokens[i-depth:i]), tokens[i])
                                for i in range(depth, len(tokens)))
                self.db.executemany(
                    "INSERT INTO transitions VALUES(?,?,?) ON CONFLICT(context,next_word) "
                    "DO UPDATE SET weight=weight+excluded.weight",
                    [(a, b, n) for (a, b), n in pairs.items()])
            self.db.execute("INSERT INTO documents VALUES(?,?,?)", (digest, str(path), len(tokens)))
            # Same transaction as the document: an interrupt after this
            # commit can no longer strand indexed tokens unrecorded.
            self._meta_set("total_tokens",
                           self._meta_get("total_tokens", 0) + len(tokens))
        return len(tokens)

    def experiment(self, cycle=None):
        """Generate one experiment. With cycle=<n>, the result is recorded
        against that cycle atomically with the RNG state, so retrying the
        same cycle after an interrupt returns the identical output instead
        of generating (and counting) an extra experiment."""
        if cycle is not None and self._meta_get("exp_for_cycle", -1) == cycle:
            return self._meta_get_text("exp_output", "") or None
        try:
            result = self._generate()
        except BaseException:
            # Generation advanced the in-memory RNG but committed nothing;
            # rewind so a retry regenerates the identical output.
            self._restore_rng()
            raise
        with self.db:
            if result:
                self.db.execute("INSERT OR IGNORE INTO experiments(output,created) VALUES(?,?)",
                                (result, time.time()))
            self._save_rng_state()
            if cycle is not None:
                self._meta_set("exp_for_cycle", cycle)
                self._meta_set("exp_output", result or "")
        return result

    def _generate(self):
        seeds = [r[0] for r in self.db.execute(
            "SELECT word FROM words WHERE length(word)>3 ORDER BY word").fetchall()]
        if not seeds:
            return None
        output = [self.rng.choice(seeds)]
        for _ in range(self.gen_len - 1):
            options = []
            for depth in range(min(self.max_depth, len(output)), 0, -1):
                options = self.db.execute(
                    "SELECT next_word,weight FROM transitions WHERE context=? ORDER BY next_word",
                    (" ".join(output[-depth:]),)).fetchall()
                if options:
                    break
            if not options:
                break
            output.append(self.rng.choices([x[0] for x in options],
                                           weights=[x[1] for x in options])[0])
        if len(output) < 5:
            return None
        return " ".join(output)

    def counts(self):
        result = {t: self.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("documents", "words", "tracks", "transitions", "experiments")}
        result["total_tokens"] = self._meta_get("total_tokens", 0)
        return result

    def run(self, max_cycles=10, interval=1.0, log=print):
        """Bounded continual loop. Resumes cycle numbering from checkpoint.
        Interrupting at any point and resuming over the same corpus yields
        the same experiments/output/totals as an uninterrupted run."""
        if max_cycles < 1:
            raise ValueError("max_cycles must be >= 1 (bounded, never infinite)")
        cycle = self._meta_get("cycle", 0)
        completed = cycle
        log("OMNI LAB STARTED bounded cycles=%d resume_from=%d" % (max_cycles, cycle), flush=True)
        done = 0
        try:
            for _ in range(max_cycles):
                cycle += 1
                learned = 0
                files = [p for p in sorted(self.corpus.rglob("*"))
                         if p.is_file() and p.suffix.lower() in SUFFIXES]
                for path in files[:self.max_files_per_cycle]:
                    try:
                        learned += self.ingest(path)
                    except OSError:
                        continue
                result = self.experiment(cycle=cycle)
                with self.db:  # checkpoint every cycle (totals already
                    self._meta_set("cycle", cycle)  # committed by ingest)
                completed = cycle
                c = self.counts()
                log(f"CYCLE={cycle} NEW_TOKENS={learned} TOTAL_TOKENS={c['total_tokens']} "
                    f"DOCS={c['documents']} WORDS={c['words']} "
                    f"TRACKS={c['tracks']} LINKS={c['transitions']} EXPERIMENTS={c['experiments']}",
                    flush=True)
                if result:
                    log("GENERATED: " + result, flush=True)
                done += 1
                if interval > 0 and done < max_cycles:
                    time.sleep(interval)
        except KeyboardInterrupt:
            self._restore_rng()
            log("STOPPED: progress saved at cycle=%d" % completed, flush=True)
        return {"cycles_run": done, "cycle": completed, **self.counts()}

def main():
    ap = argparse.ArgumentParser(description="Omni Index Lab (bounded)")
    ap.add_argument("--root", default=str(pathlib.Path.home() / "omni-index-lab"))
    ap.add_argument("--cycles", type=int, default=10)
    ap.add_argument("--interval", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=None)
    a = ap.parse_args()
    lab = OmniIndexLab(a.root, seed=a.seed)
    try:
        print(lab.run(max_cycles=a.cycles, interval=a.interval))
    finally:
        lab.close()

if __name__ == "__main__":
    main()
