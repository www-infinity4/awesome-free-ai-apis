// Reproduce Awaken exact-key regression against a given module path.
// Usage: node repro_awaken.mjs [path-to-awaken-indexer.mjs]
// Default: original Dec 25 packet (expected FAIL). Point at this packet's
// src/awaken-indexer.mjs to see PASS. Exit 0 = exact-key checks pass.
import { homedir } from 'node:os';
const path = process.argv[2] ??
  `${homedir()}/workspace/proactivity/awaken-indexer-dec25/src/awaken-indexer.mjs`;
const { analyzeSequence } = await import(path);

let failures = 0;
const check = (name, ok, detail) => {
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name} :: ${detail}`);
  if (!ok) failures++;
};
const unassigned = (s) => String(analyzeSequence(s).meaning).startsWith('UNASSIGNED');

check("exact '43' keeps taught meaning",
  analyzeSequence('43').meaning === 'fights meth',
  `meaning=${JSON.stringify(analyzeSequence('43').meaning)}`);
for (const s of ['043', '4.3e1', '43.0', '+43', ' 43', '43 ', '0x2B']) {
  check(`'${s}' does NOT inherit 43=fights meth`, unassigned(s),
    `meaning=${JSON.stringify(analyzeSequence(s).meaning)}`);
}
check("'343' stays UNASSIGNED (not taught)", unassigned('343'),
  `meaning=${JSON.stringify(analyzeSequence('343').meaning)}`);

console.log('RESULT:', failures ? `${failures} FAILURE(S)` : 'ALL PASS');
process.exit(failures ? 1 : 0);
