# Exact wiring patch (apply on approval — nothing merged/deployed by this packet)

Repo: www-infinity4/QuantaPhi, main snapshot read 2026-12-26
(wallet-recovery.html sha 663cca3f…, src/verify-reconnect-diagnostic.mjs from #2374 e2e342a4).

## 1. wallet-recovery.html — surface stage/status/error (the owed UI wiring)
Current `api()` (~line 140) drops the machine code when a message exists and
attaches no stage; signin catch (~line 303) shows free text only:
```js
const error=Error(payload.message||payload.error||'Cloud request failed ('+response.status+')');
error.status=response.status;throw error;
```
Change signature to `api(origin,path,token,body,stage)` and throw:
```js
const error=Error(payload.message||payload.error||'Cloud request failed ('+response.status+')');
error.status=response.status;error.stage=stage;
error.code=/^[a-z0-9][a-z0-9._-]{0,63}$/i.test(payload.error||'')?payload.error:'unknown_error';
throw error;
```
Call sites: `api(STAR,'/v1/verify-existing','',{...},'verify-existing')`,
`api(STAR,'/v1/bootstrap','',{...},'bootstrap')` (and scan/identity calls likewise).
Catch: `msg(String(e.message||e)+' [stage='+(e.stage||'?')+' status='+(e.status||'none')+' error='+(e.code||'unknown_error')+'] Existing records were not reassigned.',true)`
Never include password, credentialProof, deviceToken, or recovery code.

## 2. wallet-recovery.html finishBrainRecovery (~line 104)
On `!res.ok` it currently asserts "different verified wallet identity" for
every failure. Branch on `data.error`: `wallet_connection_required` → no-wallet
(recover existing, no new wallet); 403/`wallet_not_verified` → not-linked
(rebind only Kris exact approval); 5xx/429 → brain-unreachable. Append
`[stage=owner-session status=… error=…]`. Same in robot-brain-owner.js
diagnostics (bridge/credential/server/reason already collected — surface reason).

## 3. workers/infinity-brain-clock/iteration-credit.mjs — name silent drops
Behavior-preserving: add optional `onDrop` param (default no-op) to
`captureBitContext`, `captureSubmittedBitContext`, `resolveBitContext`,
`deliverBitCredit`; at each bare `return null`/`return pending`, call
`onDrop('<reason>')` using the reason names in src/wallet-diagnostic.mjs
`bitContextDropReason` / `DROP_ACTIONS`. Log reason only — never token,
criteria text, or userId. No credit rule, recipient, amount, or GITs
owner-only logic changes.

## 4. Client race (wallet_token_not_sent)
Where the Bubbles client sends walletToken+bitContext, await
`bridge.resolveDeviceToken()` (bounded, as robot-brain-owner.js does)
instead of the 500ms race; if still missing, show no-wallet recovery link
rather than submitting a context-less turn that can never credit.

## Acceptance (all required, in order)
1. Kris one tap Verify/Reconnect → diagnostic line captured (stage/status/error only).
2. Fix per kind: credentials→exact original login; ledger-*→worker/D1;
   no-wallet/no-device-credential→recover existing in same storage;
   not-linked→server recipient check, rebind only Kris exact approval.
3. Owner diagnostics `verified` + owner tool receipt.
4. One real GitHub-through-Bubbles action → `bubble_bit_credits` row count >0
   (and GITs confirmed/pending named, owner recipient only).
5. Five-day GPT test receipt. Until 3–5: not fixed, not live.
