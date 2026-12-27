import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';

test('existing Termux startup extension preserves state and bounds service management', () => {
  const result = spawnSync('python3', ['-m', 'unittest', 'discover', '-s', 'distributed-vault', '-p', 'test_start_all.py', '-v'], {encoding:'utf8', timeout:90000});
  assert.equal(result.status, 0, result.stdout + result.stderr);
  assert.match(result.stderr, /OK/);
});

test('Termux update cart pins the three reviewed source files by content hash', () => {
  const cart = readFileSync(new URL('../scripts/C13B0-START-ALL-UPDATE.sh',import.meta.url),'utf8');
  for (const name of ['start-all.py','local-workloads.py','install-start-all.py']) {
    const bytes = readFileSync(new URL('../distributed-vault/'+name,import.meta.url));
    assert.ok(cart.includes(createHash('sha256').update(bytes).digest('hex')+' '+name),name);
  }
  assert.doesNotMatch(cart,/npm |pkg install|--all|token=/);
});
