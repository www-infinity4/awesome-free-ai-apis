import test from 'node:test';
import assert from 'node:assert/strict';
import {capabilityDirectory, recommendCapabilities, capabilityDirectoryReply, capabilityContextFor} from '../workers/bubbles-tools/capability-directory.mjs';

test('Termux discovery describes the existing native diagnostics without executing them',()=>{
 const env={};
 const items=recommendCapabilities('What tools can check Termux?',env);
 const probe=items.find(item=>item.id==='bubbles.termux_probe');
 assert.ok(probe);
 assert.equal(probe.scope,'client-only');
 assert.equal(probe.status,'client_runtime_unverified');
 assert.equal(probe.executionVerified,false);
 assert.match(probe.description,/native approval dialog/);
 assert.match(probe.description,/not remote arbitrary shell access/);
 assert.match(capabilityContextFor('Termux',env),/matching callback/);
});

test('Cloud browser discovery locates the existing owner adapter without granting access',()=>{
 const items=recommendCapabilities('What tools can inspect the cloud browser?',{});
 const browser=items.find(item=>item.id==='bubbles.cloud_browser');
 assert.ok(browser);
 assert.equal(browser.scope,'owner-only');
 assert.equal(browser.status,'owner_adapter_not_configured');
 assert.equal(browser.executionVerified,false);
 assert.equal(capabilityDirectory({BRAIN:{}}).find(item=>item.id==='bubbles.cloud_browser').status,'owner_authorization_required');
});

test('Combined guidance preserves local approval and real receipts',()=>{
 const reply=capabilityDirectoryReply({},'Which tools can check Termux and inspect the cloud browser?');
 assert.match(reply,/check termux python/);
 assert.match(reply,/approve the fixed code locally/);
 assert.match(reply,/read the cloud browser/);
 assert.match(reply,/matching execution receipt/);
 assert.match(reply,/not a completed tool invocation/);
 assert.match(reply,/Neither tool grants arbitrary shell execution/);
});
