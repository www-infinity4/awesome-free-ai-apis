'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const base = 'android/bubbles-overlay/app/src/main/java/org/quantaphi/bubbles/';
const main = fs.readFileSync(base + 'MainActivity.java', 'utf8');
const service = fs.readFileSync(base + 'BrainLearningService.java', 'utf8');
const screen = fs.readFileSync(base + 'ScreenVision.java', 'utf8');
const bubbles = fs.readFileSync(base + 'BubblesService.java', 'utf8');
const workflow = fs.readFileSync(base + 'SpokenWorkflowRunner.java', 'utf8');
const window = fs.readFileSync(base + 'FloatingOracleWindow.java', 'utf8');

test('Android Accessibility requires separate, affirmative and revocable in-app consent', () => {
  assert.match(main, /requestScreenAccessConsent\(\)/);
  assert.match(main, /setNegativeButton\("Not now", null\)/);
  assert.match(main, /setPositiveButton\("Agree and open Android Settings"/);
  assert.match(main, /grantOwnerConsent\(this\)/);
  assert.match(service, /grantOwnerConsent\([\s\S]*?revokeOwnerConsent\(context\)[\s\S]*?putBoolean\(SCREEN_CONSENT, true\)/);
  assert.match(main, /BrainLearningService\.revokeOwnerConsent\(this\)/);
  assert.match(service, /getBoolean\(SCREEN_CONSENT, false\)/);
  assert.match(service, /boolean isConnected\(\)[\s\S]*?hasOwnerConsent\(service\)/);
  assert.match(service, /AccessibilityNodeInfo currentRoot\(\) \{\s*if \(!hasOwnerConsent\(this\)\) return null;/);
  assert.match(service, /onAccessibilityEvent\(AccessibilityEvent event\) \{\s*if \(!hasOwnerConsent\(this\)\)/);
  assert.match(service, /runPhoneTool\([\s\S]*?service != null && isConnected\(\)/);
});

test('revocation invalidates queued observations and automation even after re-consent', () => {
  assert.match(service, /revokeOwnerConsent\([\s\S]*?consentGeneration\.incrementAndGet\(\)[\s\S]*?PhoneToolController\.stop\(\)[\s\S]*?removeCallbacks\(service\.capture\)/);
  assert.match(service, /onUnbind\([\s\S]*?active\.clear\(\)[\s\S]*?consentGeneration\.incrementAndGet\(\)/);
  assert.match(service, /inspectNowForPackage\([\s\S]*?service == null \|\| !isConnected\(\)/);
  assert.match(service, /onSuccess\(ScreenshotResult result\) \{\s*if \(!consentStillValid\(generation\)\)/);
  assert.match(service, /screenWorker\.execute\([\s\S]*?consentStillValid\(generation\)[\s\S]*?CaptureReader\.readBitmap[\s\S]*?consentStillValid\(generation\)[\s\S]*?ScreenVision\.describe/);
  assert.match(screen, /if \(!permitted\.getAsBoolean\(\)\) return/);
  assert.match(workflow, /consentStillValid\(consentGeneration\)/);
  assert.match(bubbles, /boolean isScreenSharing\(\) \{ return screenSharing && BrainLearningService\.consentStillValid\(screenSharingGeneration\)/);
  assert.match(bubbles, /inspectScreenRequest\(String question[\s\S]*?consentStillValid\(generation\)/);
  assert.match(window, /sendScreenEvidence\([\s\S]*?!BrainLearningService\.isConnected\(\)[\s\S]*?MAX_OBSERVATION[\s\S]*?true\)/);
  assert.match(window, /removeIf\(item -> item\.screenEvidence && !BrainLearningService\.consentStillValid\(item\.consentGeneration\)\)/);
  assert.match(window, /deliverQueuedSpeech\(\) \{\s*discardRevokedScreenEvidence\(pendingSpeech\)/);
  assert.match(window, /deliverQueuedText\(\) \{\s*discardRevokedScreenEvidence\(pendingTyped\)/);
  for (const name of ['Du', 'X']) {
    assert.match(service, new RegExp(`tap${name}RecorderControl\\(String action\\) \\{[\\s\\S]*?service == null \\|\\| !isConnected\\(\\)`));
    assert.match(service, new RegExp(`${name === 'Du' ? 'du' : 'x'}ControlVisible\\(String action\\) \\{[\\s\\S]*?!isConnected\\(\\)`));
    const bridge = fs.readFileSync(base + `${name}RecorderBridge.java`, 'utf8');
    assert.match(bridge, /postDelayed\(\(\) -> \{\s*if \(!BrainLearningService\.consentStillValid\(generation\)\) return;/);
  }
  assert.match(main, /if \(!BrainLearningService\.isConnected\(\)\) \{\s*requestScreenAccessConsent\(\)/);
});

test('Screenshot uploads to Cloudflare are disclosed before opt-in', () => {
  assert.match(screen, /https:\/\/bubbles-tools\.marvaseater\.workers\.dev\/v1\/assist/);
  assert.match(main, /image of the current screen may be sent to QuantaPhi's Cloudflare AI service/);
  assert.match(main, /separate permission screen/);
  assert.match(main, /separate setting can include recent notes in requests to Oracle Cloudflare AI/);
  assert.match(main, /upload already started cannot be recalled/);
  assert.match(main, /Voice and normal chat work without screen access/);
});
