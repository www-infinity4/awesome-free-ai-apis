// ShopPhi Medusa adapter (Kris wire #5) — phone-local contract only.
// Medusa backend injected by caller when Kris enables it; no network,
// no checkout, no payment, no secrets in this module. Enterprise excluded.
export function createShopPhi({ medusa = null, ownerId = null } = {}) {
  const cart = [];
  return {
    status() { return medusa ? 'medusa-connected' : 'offline-local'; },
    addItem(item) {
      if (!item || !item.id || !item.title) return { ok: false, reason: 'item id+title required' };
      if (!item.rightsCleared) return { ok: false, reason: 'merchant rights not cleared' };
      cart.push({ id: String(item.id), title: String(item.title), price: Number(item.price) || 0, paid: !!item.paid });
      return { ok: true, count: cart.length };
    },
    listCart() { return cart.map(i => ({ ...i, label: i.paid ? 'Paid ad' : 'Listing' })); },
    total() { return cart.reduce((s, i) => s + i.price, 0); },
    checkout() {
      if (!ownerId) return { ok: false, reason: 'owner approval required, no fake checkout' };
      if (!medusa) return { ok: false, reason: 'Medusa backend not connected, cart held locally' };
      return { ok: false, reason: 'checkout wiring owed, no charge made' };
    },
    clear() { cart.length = 0; return { ok: true }; },
  };
}
