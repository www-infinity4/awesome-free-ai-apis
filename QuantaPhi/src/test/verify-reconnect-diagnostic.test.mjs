import test from 'node:test';import assert from 'node:assert';
import {classifyReconnect,handlerWired} from '../verify-reconnect-diagnostic.mjs';
test('handler wired',()=>assert.equal(handlerWired,true));
test('credentials',()=>assert.equal(classifyReconnect({stage:'verify-existing',status:400}).kind,'credentials'));
test('ledger server',()=>assert.equal(classifyReconnect({stage:'verify-existing',status:500}).kind,'ledger-server'));
test('bootstrap',()=>assert.equal(classifyReconnect({stage:'bootstrap',status:503}).kind,'ledger-enroll'));
test('no credential',()=>assert.equal(classifyReconnect({error:'verified_wallet_required'}).kind,'no-device-credential'));
