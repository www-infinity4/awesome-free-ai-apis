import test from 'node:test';
import assert from 'node:assert/strict';

import {
    publicReceipt
} from './value-privacy.mjs';

const base = {
    verified: true,
    moderation: 'allowed',
    measurable: true,
    amount: 1
};

test('Unsupported assets cannot expose transferable value', () => {
    for (const asset of [
        'UNKNOWN', 'STARCOIN', null, undefined
    ]) {
        const r = publicReceipt({...base, asset});
        assert.equal(r.amount, 0);
        assert.equal(r.eligibility, 'invalid');
    }
});

test('Supported assets preserve valid value', () => {
    for (const asset of ['GITS', 'BUBBLE_BIT']) {
        const r = publicReceipt({...base, asset});
        assert.equal(r.amount, 1);
        assert.equal(r.eligibility, 'valid');
    }
});

import {canTransfer} from './value-privacy.mjs';

test('Transfer guard rejects unsupported assets', () => {
    for (const asset of ['UNKNOWN', 'STARCOIN', null, undefined]) {
        assert.equal(canTransfer({...base, asset}), false);
    }
});

test('Transfer guard accepts eligible supported assets', () => {
    for (const asset of ['GITS', 'BUBBLE_BIT']) {
        assert.equal(canTransfer({...base, asset}), true);
    }
});
