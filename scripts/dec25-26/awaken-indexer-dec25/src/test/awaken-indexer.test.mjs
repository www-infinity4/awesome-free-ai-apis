import { test } from 'node:test';
import assert from 'node:assert/strict';
import { AWAKEN_INPUTS, analyzeSequence, buildIndexes, literalSearch, wildcardSearch, runExperiment, stripAsterisks } from '../awaken-indexer.mjs';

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
