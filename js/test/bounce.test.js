import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import explain, { shouldRemove } from "../index.js";

const data = JSON.parse(readFileSync(new URL("../bounces.json", import.meta.url)));
const cases = JSON.parse(readFileSync(new URL("../../data/cases.json", import.meta.url)));

test("every real provider message maps to its own page", () => {
  for (const c of data.codes) {
    for (const m of c.examples) {
      const r = explain(m);
      assert.ok(r, m);
      assert.ok(r.enhanced === c.enhanced || c.also.includes(r.enhanced), `${m} -> ${r.enhanced}, expected ${c.enhanced}`);
      // A 4xx reply is temporary even when it shares a page with its 5xx form.
      assert.equal(r.kind, /^\D*4\d\d[\s-]/.test(m) ? "soft" : c.kind, m);
      assert.match(r.url, /^https:\/\/mailvetted\.com\/bounce-codes\//);
    }
  }
});

test("shared cases", () => {
  for (const [msg, exp] of cases) {
    const r = explain(msg);
    if (exp === null) { assert.equal(r, null, msg); continue; }
    for (const [k, v] of Object.entries(exp)) assert.equal(r[k], v, `${msg}: ${k}`);
  }
});

test("turkish text and shouldRemove", () => {
  assert.match(explain("550 5.1.1 user unknown", { lang: "tr" }).url, /lang=tr/);
  assert.equal(shouldRemove("550 5.1.1 user unknown"), true);
  assert.equal(shouldRemove("421 4.7.0 try again later"), false);
});

test("js copy of the data equals the shared data", () => {
  assert.deepEqual(data, JSON.parse(readFileSync(new URL("../../data/bounces.json", import.meta.url))));
});
