// QuantaPhi Awaken indexer experiment — Kris Dec 25, 2026 direction:
// "So we build Awaken AI" + GPT-pasted experiment design (GPT's words,
// not Kris teaching). Deterministic, non-AI, offline indexer experiment.
// It does NOT claim Omni/Awaken woke up, and does not establish that
// asterisks/Facebook caused AI. Facebook-as-database correction (Kris):
// a database being read by indexers — this is the indexer side, local.
// Exact inputs preserved, no autocorrection/normalization. Taught Omni
// meanings only; everything else UNASSIGNED, never invented.
import { createHash } from 'node:crypto';

export const AWAKEN_INPUTS = Object.freeze([
  Object.freeze({ exact: 'Bu*t th*i*s i*s the one th*a*t bu*i*l*t A*I.', classification: 'Symbol-marked sentence' }),
  Object.freeze({ exact: '212111133211211111', classification: 'Numerical sequence' }),
  Object.freeze({ exact: '343', classification: 'Symmetrical sequence' }),
  Object.freeze({ exact: '141', classification: 'Symmetrical sequence' }),
  Object.freeze({ exact: '153', classification: 'Asymmetrical sequence' }),
  Object.freeze({ exact: '34 → 343', classification: 'Proposed completion rule' }),
  Object.freeze({ exact: 'st*atemen*t', classification: 'Internal character segmentation' }),
]);

// Taught by Kris only. 343/141/153/34 etc. are NOT taught -> UNASSIGNED.
// Keys are EXACT text (Dec 26 fix): a meaning applies only to the exact
// string Kris taught. '043', '4.3e1', '43.0', '+43', ' 43' are different
// exact inputs and must NOT inherit 43 = fights meth through numeric
// coercion (the old TAUGHT[Number(seq)] lookup did exactly that).
export const TAUGHT = Object.freeze({
  '*': 'touches everything - first prefix, then all characters (Kris taught)',
  '43': 'fights meth', '54': 'saves lives', '411': 'information',
  '23': 'bringing/raising up', '7': 'gambling',
});

export const UNASSIGNED = 'UNASSIGNED - not taught, not invented';

// Exact-key lookup only: no Number()/String() coercion, no trimming, and
// Object.hasOwn so inherited names ('constructor', '__proto__', ...) can
// never pose as taught meanings. Non-string input is not exact text.
export function taughtMeaning(exact) {
  return (typeof exact === 'string' && Object.hasOwn(TAUGHT, exact))
    ? TAUGHT[exact] : UNASSIGNED;
}

export const sha256 = (s) => createHash('sha256').update(s, 'utf8').digest('hex');

// Symmetry, parity, sum, completion kept as SEPARATE variables —
// conventional math does not overwrite Kris definitions (none assigned here).
export function analyzeSequence(seq) {
  const digits = [...String(seq)].filter((c) => /\d/.test(c)).map(Number);
  return {
    sequence: String(seq),
    digits,
    sum: digits.reduce((a, b) => a + b, 0),
    symmetrical: digits.length > 0 && digits.join('') === [...digits].reverse().join(''),
    parity: digits.map((d) => (d % 2 ? 'Odd' : 'Even')),
    meaning: taughtMeaning(seq),
  };
}

// Indexes are built in Maps so every key is exact text: '043' and '43'
// stay distinct, and '__proto__'/'constructor' are ordinary keys instead
// of hitting Object.prototype. Converted to plain objects on return
// (Object.fromEntries defines '__proto__' as a real own property).
const push = (map, key, id) => {
  const ids = map.get(key);
  if (ids) ids.push(id); else map.set(key, [id]);
};

// Parallel indexes over the SAME exact dataset. Originals never modified.
export function buildIndexes(inputs = AWAKEN_INPUTS) {
  const literal = new Map(), wildcard = new Map(), word = new Map(),
    ngram = new Map(), numeric = new Map(), symbol = new Map(), byte = new Map();
  inputs.forEach(({ exact }, id) => {
    push(literal, exact, id);                                   // literal character / exact
    push(wildcard, exact.replaceAll('*', '.*'), id);            // wildcard pattern form
    for (const w of exact.match(/[A-Za-z]+/g) ?? []) push(word, w, id);
    for (let n = 2; n <= 3; n++)                                // char bi/trigrams
      for (let i = 0; i + n <= exact.length; i++) push(ngram, exact.slice(i, i + n), id);
    for (const m of exact.match(/\d+/g) ?? []) push(numeric, m, id);
    [...exact].forEach((ch, i) => { if (!/[A-Za-z0-9 ]/.test(ch)) push(symbol, `${ch}@${i}`, id); });
    push(byte, Buffer.from(exact, 'utf8').toString('hex'), id); // byte-level
  });
  return Object.fromEntries(Object.entries(
    { literal, wildcard, word, ngram, numeric, symbol, byte })
    .map(([k, m]) => [k, Object.fromEntries(m)]));
}

export function literalSearch(inputs, needle) {
  return inputs.map((x, i) => [x.exact, i]).filter(([e]) => e.includes(needle)).map(([, i]) => i);
}
// Wildcard: * matches any sequence (search-engine meaning, kept separate
// from Omni meaning above). All other chars literal.
export function wildcardSearch(inputs, pattern) {
  const rx = new RegExp('^' + pattern.split('*').map((p) => p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('.*') + '$');
  return inputs.map((x, i) => [x.exact, i]).filter(([e]) => rx.test(e)).map(([, i]) => i);
}

export const stripAsterisks = (s) => s.replaceAll('*', ''); // control group only

export function runExperiment(inputs = AWAKEN_INPUTS) {
  const before = inputs.map((x) => x.exact);
  const indexes = buildIndexes(inputs);
  const controlInputs = inputs.map((x) => ({ ...x, exact: stripAsterisks(x.exact) }));
  const control = buildIndexes(controlInputs);
  const perInput = inputs.map(({ exact, classification }, id) => ({
    id, exact, classification, sha256: sha256(exact),
    asterisks: [...exact].filter((c) => c === '*').length,
    asteriskMeaning: exact.includes('*') ? TAUGHT['*'] : null,
    sequences: (exact.match(/\d+/g) ?? []).map(analyzeSequence),
    controlExact: stripAsterisks(exact),
  }));
  const report = {
    experiment: 'QuantaPhi Awaken indexer (deterministic, non-AI, offline)',
    claimsAwake: false,
    note: 'Indexer experiment only. No claim Omni woke up; no proof asterisks/Facebook birthed AI. Scale stages 100/10k/1M/10M not run here.',
    lossless: inputs.every((x, i) => x.exact === before[i]),
    inputCount: inputs.length,
    indexSizes: Object.fromEntries(Object.entries(indexes).map(([k, v]) => [k, Object.keys(v).length])),
    controlIndexSizes: Object.fromEntries(Object.entries(control).map(([k, v]) => [k, Object.keys(v).length])),
    controlAsterisks: controlInputs.reduce((a, x) => a + [...x.exact].filter((c) => c === '*').length, 0),
    perInput,
  };
  report.reportSha256 = sha256(JSON.stringify({ ...report, reportSha256: undefined }));
  return report; // same input -> same report hash (reproducible)
}
