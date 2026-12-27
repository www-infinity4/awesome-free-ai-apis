import test from 'node:test';
import assert from 'node:assert/strict';
import { classifyReconnect, formatDiagnostic, apiError, safeErrorCode, redactSecrets, bitContextDropReason, DROP_ACTIONS } from '../wallet-diagnostic.mjs';

test('apiError preserves stage/status/code that old api() dropped', () => {
  const e = apiError('verify-existing', 400, { error: 'invalid_credentials', message: 'Nope' });
  assert.equal(e.stage, 'verify-existing'); assert.equal(e.status, 400); assert.equal(e.code, 'invalid_credentials');
  assert.equal(e.diagnostic, 'stage=verify-existing status=400 error=invalid_credentials');
});
test('diagnostic never echoes secrets', () => {
  assert.equal(safeErrorCode('sq_abcdefghijklmnopqrstuvwxyz0123456789'), 'unknown_error');
  assert.match(redactSecrets('Bearer abcdefghij sq_abcdefghijklmnopqrstuvwxyz'), /redacted/);
  assert.doesNotMatch(formatDiagnostic({ stage: 'x', status: 401, error: 'rb_' + 'a'.repeat(64) }), /rb_/);
});
test('owner-session wallet_connection_required = no-wallet, no new wallet', () => {
  const r = classifyReconnect({ stage: 'owner-session', status: 404, error: 'wallet_connection_required' });
  assert.equal(r.kind, 'no-wallet'); assert.match(r.action, /no new wallet/);
});
test('owner-session not-linked requires exact approval to rebind', () => {
  const r = classifyReconnect({ stage: 'owner-session', status: 403, error: 'wallet_not_verified' });
  assert.equal(r.kind, 'not-linked'); assert.match(r.action, /exact approval/);
});
test('legacy #2374 cases still classify same', () => {
  assert.equal(classifyReconnect({ stage: 'verify-existing', status: 400 }).kind, 'credentials');
  assert.equal(classifyReconnect({ stage: 'verify-existing', status: 500 }).kind, 'ledger-server');
  assert.equal(classifyReconnect({ stage: 'bootstrap', status: 503 }).kind, 'ledger-enroll');
  assert.equal(classifyReconnect({ error: 'verified_wallet_required' }).kind, 'no-device-credential');
});
test('bootstrap 4xx and network no longer unknown', () => {
  assert.equal(classifyReconnect({ stage: 'bootstrap', status: 400, error: 'invalid_username' }).kind, 'enroll-rejected');
  assert.equal(classifyReconnect({ stage: 'verify-existing' }).kind, 'network');
});
const ok = { bitsEnabled: true, ownerHashValid: true, sessionIdValid: true, queryValid: true,
  walletToken: 'sq_' + 'a'.repeat(40), botWalletBound: true, identityOk: true,
  recipientId: 'owner1', boundRecipientId: 'owner1', contextAgeMs: 1000,
  criteriaMatch: true, sessionMatch: true, tool: 'github.commit', botWorkSecretPresent: true };
test('healthy chain: no drop', () => assert.equal(bitContextDropReason(ok), null));
test('flags on but token not sent (500ms race) is named', () =>
  assert.equal(bitContextDropReason({ ...ok, walletToken: undefined }), 'wallet_token_not_sent'));
test('GITs owner-only: other wallet user never becomes recipient', () =>
  assert.equal(bitContextDropReason({ ...ok, recipientId: 'someone-else' }), 'not_linked_owner_only'));
test('expired 30m context, identity rejected, tool not creditable', () => {
  assert.equal(bitContextDropReason({ ...ok, contextAgeMs: 31 * 60 * 1000 }), 'context_expired_30m');
  assert.equal(bitContextDropReason({ ...ok, identityOk: false }), 'wallet_identity_rejected');
  assert.equal(bitContextDropReason({ ...ok, tool: 'github.create_pr' }), 'tool_not_creditable');
});
test('every drop reason has a repair action', () => {
  for (const r of ['flags_off','wallet_token_not_sent','not_linked_owner_only','bot_work_secret_missing'])
    assert.ok(DROP_ACTIONS[r], r);
});
