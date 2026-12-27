const encoder = new TextEncoder();

export async function maskedWalletId(id, secret) {
    if (typeof id !== 'string' || !id ||
        typeof secret !== 'string' ||
        encoder.encode(secret).length < 32) {
        throw Error('wallet_mask_unavailable');
    }

    const key = await crypto.subtle.importKey(
        'raw',
        encoder.encode(secret),
        {name:'HMAC', hash:'SHA-256'},
        false,
        ['sign']
    );

    const signature = await crypto.subtle.sign(
        'HMAC',
        key,
        encoder.encode('infinity-wallet-v1:' + id)
    );

    return 'iw_' + Array.from(
        new Uint8Array(signature),
        b => b.toString(16).padStart(2,'0')
    ).join('').slice(0,40);
}

export function eligibility(r) {
    if (!r || r.verified !== true)
        return 'invalid';

    if (r.moderation === 'blocked')
        return 'invalid';

    if (r.moderation !== 'allowed')
        return 'pending';

    if (r.measurable !== true ||
        !Number.isSafeInteger(r.amount) ||
        r.amount <= 0)
        return 'null';

    return 'valid';
}

export function canTransfer(r) {
    return ['GITS','BUBBLE_BIT'].includes(r?.asset)
        && eligibility(r) === 'valid';
}

export function publicReceipt(r) {
    const status = ['GITS','BUBBLE_BIT'].includes(r?.asset)
        ? eligibility(r)
        : 'invalid';

    return {
        asset: ['GITS','BUBBLE_BIT'].includes(r?.asset)
            ? r.asset : null,
        amount: status === 'valid' ? r.amount : 0,
        eligibility: status
    };
}
