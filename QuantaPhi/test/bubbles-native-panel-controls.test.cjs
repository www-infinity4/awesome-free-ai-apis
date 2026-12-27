'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const base = 'android/bubbles-overlay/app/src/main/java/org/quantaphi/bubbles/';
const service = fs.readFileSync(base+'BubblesService.java','utf8');
const panel = fs.readFileSync(base+'FloatingOracleWindow.java','utf8');
const nativeCommands = fs.readFileSync(base+'BubblesPanelCommands.java','utf8');
const home = fs.readFileSync(base+'MainActivity.java','utf8');

test('short named wake is dispatched before normal speech accumulation and model calls',()=>{
 assert.match(service,/panelAction != BubblesPanelCommands\.Action\.NONE && voicedMillis >= 200L/);
 assert.match(service,/if \(panelAction != BubblesPanelCommands\.Action\.NONE\) \{/);
 assert.match(service,/main\.removeCallbacks\(deliverVoiceTurn\);[\s\S]*?turnBuffer\.clear\(\);[\s\S]*?heard\(transcript\)/);
 assert.match(service,/if \(panelCommand\(text, typed, now\)\)/);
 assert.match(service,/if \(panelCommand\(text, true, SystemClock\.elapsedRealtime\(\)\)\)/);
});
test('hideaway only collapses native panel and never stops microphone service or clears chat',()=>{
 assert.match(nativeCommands,/enum Action \{ NONE, SHOW, HIDE \}/);
 assert.match(service,/BubblesPanelCommands\.requiresWake\(text\) && now > activeUntil/);
 assert.match(service,/if \(oracleWindow != null\) oracleWindow\.hide\(\)/);
 assert.match(panel,/void hide\(\) \{[\s\S]*?root\.setVisibility\(View\.GONE\)/);
 assert.doesNotMatch(service.slice(service.indexOf('private boolean panelCommand'),service.indexOf('private void heard(String raw)')),
   /stopSelf\(|stopRecognition\(|stopService\(/);
});
test('a large bottom X Hide remains outside the website and restores on wake',()=>{
 assert.match(panel,/Button close = button\("✕", false\)/);
 assert.match(panel,/close\.setMinWidth\(dp\(46\)\)/);
 assert.match(panel,/close\.setMinHeight\(dp\(48\)\)/);
 assert.match(panel,/close\.setOnClickListener\(v -> hide\(\)\)/);
 assert.match(panel,/if \(root != null\) \{[\s\S]*?root\.setVisibility\(View\.VISIBLE\)/);
 assert.match(panel,/final boolean reopened = root\.getVisibility\(\) != View\.VISIBLE/);
 assert.match(panel,/if \(reopened && websiteReady && trustedChat\(website\)/);
 assert.match(panel,/startFreshOnReopen\(\)/);
 assert.ok(panel.includes("page.addView(close, new LinearLayout.LayoutParams(-1, dp(48)))"));
 assert.ok(panel.includes("page.addView(website, page.getChildCount() - 1,"));
});

test('visible Start or resume control can restart a previously muted foreground voice session',()=>{
 assert.match(home,/connect\.setText\("Start or resume Bubbles voice"\)/);
 assert.match(home,/title, copy, connect, chat, stop, state/);
 assert.match(home,/if \(BubblesService\.isSessionRunning\(\)\)\s*intent\.setAction\(BubblesService\.ACTION_RESUME\)/);
 assert.match(service,/ACTION_RESUME\.equals\(intent\.getAction\(\)\) && connected/);
 assert.match(service,/private void resumeSession\(\)/);
});

test('native Record button is visible and requests one real Android approval',()=>{
 assert.ok(panel.includes('recordToggle = button("●", false);'));
 assert.ok(panel.includes('header.addView(recordToggle);'));
 assert.ok(panel.includes('.putExtra("voice_capture", "screen_video")'));
 assert.ok(panel.includes('service.startActivity(intent);'));
 assert.ok(panel.includes('ScreenCaptureService.isRunning()'));
 assert.ok(panel.includes('.setAction(ScreenCaptureService.STOP)'));
 assert.ok(panel.includes('Approve Android screen sharing to begin recording.'));
 assert.ok(home.includes('startActivityForResult(projection.createScreenCaptureIntent(), SCREEN_REQUEST);'));
 assert.ok(home.includes('startForegroundService(capture);'));
 assert.ok(!panel.includes('performGlobalAction('));
});

test('Live call control is directly visible without Options/Less',()=>{
 assert.ok(panel.includes('liveBack = button("Live", false);'));
 assert.ok(panel.includes('header.addView(liveBack);'));
 assert.doesNotMatch(panel,/Button voiceOptions = button/);
 assert.doesNotMatch(panel,/liveBack[.]setVisibility[(]View[.]GONE[)]/);
 assert.ok(panel.includes('liveBack.setText("Chat")'));
});

