import test from "node:test"; import assert from "node:assert/strict"; import {toyApiBrainCatalog} from "../toy-api-brain-catalog.mjs";
test("100 unique https links",()=>{assert.equal(toyApiBrainCatalog.length,100);assert.equal(new Set(toyApiBrainCatalog.map(x=>x.url)).size,100);assert.ok(toyApiBrainCatalog.every(x=>x.url.startsWith("http")));});
test("primary and neuromorphic present",()=>{const c=toyApiBrainCatalog.map(x=>x.category);assert.ok(c.filter(x=>x==="primary-older-ai").length>=15);assert.ok(c.filter(x=>x==="neuromorphic-snn").length>=15);});
test("SNN LIF STDP AER terms",()=>{const s=JSON.stringify(toyApiBrainCatalog);for(const t of ["LIF","STDP","AER","TrueNorth","Loihi"])assert.ok(s.includes(t),t);});
test("no signup scraping instruction",()=>{assert.ok(!JSON.stringify(toyApiBrainCatalog).toLowerCase().includes("scrape"));});
