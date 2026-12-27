import { test } from "node:test";
import assert from "node:assert/strict";
import { isVideoId, facadeModel, activate, facadeHtml } from "../lite-youtube.mjs";

test("validates ids", () => {
  assert.equal(isVideoId("8-r-V0uK4u0"), true);
  assert.equal(isVideoId("bad"), false);
  assert.equal(isVideoId(""), false);
});
test("facade loads no iframe", () => {
  const m = facadeModel("aDdOnl0bHO4", "One Of Us");
  assert.equal(m.ok, true);
  assert.equal(m.iframe, null);
  assert.match(m.thumbnail, /aDdOnl0bHO4/);
});
test("activate gives nocookie autoplay src", () => {
  const a = activate("8-r-V0uK4u0");
  assert.match(a.src, /youtube-nocookie\.com\/embed\/8-r-V0uK4u0/);
  assert.match(a.src, /autoplay=1/);
});
test("bad id rejected everywhere", () => {
  assert.equal(facadeModel("x").ok, false);
  assert.equal(activate("x").ok, false);
  assert.equal(facadeHtml("x"), "");
});
test("html escapes title, no iframe tag", () => {
  const h = facadeHtml("8-r-V0uK4u0", '"><script>');
  assert.doesNotMatch(h, /<iframe/);
  assert.doesNotMatch(h, /<script>/);
  assert.match(h, /data-video-id="8-r-V0uK4u0"/);
});
