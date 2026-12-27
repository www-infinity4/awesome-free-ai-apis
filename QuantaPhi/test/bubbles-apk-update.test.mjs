import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { apkVerificationMode, parseApk, verifyBuild, verifyUpdate } from '../.github/scripts/verify-bubbles-apk-update.mjs';

const cert = 'ab'.repeat(32);
const badging = (version = 59) => `package: name='org.quantaphi.bubbles.preview5' versionCode='${version}' versionName='0.${version}.0-preview'
sdkVersion:'26'
targetSdkVersion:'35'
native-code: 'armeabi-v7a' 'arm64-v8a'`;
const inspect = (version, signer = cert) => parseApk(badging(version), `Signer #1 certificate SHA-256 digest: ${signer}`, String(version).padStart(64, '0'));
test('accepts a newer Preview5 APK with the published signer and ARM support', () => {
  assert.equal(verifyUpdate(inspect(58), inspect(59), '0.59.0').apk.signerSha256, cert);
});
test('rejects a replacement key instead of requiring users to uninstall', () => {
  assert.throws(() => verifyUpdate(inspect(58), inspect(59, 'cd'.repeat(32)), '0.59.0'), /signer/);
});
test('rejects an unchanged version, downgrade, or wrong configured version', () => {
  for (const version of [57, 58]) assert.throws(() => verifyUpdate(inspect(58), inspect(version), `0.${version}.0`), /versionCode/);
  assert.throws(() => verifyUpdate(inspect(58), inspect(59), '0.60.0'), /versionName/);
});
test('rejects wrong packages, emulator binaries and loss of Android 12 support', () => {
  const previous = inspect(58);
  assert.throws(() => verifyUpdate(previous, { ...inspect(59), packageName: 'org.quantaphi.platinum' }, '0.59.0'), /package/);
  assert.throws(() => verifyUpdate(previous, { ...inspect(59), abis: ['x86_64'] }, '0.59.0'), /ARM/);
  assert.throws(() => verifyUpdate(previous, { ...inspect(59), minSdk: 32 }, '0.59.0'), /Android 12/);
});
test('fails closed on absent or multiple signers and incomplete badging', () => {
  assert.throws(() => parseApk(badging(), '', 'ab'.repeat(32)), /signer/);
  assert.throws(() => parseApk(badging(), `Signer #1 certificate SHA-256 digest: ${cert}\nSigner #2 certificate SHA-256 digest: ${cert}`, 'ab'.repeat(32)), /signer/);
  assert.throws(() => parseApk('', `Signer #1 certificate SHA-256 digest: ${cert}`, 'ab'.repeat(32)), /badging/);
});

test('known Worker-only config receives a build-only receipt without authorizing a same-version release', () => {
  const previous = inspect(63);
  const files = ['workers/bubbles-tools/wrangler.toml', 'workers/infinity-brain-clock/wrangler.toml',
    '.github/workflows/bubbles-android.yml', '.github/scripts/verify-bubbles-apk-update.mjs',
    'test/bubbles-apk-update.test.mjs'];
  assert.equal(apkVerificationMode(files), 'build-only');
  assert.equal(verifyBuild(previous, inspect(63), '0.63.0').status, 'build_only');
  assert.equal(verifyBuild(previous, inspect(64), '0.64.0').status, 'build_only');
  assert.throws(() => verifyUpdate(previous, inspect(63), '0.63.0'), /versionCode/);
  assert.equal(verifyUpdate(previous, inspect(64), '0.64.0').status, 'update_compatible');
});
test('public reader changes only validate the APK and cannot authorize an Android release', () => {
  const paths = ['workers/bubbles-tools/owner-inference.mjs', 'workers/bubbles-tools/mcp.mjs',
    'test/bubbles-owner-inference.test.mjs', 'workers/bubbles-tools/wrangler.toml'];
  assert.equal(apkVerificationMode(paths), 'build-only');
  assert.equal(apkVerificationMode([...paths, 'android/bubbles-overlay/app/build.gradle']), 'release');
  assert.equal(apkVerificationMode([...paths, 'other.js']), 'release');
});

test('server commit replies and their checkpoint do not publish an unchanged APK', () => {
  const paths = ['workers/bubbles-tools/worker.mjs', 'test/bubbles-owner-inference.test.mjs',
    'work/unfinished/TICKET-1907-OWNER-ITERATIONS.md'];
  assert.equal(apkVerificationMode(paths), 'build-only');
  for (const extra of ['android/bubbles-overlay/app/src/main/AndroidManifest.xml',
    'bubbles-native-chat.css', 'workers/bubbles-tools/other.mjs', 'work/unfinished/other.md']) {
    assert.equal(apkVerificationMode([...paths, extra]), 'release');
  }
});

test('unknown or mixed paths stay in release mode and a build still rejects signer changes and downgrades', () => {
  for (const files of [[], ['workers/bubbles-tools/unknown.mjs'], ['android/bubbles-overlay/app/build.gradle'],
    ['workers/bubbles-tools/wrangler.toml', 'android/bubbles-overlay/app/build.gradle']]) {
    assert.equal(apkVerificationMode(files), 'release');
  }
  const previous = inspect(63);
  assert.throws(() => verifyBuild(previous, inspect(62), '0.62.0'), /versionCode/);
  assert.throws(() => verifyBuild(previous, inspect(63, 'cd'.repeat(32)), '0.63.0'), /signer/);
});
test('APK publishing requires both release mode and a strict receipt bound to the artifact and commit', () => {
  const workflow = readFileSync(new URL('../.github/workflows/bubbles-android.yml', import.meta.url), 'utf8');
  const publish = workflow.split('  publish-preview:')[1];
  assert.match(publish, /github.event_name == 'push' && github.ref == 'refs\/heads\/main' && needs.android.outputs.apk_mode == 'release'/);
  assert.match(publish, /receipt.status !== "update_compatible"/);
  assert.match(publish, /receipt.checkedOutCommit !== process.env.GITHUB_SHA/);
  assert.match(publish, /receipt.apk\?\.sha256 !== digest/);
  assert.ok(publish.indexOf('Missing strict release receipt') < publish.indexOf('gh release upload'));
});

test('APK scope uses the actual merge parent when the event records an older base', () => {
  const workflow = readFileSync(new URL('../.github/workflows/bubbles-android.yml', import.meta.url), 'utf8');
  const scope = workflow.split('      - name: Classify APK release scope from the event diff')[1]
    .split('      - name: Verify signer')[0].split('        run: |\n')[1]
    .split('\n').map(line => line.slice(10)).join('\n');
  const dir = mkdtempSync(join(tmpdir(), 'bubbles-apk-scope-'));
  try {
    const git = (...args) => execFileSync('git', args, { cwd: dir, encoding: 'utf8' }).trim();
    git('init', '-q', '-b', 'main');
    git('config', 'user.name', 'Fixture');
    git('config', 'user.email', 'fixture@example.invalid');
    const write = (name, contents) => {
      const path = join(dir, name);
      mkdirSync(dirname(path), { recursive: true });
      writeFileSync(path, contents);
    };
    const commit = label => { git('add', '.'); git('commit', '-qm', label); return git('rev-parse', 'HEAD'); };
    write('.github/scripts/verify-bubbles-apk-update.mjs',
      readFileSync(new URL('../.github/scripts/verify-bubbles-apk-update.mjs', import.meta.url)));
    write('android/bubbles-overlay/app/build.gradle', 'version 63');
    const staleBase = commit('old base shared with pull request');
    git('switch', '-qc', 'topic');
    write('workers/bubbles-tools/wrangler.toml', 'flag');
    const head = commit('worker-only branch');
    git('switch', '-q', 'main');
    write('android/bubbles-overlay/app/build.gradle', 'version 64');
    const liveBase = commit('main moved after original event');
    git('merge', '-q', '--no-ff', '--no-edit', 'topic');
    const merge = git('rev-parse', 'HEAD');
    const scopeMode = (base, headValue, event = 'pull_request') => {
      const output = join(dir, 'scope-output');
      writeFileSync(output, '');
      execFileSync('bash', ['-c', scope], {
        cwd: dir, env: { ...process.env, EVENT_NAME: event, BASE_SHA: base, HEAD_SHA: headValue, GITHUB_OUTPUT: output },
      });
      return readFileSync(output, 'utf8').trim();
    };
    assert.equal(scopeMode(staleBase, head), 'mode=build-only');
    assert.equal(scopeMode(staleBase, liveBase), 'mode=release', 'incorrect second parent must fail closed');
    assert.equal(scopeMode(liveBase, merge, 'push'), 'mode=build-only');
    assert.equal(scopeMode(staleBase, merge, 'push'), 'mode=release', 'Android changes in a push stay strict');
    git('switch', '-q', 'topic');
    assert.equal(scopeMode(staleBase, head), 'mode=release', 'direct PR checkout is not a verified merge tree');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('server-only read planner and signed bridge validate but cannot publish an APK', () => {
  const paths = ['workers/bubbles-tools/worker.mjs', 'workers/bubbles-tools/read-agent.mjs',
    'workers/bubbles-cloud-browser/server-assist.mjs', 'test/bubbles-read-agent.test.mjs',
    '.github/scripts/verify-bubbles-apk-update.mjs', 'test/bubbles-apk-update.test.mjs'];
  assert.equal(apkVerificationMode(paths), 'build-only');
  assert.equal(verifyBuild(inspect(67), inspect(67), '0.67.0').status, 'build_only');
  assert.throws(() => verifyUpdate(inspect(67), inspect(67), '0.67.0'), /versionCode/);
  for (const extra of ['android/bubbles-overlay/app/build.gradle', 'bubbles-native-chat.css',
    'workers/bubbles-cloud-browser/unknown.mjs']) {
    assert.equal(apkVerificationMode([...paths, extra]), 'release');
  }
});

test('remote tool guidance builds Android without claiming an APK release', () => {
  const paths = [
    'workers/bubbles-tools/capability-directory.mjs',
    'test/bubbles-native-tool-guidance.test.mjs',
    'work/unfinished/TICKET-1231-GUIDANCE.md',
    '.github/scripts/verify-bubbles-apk-update.mjs',
    'test/bubbles-apk-update.test.mjs',
  ];
  assert.equal(apkVerificationMode(paths), 'build-only');
  for (const extra of ['bubbles-ai.js', 'android/bubbles-overlay/app/build.gradle',
    'workers/bubbles-tools/unknown.mjs', 'work/unfinished/unknown.md']) {
    assert.equal(apkVerificationMode([...paths, extra]), 'release');
  }
});
