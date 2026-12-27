// Bubbles local SQLite replacement for Cloudflare D1 workloads.
// Kris direction Dec 23 19:53: fix D1 issues without Cloudflare, using new
// templates from the color bots and repos created in phone. Phone-first:
// one SQLite file on the phone (Termux/BubblesOS), GitHub as backup copy,
// Cloudflare only for AI. No network, no secrets, no CF calls in this file.
//
// Color-bot template shape (Kris Omni colors, as taught):
//   red    = source bubble (a workload/database being replaced)
//   blue   = template application (schema shape to fill in)
//   yellow = filled record (blue template + real data, exported result)
//   green  = add/extract point: filters records, spits out work tickets
//   purple = verifies blue<->red (import check: right template, right source)
//   orange = verifies yellow<->red (export check: filled data matches source)
//   pink   = investigates red with white methods (audit log, integrity)
//
// Engine: node:sqlite (built into modern Node, zero dependencies). If the
// phone Node lacks it, open() fails with a plain reason, never silently.

import { createHash } from "node:crypto";

let DatabaseSync = null;
try {
  ({ DatabaseSync } = await import("node:sqlite"));
} catch {
  DatabaseSync = null;
}

export const COLOR_TABLES = Object.freeze({
  red: "bubbles_red", // sources: one row per D1 workload replaced
  blue: "templates_blue", // template applications (schema shapes)
  yellow: "records_yellow", // filled records
  green: "tickets_green", // work tickets spat out by green filtering
  pink: "audit_pink", // investigation/audit trail
});

export const WORKLOAD_TEMPLATES = Object.freeze([
  // name = D1 workload from Dec 23 inventory; template = blue shape it fills
  { workload: "bubbles-memory", template: "memory", note: "Brain memory rows; local SQLite replaces D1 reads" },
  { workload: "bubbles-live", template: "live-state", note: "live session/state rows; offline Bubbles fallback" },
  { workload: "bubbles-tools", template: "tool-runs", note: "tool dispatch log; local execution" },
  { workload: "infinity-brain-clock", template: "schedule", note: "scheduled jobs; local scheduler replaces cron worker" },
  { workload: "news-phi-feed", template: "feed-cache", note: "feed items cached locally, refresh when online" },
  { workload: "quantaphi-quick-card-publisher", template: "quick-cards", note: "last verified cards served from phone" },
  { workload: "quantaphi-site-traffic", template: "traffic", note: "analytics deferred/local, no D1 read burn" },
  { workload: "bubbles-cloud-browser", template: "browser-sessions", note: "session state local; user-operated browser" },
]);

const SCHEMA = `
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS bubbles_red (
  id TEXT PRIMARY KEY,
  workload TEXT NOT NULL UNIQUE,
  owner TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS templates_blue (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  fields_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS records_yellow (
  id TEXT PRIMARY KEY,
  red_id TEXT NOT NULL REFERENCES bubbles_red(id),
  blue_id TEXT NOT NULL REFERENCES templates_blue(id),
  owner TEXT NOT NULL,
  key TEXT NOT NULL,
  data_json TEXT NOT NULL,
  hash TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE(red_id, owner, key)
);
CREATE INDEX IF NOT EXISTS idx_yellow_owner ON records_yellow(owner, red_id);
CREATE TABLE IF NOT EXISTS tickets_green (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,
  detail TEXT NOT NULL,
  done INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS audit_pink (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  action TEXT NOT NULL,
  detail TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
`;

function hashOf(text) {
  return createHash("sha256").update(text).digest("hex");
}

export function openLocalStore(path = ":memory:") {
  if (!DatabaseSync) {
    return { ok: false, reason: "node:sqlite unavailable on this Node; use phone Python sqlite3 template instead" };
  }
  const db = new DatabaseSync(path);
  db.exec(SCHEMA);

  const audit = (action, detail) =>
    db.prepare("INSERT INTO audit_pink(action, detail) VALUES(?, ?)").run(action, String(detail));
  const ticket = (kind, detail) =>
    db.prepare("INSERT INTO tickets_green(kind, detail) VALUES(?, ?)").run(kind, String(detail));

  // Seed blue templates + red sources from the workload map (idempotent).
  const seed = db.prepare(
    "INSERT OR IGNORE INTO templates_blue(id, name, fields_json) VALUES(?, ?, ?)"
  );
  for (const w of WORKLOAD_TEMPLATES) {
    seed.run(`blue:${w.template}`, w.template, JSON.stringify({ workload: w.workload, note: w.note }));
  }

  return {
    ok: true,
    db,

    // Purple verifies blue<->red: register a source only against a known template.
    registerSource(workload, owner) {
      const known = WORKLOAD_TEMPLATES.find((w) => w.workload === workload);
      if (!known) return { ok: false, reason: `purple: unknown workload ${workload}, no blue template` };
      const id = `red:${workload}`;
      db.prepare("INSERT OR IGNORE INTO bubbles_red(id, workload, owner) VALUES(?, ?, ?)").run(id, workload, owner);
      audit("register-source", `${workload} owner=${owner} template=${known.template}`);
      return { ok: true, id, template: known.template };
    },

    // Blue filled with data becomes yellow. Owner-scoped, hash-deduped.
    put(workload, owner, key, data) {
      const reg = this.registerSource(workload, owner);
      if (!reg.ok) return reg;
      const json = JSON.stringify(data ?? null);
      const hash = hashOf(json);
      const existing = db
        .prepare("SELECT hash FROM records_yellow WHERE red_id=? AND owner=? AND key=?")
        .get(reg.id, owner, key);
      if (existing && existing.hash === hash) return { ok: true, deduped: true, hash };
      db.prepare(
        `INSERT INTO records_yellow(id, red_id, blue_id, owner, key, data_json, hash, updated_at)
         VALUES(?, ?, ?, ?, ?, ?, ?, datetime('now'))
         ON CONFLICT(red_id, owner, key) DO UPDATE SET data_json=excluded.data_json,
           hash=excluded.hash, updated_at=datetime('now')`
      ).run(`yellow:${workload}:${owner}:${key}`, reg.id, `blue:${reg.template}`, owner, key, json, hash);
      return { ok: true, deduped: false, hash };
    },

    get(workload, owner, key) {
      const row = db
        .prepare("SELECT data_json, hash FROM records_yellow WHERE red_id=? AND owner=? AND key=?")
        .get(`red:${workload}`, owner, key);
      if (!row) return { ok: false, reason: "not found" };
      // Orange verifies yellow<->red: stored hash must match the data.
      if (hashOf(row.data_json) !== row.hash) {
        ticket("orange-mismatch", `${workload}/${key} hash mismatch, investigate`);
        return { ok: false, reason: "orange: hash mismatch, ticket filed" };
      }
      return { ok: true, data: JSON.parse(row.data_json), hash: row.hash };
    },

    // Green add/extract: list keys for a workload, filter, spit tickets for gaps.
    list(workload, owner, prefix = "") {
      const rows = db
        .prepare("SELECT key FROM records_yellow WHERE red_id=? AND owner=? AND key LIKE ? ORDER BY key")
        .all(`red:${workload}`, owner, `${prefix}%`);
      return { ok: true, keys: rows.map((r) => r.key) };
    },

    forget(workload, owner, key) {
      const r = db
        .prepare("DELETE FROM records_yellow WHERE red_id=? AND owner=? AND key=?")
        .run(`red:${workload}`, owner, key);
      audit("forget", `${workload}/${key} owner=${owner} deleted=${r.changes}`);
      return { ok: true, deleted: Number(r.changes) };
    },

    // Import a D1 export (array of {key, data} rows) in chunks, deduped.
    // This is the migration door: export from D1 once, live on phone after.
    importRows(workload, owner, rows, chunkSize = 100) {
      let imported = 0, deduped = 0, failed = 0;
      for (let i = 0; i < rows.length; i += chunkSize) {
        for (const row of rows.slice(i, i + chunkSize)) {
          if (!row || typeof row.key !== "string") { failed++; continue; }
          const r = this.put(workload, owner, row.key, row.data);
          if (!r.ok) failed++;
          else if (r.deduped) deduped++;
          else imported++;
        }
      }
      audit("import", `${workload} imported=${imported} deduped=${deduped} failed=${failed}`);
      if (failed > 0) ticket("import-failures", `${workload}: ${failed} rows failed import`);
      return { ok: failed === 0, imported, deduped, failed };
    },

    exportRows(workload, owner) {
      const rows = db
        .prepare("SELECT key, data_json, hash FROM records_yellow WHERE red_id=? AND owner=? ORDER BY key")
        .all(`red:${workload}`, owner);
      return rows.map((r) => ({ key: r.key, data: JSON.parse(r.data_json), hash: r.hash }));
    },

    // Pink investigates: integrity + counts, plain verdict.
    verify() {
      const integrity = db.prepare("PRAGMA integrity_check").get();
      const counts = {};
      for (const [color, table] of Object.entries(COLOR_TABLES)) {
        counts[color] = Number(db.prepare(`SELECT COUNT(*) AS n FROM ${table}`).get().n);
      }
      const ok = Object.values(integrity)[0] === "ok";
      return { ok, integrity: Object.values(integrity)[0], counts };
    },

    tickets() {
      return db.prepare("SELECT id, kind, detail, done FROM tickets_green ORDER BY id").all();
    },

    close() { db.close(); },
  };
}
