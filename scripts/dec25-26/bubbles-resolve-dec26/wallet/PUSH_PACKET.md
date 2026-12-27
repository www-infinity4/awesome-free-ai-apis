# Wallet / owner-auth fix packet — Dec 26. NOT merged, NOT deployed, no spend, no secrets.

## Exact blocker (three stacked, all verified in code read 2026-12-26)
1. **UI hides the fault** — `wallet-recovery.html` (main, sha 663cca3f) `api()`
   throws `payload.message || payload.error`, dropping the machine error code
   and attaching no stage; signin catch shows free text only. Classifier
   #2374 (`e2e342a4`, src/verify-reconnect-diagnostic.mjs) merged but was
   never wired into this UI, and covers only 4 cases. So Kris's tap cannot
   distinguish credentials / ledger-server / enrollment / no-credential.
   `finishBrainRecovery` also labels every /owner/session failure
   "different verified wallet identity", including wallet_connection_required.
2. **No verified device credential reaches Brain** — Brain alive, BOT_WALLET
   binding present (Dec 24), `/owner/session` → `wallet_connection_required`;
   connections downstream throw `verified_wallet_required`. One of: sq_
   credential missing in that browser/APK storage, wallet user != pre-bound
   bot-work-recipient, identity service rejecting. Indistinguishable until (1).
3. **Issuance drops silently → bubble_bit_credits 0 despite flags ON** —
   `workers/infinity-brain-clock/iteration-credit.mjs`: every gate returns
   bare null/pending (flags, owner hash, `walletToken===undefined` in
   captureSubmittedBitContext = client 500ms race / signed-out storage,
   malformed sq_, BOT_WALLET missing, identity rejected, recipient missing,
   30-min context expiry, session/criteria mismatch, non-creditable tool,
   BOT_WORK_SECRET missing in deliverBitCredit). No reason is logged anywhere.

## This packet
- `src/wallet-diagnostic.mjs` (8276B, sha256 85dd8fdc…2101): apiError()
  preserving stage/status/code, secret redaction, extended classifyReconnect
  (owner-session no-wallet/not-linked/unreachable, bootstrap 4xx, network),
  bitContextDropReason() enumerating every silent gate + DROP_ACTIONS.
  Invariants: no new wallet, no reassignment/rebind without Kris exact
  approval, GITs owner-only (other wallet user = not_linked_owner_only).
- `src/test/wallet-diagnostic.test.mjs` (3560B, bc1dc155…5a01): **11/11 pass**
  (`node --test`, 2026-12-26), incl. legacy #2374 cases unchanged.
- `PATCH.md` (3328B, 97e9fb17…e970f): exact drop-in wiring for
  wallet-recovery.html, finishBrainRecovery/robot-brain-owner.js,
  iteration-credit.mjs onDrop reasons (behavior-preserving), client race fix,
  and 5-step acceptance ending in credits row >0 + five-day GPT receipt.

## Next single step
Approve push of this packet + PATCH wiring (one PR), deploy separately,
Kris one tap captures `[stage=… status=… error=…]`, then fix by kind.
Until owner verified + tool receipt + credits row: not fixed, not live.
