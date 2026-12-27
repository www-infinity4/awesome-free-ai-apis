#!/usr/bin/env bash
# Run from the repository root. Build tools live outside the checkout.
set -euo pipefail
tools="${1:?pass the path to the build tool bin directory}"
out="${2:?pass a new output directory}"
mkdir "$out"
echo 'Orange | Compile Bubbles, Complete Me, Avatar and Continuity'
for source in bubbles-ai.js bubbles-complete-me.mjs avatar-ai-{card,core}.mjs \
    avatar-esp32-{card,core}.mjs continuity/owner/client-model.mjs \
    workers/bubbles-tools/worker.mjs workers/infinity-brain-clock/worker.js \
    workers/infinity-rogers/worker.js scripts/bubbles-builder/brief.mjs; do
  node --check "$source"
  echo "Checked $source"
done
echo 'Green | Exercise project intake, dependencies, owner boundaries and inference'
node --test test/{avatar-ai-complete-me,avatar-ai-card,avatar-esp32,bubbles-complete-me,brain-owner-work-bridge,continuity-client-model,continuity-cycle,continuity-router,nuance-discovery,bubbles-owner-inference,rogers-watson-text}.test.mjs
echo 'Blue | Bundle the Termux brief and browser modules'
# Use typed options instead of CLI arguments; this also verifies output names.
node --input-type=commonjs - "$tools" "$out" <<'JS'
const path = require('node:path');
const fs = require('node:fs');
const tools = path.resolve(process.argv[2]);
const out = path.resolve(process.argv[3]);
const esbuild = require(path.resolve(tools, '..', 'esbuild'));
async function main() {
  await esbuild.build({
    entryPoints: ['scripts/bubbles-builder/brief.mjs'],
    bundle: true, platform: 'node', format: 'esm',
    outfile: path.join(out, 'brief.mjs'),
  });
  await esbuild.build({
    entryPoints: ['avatar-ai-card.mjs', 'bubbles-complete-me.mjs'],
    bundle: true, platform: 'browser', format: 'esm',
    outExtension: { '.js': '.mjs' }, outdir: out,
  });
  for (const name of ['brief.mjs', 'avatar-ai-card.mjs', 'bubbles-complete-me.mjs']) {
    if (!fs.statSync(path.join(out, name)).size) throw Error('Empty artifact: ' + name);
  }
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
JS
cp avatar-ai-card.css bubbles-complete-me.css "$out/"
echo 'Pink | Format the distribution without rewriting the checkout'
"$tools/prettier" --no-config --no-editorconfig --write "$out"/*.mjs "$out"/*.css
"$tools/prettier" --no-config --no-editorconfig --check "$out"/*.mjs "$out"/*.css
for module in "$out"/*.mjs; do node --check "$module"; done
echo 'Yellow | Verify formatted output against the real command parser'
test "$(node "$out/brief.mjs" 'Finish my radio')" = 'Complete Me AI — Finish my radio'
if node "$out/brief.mjs" '   '; then echo 'Empty focus incorrectly accepted'; exit 1; fi
node --input-type=module - "$out" <<'JS'
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';
const load = name => import(pathToFileURL(resolve(process.argv[2], name)));
const card = await load('avatar-ai-card.mjs');
const project = await load('bubbles-complete-me.mjs');
assert.equal(typeof card.mountAvatarAiCard, 'function');
assert.equal(typeof project.openCompleteMe, 'function');
assert.equal(project.completeMeCommand('Complete Me AI — Finish my radio').goal, 'Finish my radio');
JS
cp scripts/bubbles-builder/README.md "$out/"
git rev-parse HEAD > "$out/source-revision.txt"
(cd "$out" && sha256sum *.mjs *.css README.md source-revision.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
echo 'Orange | Verified package ready. No live dispatch or deployment.'
