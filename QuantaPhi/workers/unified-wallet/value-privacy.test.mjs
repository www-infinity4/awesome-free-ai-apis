import test from 'node:test';
import assert from 'node:assert/strict';

import {
    maskedWalletId,
    eligibility,
    canTransfer,
    publicReceipt
} from './value-privacy.mjs';

const valid = {
    asset: 'BUBBLE_BIT',
    verified: true,
    moderation: 'allowed',
    measurable: true,
    amount: 1
};

test('Eligible contribution', () => {
    assert.equal(eligibility(valid), 'valid');
    assert.equal(canTransfer(valid), true);
});

test('Prohibited content blocked', () => {
    assert.equal(eligibility({
        ...valid, moderation: 'blocked'
    }), 'invalid');
});

test('Unmeasurable contribution blocked', () => {
    assert.equal(eligibility({
        ...valid, measurable: false
    }), 'null');
});

test('Missing moderation remains pending', () => {
    assert.equal(eligibility({
        ...valid, moderation: undefined
    }), 'pending');
});

test('Unverified contribution blocked', () => {
    assert.equal(canTransfer({
        ...valid, verified: false
    }), false);
});

test('Wallet masking separates accounts', async () => {
    const key = 'a'.repeat(64);
    const a = await maskedWalletId('account-a', key);
    const b = await maskedWalletId('account-b', key);

    assert.notEqual(a, b);
    assert.equal(a, await maskedWalletId('account-a', key));
    assert.equal(a.includes('account-a'), false);
});

test('Public receipt exposes no creator identity', () => {
    const result = publicReceipt({
        ...valid,
        userId: 'private-account',
        email: 'private@example.invalid',
        goal: 'Private conversation',
        receiptId: 'private-receipt',
        walletId: 'private-wallet',
        asset: 'BUBBLE_BIT'
    });

    assert.deepEqual(result, {
        asset: 'BUBBLE_BIT',
        amount: 1,
        eligibility: 'valid'
    });
});

test('Invalid production has zero transferable value', () => {
    assert.equal(publicReceipt({
        ...valid,
        moderation: 'blocked',
        asset: 'BUBBLE_BIT'
    }).amount, 0);
});
