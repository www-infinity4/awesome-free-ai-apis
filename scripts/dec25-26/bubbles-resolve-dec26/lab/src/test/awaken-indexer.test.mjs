import { test } from 'node:test';
import assert from 'node:assert/strict';
import { AWAKEN_INPUTS, analyzeSequence, buildIndexes, literalSearch, wildcardSearch, runExperiment, stripAsterisks, taughtMeaning, UNASSIGNED } from '../awaken-indexer.mjs';

test('exact inputs preserved verbatim, no normalization', () => {
  assert.deepEqual(AWAKEN_INPUTS.map((x) => x.exact), [
    'Bu*t th*i*s i*s the one th*a*t bu*i*l*t A*I.',
    '212111133211211111', '343', '141', '153', '34 → 343', 'st*atemen*t',
  ]);
  assert.equal(runExperiment().lossless, true);
});
test('symmetry/parity/sum separate variables (GPT table values)', () => {
  assert.deepEqual(analyzeSequence('343'), { sequence: '343', digits: [3, 4, 3], sum: 10, symmetrical: true, parity: ['Odd', 'Even', 'Odd'], meaning: 'UNASSIGNED - not taught, not invented' });
  assert.equal(analyzeSequence('141').sum, 6); assert.equal(analyzeSequence('141').symmetrical, true);
  assert.equal(analyzeSequence('153').sum, 9); assert.equal(analyzeSequence('153').symmetrical, false);
  assert.deepEqual(analyzeSequence('153').parity, ['Odd', 'Odd', 'Odd']);
  assert.equal(analyzeSequence('34').sum, 7);
});
test('parallel indexes all built over same dataset', () => {
  const ix = buildIndexes();
  for (const k of ['literal', 'wildcard', 'word', 'ngram', 'numeric', 'symbol', 'byte'])
    assert.ok(Object.keys(ix[k]).length > 0, k);
  assert.deepEqual(ix.numeric['343'], [2, 5]); // standalone + in 34 → 343
  assert.ok(ix.symbol['*@2'].includes(0));
  assert.ok(ix.ngram['st*'].includes(6));
});
test('literal vs wildcard retrieval differ honestly', () => {
  assert.deepEqual(literalSearch(AWAKEN_INPUTS, 'st*atemen*t'), [6]);
  assert.deepEqual(wildcardSearch(AWAKEN_INPUTS, 'st*atemen*t'), [6]); // * = any sequence also matches literal *
  assert.deepEqual(wildcardSearch(AWAKEN_INPUTS, 'statement'), []);    // no match without wildcard
  assert.deepEqual(wildcardSearch(AWAKEN_INPUTS, '3*3'), [2, 5]); // 343 and 34 → 343 both start/end 3
});
test('control group: asterisks stripped only in control, originals untouched', () => {
  const r = runExperiment();
  assert.equal(r.controlAsterisks, 0);
  assert.equal(stripAsterisks(AWAKEN_INPUTS[6].exact), 'statement');
  assert.equal(AWAKEN_INPUTS[6].exact, 'st*atemen*t');
  assert.ok(r.indexSizes.symbol > r.controlIndexSizes.symbol);
});
test('deterministic, reproducible, no awake claim, untaught unassigned', () => {
  const a = runExperiment(), b = runExperiment();
  assert.equal(a.reportSha256, b.reportSha256);
  assert.equal(a.claimsAwake, false);
  assert.ok(a.perInput[0].asteriskMeaning.includes('touches everything'));
  assert.ok(a.perInput.every((p) => p.sequences.every((s) => s.meaning.startsWith('UNASSIGNED'))));
});

test('exact-key: taught meanings apply only to the exact taught text', () => {
  assert.equal(taughtMeaning('43'), 'fights meth');
  assert.equal(taughtMeaning('54'), 'saves lives');
  assert.equal(taughtMeaning('411'), 'information');
  assert.equal(taughtMeaning('23'), 'bringing/raising up');
  assert.equal(taughtMeaning('7'), 'gambling');
  assert.equal(analyzeSequence('43').meaning, 'fights meth');
});
test('exact-key: numeric lookalikes do NOT inherit a taught meaning', () => {
  // Regression: TAUGHT[Number(seq)] made all of these 'fights meth'.
  for (const s of ['043', '4.3e1', '43.0', '+43', ' 43', '43 ', '0x2B', '0043'])
    assert.equal(analyzeSequence(s).meaning, UNASSIGNED, JSON.stringify(s));
  assert.equal(taughtMeaning('054'), UNASSIGNED);
  assert.equal(taughtMeaning('7.0'), UNASSIGNED);
  assert.equal(taughtMeaning(43), UNASSIGNED); // not exact text
  assert.equal(taughtMeaning('343'), UNASSIGNED);
});
test('exact-key: inherited Object names are not taught meanings', () => {
  for (const s of ['constructor', '__proto__', 'toString', 'hasOwnProperty'])
    assert.equal(taughtMeaning(s), UNASSIGNED, s);
});
test('exact-key: indexes keep lookalike and prototype keys distinct', () => {
  const ix = buildIndexes([
    { exact: '043' }, { exact: '43' }, { exact: '__proto__' }, { exact: 'constructor' },
  ]);
  assert.deepEqual(ix.numeric['043'], [0]);
  assert.deepEqual(ix.numeric['43'], [1]);
  assert.ok(Object.hasOwn(ix.literal, '__proto__'));
  assert.deepEqual(ix.literal['__proto__'], [2]);
  assert.deepEqual(ix.literal['constructor'], [3]);
});
