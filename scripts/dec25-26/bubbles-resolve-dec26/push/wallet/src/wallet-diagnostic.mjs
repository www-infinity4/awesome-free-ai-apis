// Wallet / owner-auth diagnostic core — Dec 26 fix packet. NOT deployed.
// No secrets: this module never accepts, stores, or echoes a password/token.
// It only classifies {stage,status,error} and enumerates why a Bubble Bit
// context silently dropped, so the UI / logs can show the exact blocker.
//
// Invariants preserved (Kris direction):
//  - No new wallet is ever created by a repair step.
//  - No record reassignment / rebind without Kris's exact approval.
//  - GITs are owner-only through Bubbles: credit recipient must be the
//    pre-bound owner recipient; a different wallet user is "not-linked",
//    never a new recipient.

const SAFE_CODE = /^[a-z0-9][a-z0-9._-]{0,63}$/i;
const SECRET_SHAPE = /(?:sq_|rb_|rd_|wrc_|gh[pousr]_|sk-)[A-Za-z0-9_-]{8,}|Bearer\s+\S+|[a-f0-9]{64,}/gi;

export function safeErrorCode(error) {
  if (typeof error !== 'string') return 'unknown_error';
  const code = error.trim();
  if (!SAFE_CODE.test(code) || SECRET_SHAPE.test(code)) { SECRET_SHAPE.lastIndex = 0; return 'unknown_error'; }
  SECRET_SHAPE.lastIndex = 0;
  return code;
}

export function redactSecrets(text) {
  return String(text ?? '').replace(SECRET_SHAPE, '[redacted]');
}

// THE BUG this fixes: wallet-recovery.html api() threw
//   Error(payload.message || payload.error || 'Cloud request failed ('+status+')')
// so when the server sent both, payload.error (the machine code) was dropped,
// and no stage was attached. The catch then showed only free text + a suffix,
// making credentials vs ledger-server vs enrollment indistinguishable.
// Use apiError() instead: stage + status + error code all survive.
export function apiError(stage, status, payload = {}) {
  const code = safeErrorCode(payload.error);
  const message = redactSecrets(payload.message || code);
  const err = new Error(message);
  err.stage = stage; err.status = status; err.code = code;
  err.diagnostic = formatDiagnostic({ stage, status, error: code });
  return err;
}

export function formatDiagnostic({ stage, status, error } = {}) {
  const s = SAFE_CODE.test(String(stage || '')) ? stage : 'unknown-stage';
  const st = Number.isInteger(status) ? status : 'no-status';
  return `stage=${s} status=${st} error=${safeErrorCode(error)}`;
}

// Extends src/verify-reconnect-diagnostic.mjs (#2374, merged e2e342a4),
// which covered only verify-existing 400/5xx, bootstrap 5xx, and
// verified_wallet_required. Everything else fell into "unknown".
export function classifyReconnect({ stage, status, error } = {}) {
  const code = safeErrorCode(error);
  if (code === 'verified_wallet_required')
    return { kind: 'no-device-credential', action: 'reconnect existing wallet in same browser/APK storage; do not create wallet' };
  if (stage === 'owner-session' && code === 'wallet_connection_required')
    return { kind: 'no-wallet', action: 'no sq_ device credential reached Brain; recover existing Unified Wallet sign-in, no new wallet' };
  if (stage === 'owner-session' && (code === 'wallet_not_verified' || status === 403))
    return { kind: 'not-linked', action: 'wallet user != pre-bound bot-work-recipient; server-side check, rebind only with Kris exact approval' };
  if (stage === 'owner-session' && (status >= 500 || status === 429))
    return { kind: 'brain-unreachable', action: 'retry, then inspect BOT_WALLET binding + deployed Brain version; redeploy only with Kris approval' };
  if (stage === 'verify-existing' && (status === 400 || status === 401 || status === 403))
    return { kind: 'credentials', action: 'exact original username/password, do not create wallet' };
  if (stage === 'verify-existing' && status >= 500)
    return { kind: 'ledger-server', action: 'ledger worker/D1 repair, records unchanged' };
  if (stage === 'bootstrap' && status >= 500)
    return { kind: 'ledger-enroll', action: 'device enrollment repair, do not reassign records' };
  if (stage === 'bootstrap' && status >= 400)
    return { kind: 'enroll-rejected', action: 'capture stage/status/error only; check username/device-token shape, do not create wallet' };
  if (status === 429)
    return { kind: 'rate-limited', action: 'wait and retry once; do not resubmit credentials repeatedly' };
  if (status === undefined || status === null)
    return { kind: 'network', action: 'no response reached UI (timeout/offline/CORS); retry on same browser, capture stage only' };
  return { kind: 'unknown', action: 'capture stage/status/error only, never password/token' };
}

// Why bubble_bit_credits stays 0 while flags are ON: every gate in
// workers/infinity-brain-clock/iteration-credit.mjs returns a bare null /
// pending with no reason. This enumerates those exact gates, in order,
// WITHOUT changing any credit rule. Wire it as an optional onDrop(reason)
// callback (see PATCH.md) so behavior is identical, only visibility changes.
export function bitContextDropReason(input = {}) {
  const {
    bitsEnabled, ownerHashValid, sessionIdValid, queryValid,
    walletToken, // undefined is meaningful: see below
    botWalletBound, identityOk, recipientId,
    boundRecipientId, contextAgeMs, criteriaMatch, sessionMatch,
    tool, botWorkSecretPresent,
  } = input;
  if (bitsEnabled !== true) return 'flags_off';
  if (!ownerHashValid) return 'owner_hash_missing';
  if (!sessionIdValid || !queryValid) return 'session_or_query_invalid';
  // captureSubmittedBitContext: `body.walletToken===undefined` -> null.
  // This is the 500ms client race: token not yet resolved => no context,
  // no credit, no error anywhere. Distinct from a malformed token.
  if (walletToken === undefined) return 'wallet_token_not_sent';
  if (typeof walletToken !== 'string' || !/^sq_[A-Za-z0-9_-]{32,180}$/.test(walletToken))
    return 'wallet_token_malformed';
  if (!botWalletBound) return 'bot_wallet_binding_missing';
  if (!identityOk) return 'wallet_identity_rejected';
  if (typeof recipientId !== 'string' || !recipientId || recipientId.length > 200)
    return 'recipient_missing';
  // GITs owner-only: a verified wallet that is not the bound owner
  // recipient must not become the recipient by being present.
  if (boundRecipientId && recipientId !== boundRecipientId) return 'not_linked_owner_only';
  if (Number.isFinite(contextAgeMs) && contextAgeMs > 30 * 60 * 1000)
    return 'context_expired_30m';
  if (sessionMatch === false) return 'session_mismatch';
  if (criteriaMatch === false) return 'criteria_mismatch';
  const creditable = ['github.read_file', 'github.read_repository', 'github.search', 'github.commit', 'github.workflow_checks'];
  if (tool && !creditable.includes(tool)) return 'tool_not_creditable';
  if (botWorkSecretPresent === false) return 'bot_work_secret_missing';
  return null; // no drop: context should form / credit should deliver
}

export const DROP_ACTIONS = {
  flags_off: 'set BUBBLE_BITS_ENABLED=1 / GITS_ENABLED=1 on Brain + unified-wallet (deploy approval)',
  owner_hash_missing: 'WRITER_OWNER_HASH binding missing/malformed on Brain worker',
  session_or_query_invalid: 'client session/query shape; capture session presence only',
  wallet_token_not_sent: 'client sent no walletToken (500ms race / signed-out storage); await bridge resolveDeviceToken before submit, recover existing wallet',
  wallet_token_malformed: 'stored credential is not sq_ shape; recover existing wallet in same storage, no new wallet',
  bot_wallet_binding_missing: 'BOT_WALLET service binding missing on Brain worker',
  wallet_identity_rejected: 'unified-wallet identity endpoint rejected sq_ credential; check wallet user vs bound recipient',
  recipient_missing: 'no bot-work-recipient bound and no verified wallet user; owner sign-in first',
  not_linked_owner_only: 'GITs owner-only: wallet user != bound owner recipient; rebind only with Kris exact approval, never reassign',
  context_expired_30m: 'bitContext older than 30 minutes; fresh owner turn required, do not renew by replay',
  session_mismatch: 'bitContext session != execution session',
  criteria_mismatch: 'criteria hash / submittedMessageId mismatch; proof not bound to this turn',
  tool_not_creditable: 'operation tool not in creditable set; receipt only, amount 0 by design',
  bot_work_secret_missing: 'BOT_WORK_SECRET missing on Brain; credit stays pending in retry queue',
};
