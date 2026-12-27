// Bubbles Brain memory adapter — wire #2 (mem0), phone-local first.
// No network, no secrets here: a mem0 client is injected by the caller only
// when Kris enables it. Default store is in-memory/local so Bubbles keeps
// working offline on the phone; every record is owner-scoped and deletable.
export function createBrainMemory({ mem0 = null, ownerId = "owner" } = {}) {
  const local = new Map(); // id -> {id, ownerId, text, tags, ts}
  let seq = 0;
  const mine = (r) => r && r.ownerId === ownerId;
  return {
    async remember(text, tags = []) {
      if (!text || !String(text).trim()) return { ok: false, reason: "empty" };
      const rec = { id: `m${++seq}`, ownerId, text: String(text), tags: [...tags], ts: Date.now() };
      local.set(rec.id, rec);
      let synced = false;
      if (mem0?.add) { try { await mem0.add(rec.text, { user_id: ownerId, metadata: { tags: rec.tags, local_id: rec.id } }); synced = true; } catch { synced = false; } }
      return { ok: true, id: rec.id, synced };
    },
    async recall(query, limit = 8) {
      const q = String(query || "").toLowerCase();
      const hits = [...local.values()].filter(mine)
        .filter(r => !q || r.text.toLowerCase().includes(q) || r.tags.some(t => t.toLowerCase().includes(q)))
        .sort((a, b) => b.ts - a.ts).slice(0, Math.min(limit, 50));
      return hits.map(({ id, text, tags, ts }) => ({ id, text, tags, ts }));
    },
    async forget(id) { const r = local.get(id); if (!mine(r)) return { ok: false, reason: "not_found_or_not_owner" }; local.delete(id); return { ok: true }; },
    async forgetAll() { let n = 0; for (const [id, r] of local) if (mine(r)) { local.delete(id); n++; } return { ok: true, removed: n }; },
    count() { return [...local.values()].filter(mine).length; },
  };
}
