import { test } from "node:test";
import assert from "node:assert/strict";
import { openLocalStore, WORKLOAD_TEMPLATES } from "../brain-local-sqlite.mjs";

test("opens, seeds blue templates, verifies integrity (pink)", () => {
  const s = openLocalStore();
  assert.equal(s.ok, true);
  const v = s.verify();
  assert.equal(v.ok, true);
  assert.equal(v.counts.blue, WORKLOAD_TEMPLATES.length);
  s.close();
});

test("put/get roundtrip, owner-scoped", () => {
  const s = openLocalStore();
  assert.equal(s.put("bubbles-memory", "kris", "fact1", { text: "43 fights meth" }).ok, true);
  const got = s.get("bubbles-memory", "kris", "fact1");
  assert.equal(got.ok, true);
  assert.equal(got.data.text, "43 fights meth");
  assert.equal(s.get("bubbles-memory", "someone-else", "fact1").ok, false);
  s.close();
});

test("purple rejects unknown workload, no template invented", () => {
  const s = openLocalStore();
  const r = s.put("not-a-workload", "kris", "k", {});
  assert.equal(r.ok, false);
  assert.match(r.reason, /purple/);
  s.close();
});

test("dedupe by hash, update on change", () => {
  const s = openLocalStore();
  assert.equal(s.put("news-phi-feed", "kris", "a", { n: 1 }).deduped, false);
  assert.equal(s.put("news-phi-feed", "kris", "a", { n: 1 }).deduped, true);
  assert.equal(s.put("news-phi-feed", "kris", "a", { n: 2 }).deduped, false);
  assert.equal(s.get("news-phi-feed", "kris", "a").data.n, 2);
  s.close();
});

test("D1 export import: chunked, deduped, failures ticketed (green)", () => {
  const s = openLocalStore();
  const rows = [
    { key: "r1", data: { v: 1 } },
    { key: "r2", data: { v: 2 } },
    { key: "r1", data: { v: 1 } },
    { nope: true },
  ];
  const r = s.importRows("bubbles-memory", "kris", rows, 2);
  assert.equal(r.imported, 2);
  assert.equal(r.deduped, 1);
  assert.equal(r.failed, 1);
  assert.equal(s.tickets().length, 1);
  assert.deepEqual(s.list("bubbles-memory", "kris").keys, ["r1", "r2"]);
  s.close();
});

test("forget deletes only owner's record; export roundtrips", () => {
  const s = openLocalStore();
  s.put("quantaphi-quick-card-publisher", "kris", "card1", { title: "Bullet" });
  const exported = s.exportRows("quantaphi-quick-card-publisher", "kris");
  assert.equal(exported.length, 1);
  assert.equal(s.forget("quantaphi-quick-card-publisher", "kris", "card1").deleted, 1);
  assert.equal(s.get("quantaphi-quick-card-publisher", "kris", "card1").ok, false);
  const s2 = openLocalStore();
  assert.equal(s2.importRows("quantaphi-quick-card-publisher", "kris", exported).imported, 1);
  s.close(); s2.close();
});

test("orange catches tampered yellow data", () => {
  const s = openLocalStore();
  s.put("bubbles-tools", "kris", "run1", { ok: true });
  s.db.prepare("UPDATE records_yellow SET data_json=? WHERE key=?").run('{"ok":false}', "run1");
  const r = s.get("bubbles-tools", "kris", "run1");
  assert.equal(r.ok, false);
  assert.match(r.reason, /orange/);
  s.close();
});
