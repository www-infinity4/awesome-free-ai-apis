import assert from 'node:assert/strict';
import { test } from 'node:test';
import { buildCompleteMeBrief } from '../avatar-ai-core.mjs';
import { completeMeCommand } from '../bubbles-complete-me.mjs';

test('Avatar hands only the chosen focus to the actual Complete Me parser', () => {
  const goal = 'Finish the radio player';
  const brief = buildCompleteMeBrief('  Finish the\nradio   player  ');
  assert.equal(brief, 'Complete Me AI — ' + goal);
  assert.deepEqual(completeMeCommand(brief), { goal });
});

test('blank or invalid focus cannot produce a project command', () => {
  for (const input of [undefined, null, 42, '', '   ', {}, '\n']) {
    assert.equal(buildCompleteMeBrief(input), '');
  }
  assert.throws(() => buildCompleteMeBrief('x'.repeat(181)), RangeError);
});
